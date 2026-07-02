from __future__ import annotations

import base64
import os
import queue
import subprocess
import threading
import time


class SpeechAgent:
    """Offline TTS with safe text fallback."""

    def __init__(self, memory_agent=None, enable_tts: bool = True) -> None:
        self.memory_agent = memory_agent
        self.enable_tts = enable_tts
        self.engine = None
        self.available = False
        self.last_listen_error = ""
        self._tts_queue: queue.Queue[str | None] = queue.Queue()
        self._tts_worker: threading.Thread | None = None
        self._pyttsx3_error_reported = False
        if enable_tts:
            self._init_engine()

    def _init_engine(self) -> None:
        self.available = True
        if self._tts_worker is None:
            self._tts_worker = threading.Thread(target=self._tts_loop, daemon=True)
            self._tts_worker.start()

    def _init_pyttsx3_engine(self) -> bool:
        if self.engine:
            return True
        try:
            import pyttsx3

            self.engine = pyttsx3.init()
            self.engine.setProperty("rate", 165)
            self.available = True
            return True
        except Exception as exc:
            self.available = False
            self.engine = None
            if self.memory_agent and not self._pyttsx3_error_reported:
                self.memory_agent.save_event("tts_unavailable", {"error": str(exc)})
            self._pyttsx3_error_reported = True
            return False

    def _tts_loop(self) -> None:
        while True:
            text = self._tts_queue.get()
            if text is None:
                self._tts_queue.task_done()
                break
            try:
                if self._speak_with_windows_powershell(text):
                    continue
                if self._init_pyttsx3_engine() and self._speak_with_pyttsx3(text):
                    continue
                self._speak_with_windows_sapi(text)
            except Exception as exc:
                self.available = False
                self.engine = None
                if self.memory_agent:
                    self.memory_agent.save_event("tts_error", {"error": str(exc), "text": text})
            finally:
                self._tts_queue.task_done()

    def _speak_with_windows_powershell(self, text: str) -> bool:
        if os.name != "nt":
            return False
        try:
            powershell_path = r"C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe"
            escaped_text = text.replace("'", "''")
            script = (
                "Add-Type -AssemblyName System.Speech; "
                "$synth = New-Object System.Speech.Synthesis.SpeechSynthesizer; "
                f"$synth.Speak('{escaped_text}')"
            )
            encoded_command = base64.b64encode(script.encode("utf-16le")).decode("ascii")
            subprocess.run(
                [powershell_path, "-NoProfile", "-ExecutionPolicy", "Bypass", "-EncodedCommand", encoded_command],
                check=True,
                timeout=30,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )
            if self.memory_agent:
                self.memory_agent.save_event("tts_powershell", {"text": text})
            self.available = True
            return True
        except Exception as exc:
            if self.memory_agent:
                self.memory_agent.save_event("tts_powershell_error", {"error": str(exc), "text": text})
            return False

    def _speak_with_pyttsx3(self, text: str) -> bool:
        if not self.engine:
            return False
        try:
            self.engine.say(text)
            self.engine.runAndWait()
            return True
        except Exception as exc:
            self.available = False
            self.engine = None
            if self.memory_agent:
                self.memory_agent.save_event("tts_error", {"error": str(exc), "text": text})
            return False

    def _speak_with_windows_sapi(self, text: str) -> bool:
        try:
            import pythoncom
            import win32com.client
        except Exception as exc:
            if self.memory_agent:
                self.memory_agent.save_event("tts_sapi_unavailable", {"error": str(exc), "text": text})
            return False
        try:
            pythoncom.CoInitialize()
        except Exception:
            pass
        try:
            voice = win32com.client.Dispatch("SAPI.SpVoice")
            voice.Speak(text, 0)
            return True
        except Exception as exc:
            if self.memory_agent:
                self.memory_agent.save_event("tts_sapi_error", {"error": str(exc), "text": text})
            return False
        finally:
            try:
                pythoncom.CoUninitialize()
            except Exception:
                pass

    def speak(self, text: str) -> str:
        if self.memory_agent:
            self.memory_agent.save_event("speech_text", {"text": text, "tts_available": self.available})
        if self.enable_tts and self._tts_worker:
            self._tts_queue.put(text)
        return text

    def listen(self, timeout: int = 6) -> str:
        text = self._listen_with_speech_recognition(timeout)
        if text:
            return text
        return self._listen_with_windows_sapi(timeout)

    def _listen_with_speech_recognition(self, timeout: int) -> str:
        try:
            import speech_recognition as sr
        except Exception:
            if self.memory_agent:
                self.memory_agent.save_event("stt_unavailable", "speech_recognition no instalado")
            return ""
        try:
            recognizer = sr.Recognizer()
            with sr.Microphone() as source:
                recognizer.adjust_for_ambient_noise(source, duration=0.5)
                audio = recognizer.listen(source, timeout=timeout, phrase_time_limit=timeout)
            text = recognizer.recognize_google(audio, language="es-ES")
            self.last_listen_error = ""
            if self.memory_agent:
                self.memory_agent.save_event("stt_command", {"engine": "speech_recognition", "text": text})
            return text
        except Exception as exc:
            self.last_listen_error = str(exc)
            if self.memory_agent:
                self.memory_agent.save_event("stt_error", {"error": str(exc)})
            return ""

    def _listen_with_windows_sapi(self, timeout: int) -> str:
        try:
            import pythoncom
            import win32com.client
        except Exception as exc:
            self.last_listen_error = f"STT no disponible: {exc}"
            return ""

        class SapiEvents:
            text = ""

            def OnRecognition(self, stream_number, stream_position, recognition_type, result) -> None:
                self.text = result.PhraseInfo.GetText()

        try:
            recognizer = win32com.client.Dispatch("SAPI.SpSharedRecognizer")
            context = recognizer.CreateRecoContext()
            context.EventInterests = 16
            grammar = context.CreateGrammar()
            grammar.DictationSetState(1)
            events = win32com.client.WithEvents(context, SapiEvents)
            deadline = time.time() + timeout
            while time.time() < deadline and not events.text:
                pythoncom.PumpWaitingMessages()
                time.sleep(0.05)
            grammar.DictationSetState(0)
            text = events.text.strip()
            if text:
                self.last_listen_error = ""
                if self.memory_agent:
                    self.memory_agent.save_event("stt_command", {"engine": "windows_sapi", "text": text})
                return text
        except Exception as exc:
            self.last_listen_error = str(exc)
            if self.memory_agent:
                self.memory_agent.save_event("stt_sapi_error", {"error": str(exc)})
        return ""

    def shutdown(self) -> None:
        try:
            if self._tts_worker and self._tts_worker.is_alive():
                self._tts_queue.put(None)
            if self.engine:
                self.engine.stop()
        except Exception:
            pass
