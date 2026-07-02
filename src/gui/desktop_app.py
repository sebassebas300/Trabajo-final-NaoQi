from __future__ import annotations

import time
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from typing import Any

from src.utils.image_utils import bgr_to_tk_image, read_image_bgr


class DesktopApp:
    def __init__(self, orchestrator) -> None:
        self.orchestrator = orchestrator
        self.root = tk.Tk()
        self.root.title("NAO-Agent: Asistente de Inventario Cognitivo")
        self.root.geometry("1240x820")
        self.root.minsize(1040, 720)

        self.current_image: Any = None
        self.annotated_image: Any = None
        self.current_photo = None
        self.camera = None
        self.detection_running = False
        self.auto_interval = 5.0
        self.last_auto_detection = 0.0
        self.last_frame_time = 0.0

        self._build_ui()
        self._refresh_all()
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)
        self.root.after(100, self._camera_loop)

    def run(self) -> None:
        self.root.mainloop()

    def _build_ui(self) -> None:
        self.root.columnconfigure(0, weight=3)
        self.root.columnconfigure(1, weight=2)
        self.root.rowconfigure(1, weight=1)

        title = ttk.Label(self.root, text="NAO-Agent: Asistente de Inventario Cognitivo", font=("Segoe UI", 18, "bold"))
        title.grid(row=0, column=0, columnspan=2, sticky="ew", padx=12, pady=(10, 4))

        left = ttk.Frame(self.root, padding=10)
        left.grid(row=1, column=0, sticky="nsew")
        left.rowconfigure(1, weight=1)
        left.columnconfigure(0, weight=1)

        image_controls = ttk.LabelFrame(left, text="Imagen / Camara", padding=8)
        image_controls.grid(row=0, column=0, sticky="ew")
        image_controls.columnconfigure(0, weight=1)
        image_controls.columnconfigure(1, weight=1)
        image_controls.columnconfigure(3, weight=1)
        ttk.Button(image_controls, text="Iniciar deteccion de objetos", command=self.start_object_detection).grid(
            row=0, column=0, sticky="ew", padx=(0, 4), pady=(0, 6)
        )
        ttk.Button(image_controls, text="Detener deteccion de objetos", command=self.stop_object_detection).grid(
            row=0, column=1, sticky="ew", padx=(4, 0), pady=(0, 6)
        )
        ttk.Label(image_controls, text="Confianza").grid(row=1, column=0, sticky="w", padx=(0, 8))
        self.confidence = tk.DoubleVar(value=0.30)
        ttk.Scale(image_controls, from_=0.20, to=0.50, variable=self.confidence, orient=tk.HORIZONTAL, length=180).grid(
            row=1, column=1, columnspan=2, sticky="ew", padx=4
        )
        self.countdown_label = ttk.Label(image_controls, text="Auto: detenido")
        self.countdown_label.grid(row=1, column=3, sticky="e", padx=(10, 0))

        image_frame = ttk.LabelFrame(left, text="Panel de imagen", padding=8)
        image_frame.grid(row=1, column=0, sticky="nsew", pady=8)
        image_frame.rowconfigure(0, weight=1)
        image_frame.columnconfigure(0, weight=1)
        self.image_label = ttk.Label(
            image_frame,
            text="Presiona Iniciar deteccion de objetos para activar la camara.",
            anchor="center",
        )
        self.image_label.grid(row=0, column=0, sticky="nsew")

        lower_left = ttk.Frame(left)
        lower_left.grid(row=2, column=0, sticky="nsew")
        lower_left.columnconfigure(0, weight=1)
        lower_left.columnconfigure(1, weight=1)

        detect_frame = ttk.LabelFrame(lower_left, text="Deteccion", padding=8)
        detect_frame.grid(row=0, column=0, sticky="nsew", padx=(0, 4))
        self.detection_tree = ttk.Treeview(
            detect_frame,
            columns=("objeto", "confianza", "categoria", "fuente"),
            show="headings",
            height=7,
        )
        for col, label, width in [
            ("objeto", "Objeto", 130),
            ("confianza", "Confianza", 90),
            ("categoria", "Categoria", 150),
            ("fuente", "Fuente", 100),
        ]:
            self.detection_tree.heading(col, text=label)
            self.detection_tree.column(col, width=width, stretch=True)
        self.detection_tree.pack(fill=tk.BOTH, expand=True)

        manual_frame = ttk.LabelFrame(lower_left, text="Correccion / aprendizaje", padding=8)
        manual_frame.grid(row=0, column=1, sticky="nsew", padx=(4, 0))
        ttk.Label(manual_frame, text="Objeto").grid(row=0, column=0, sticky="w")
        self.object_entry = ttk.Entry(manual_frame)
        self.object_entry.grid(row=0, column=1, sticky="ew", pady=2)
        ttk.Label(manual_frame, text="Categoria").grid(row=1, column=0, sticky="w")
        self.category_entry = ttk.Entry(manual_frame)
        self.category_entry.grid(row=1, column=1, sticky="ew", pady=2)
        manual_frame.columnconfigure(1, weight=1)
        ttk.Button(manual_frame, text="Agregar objeto manualmente", command=self.add_manual_object).grid(
            row=2, column=0, columnspan=2, sticky="ew", pady=(8, 2)
        )
        ttk.Button(manual_frame, text="Guardar correccion", command=self.save_correction).grid(
            row=3, column=0, columnspan=2, sticky="ew", pady=2
        )
        self.learning_label = ttk.Label(manual_frame, text="Correcciones persistentes en data/learning_corrections.json", wraplength=320)
        self.learning_label.grid(row=4, column=0, columnspan=2, sticky="ew", pady=(8, 0))

        right = ttk.Frame(self.root, padding=10)
        right.grid(row=1, column=1, sticky="nsew")
        right.rowconfigure(3, weight=1)
        right.columnconfigure(0, weight=1)

        status_frame = ttk.LabelFrame(right, text="NAO simulado", padding=8)
        status_frame.grid(row=0, column=0, sticky="ew")
        self.llm_label = ttk.Label(status_frame, text="")
        self.llm_label.pack(anchor="w")
        self.vision_label = ttk.Label(status_frame, text="")
        self.vision_label.pack(anchor="w")
        self.nao_status_label = ttk.Label(status_frame, text="")
        self.nao_status_label.pack(anchor="w")
        self.nao_action_label = ttk.Label(status_frame, text="", wraplength=470)
        self.nao_action_label.pack(anchor="w")

        inv_frame = ttk.LabelFrame(right, text="Inventario", padding=8)
        inv_frame.grid(row=1, column=0, sticky="nsew", pady=8)
        button_bar = ttk.Frame(inv_frame)
        button_bar.pack(fill=tk.X)
        ttk.Button(button_bar, text="Registrar detecciones", command=self.register_detections).pack(side=tk.LEFT, padx=2)
        ttk.Button(button_bar, text="Mostrar inventario", command=self.show_inventory).pack(side=tk.LEFT, padx=2)
        ttk.Button(button_bar, text="Generar reporte", command=self.generate_report).pack(side=tk.LEFT, padx=2)
        ttk.Button(button_bar, text="Limpiar inventario", command=self.clear_inventory).pack(side=tk.LEFT, padx=2)
        self.inventory_tree = ttk.Treeview(inv_frame, columns=("objeto", "categoria", "cantidad"), show="headings", height=6)
        for col, label in [("objeto", "Objeto"), ("categoria", "Categoria"), ("cantidad", "Cantidad")]:
            self.inventory_tree.heading(col, text=label)
            self.inventory_tree.column(col, width=130, stretch=True)
        self.inventory_tree.pack(fill=tk.BOTH, expand=True, pady=(8, 0))

        command_frame = ttk.LabelFrame(right, text="Comandos", padding=8)
        command_frame.grid(row=2, column=0, sticky="ew")
        self.command_entry = ttk.Entry(command_frame)
        self.command_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 4))
        self.command_entry.insert(0, "Muestra el inventario")
        ttk.Button(command_frame, text="Ejecutar comando", command=self.execute_command).pack(side=tk.LEFT)
        ttk.Button(command_frame, text="Escuchar comando", command=self.listen_voice).pack(side=tk.LEFT, padx=(4, 0))
        self.response_text = tk.Text(right, height=4, wrap=tk.WORD)
        self.response_text.grid(row=3, column=0, sticky="ew", pady=(0, 8))

        memory_frame = ttk.LabelFrame(right, text="Memoria / log", padding=8)
        memory_frame.grid(row=4, column=0, sticky="nsew")
        self.memory_text = tk.Text(memory_frame, height=10, wrap=tk.WORD)
        self.memory_text.pack(fill=tk.BOTH, expand=True)

    def load_image(self) -> None:
        path = filedialog.askopenfilename(
            title="Selecciona imagen",
            filetypes=[("Imagenes", "*.jpg *.jpeg *.png *.bmp"), ("Todos", "*.*")],
        )
        if not path:
            return
        try:
            self.current_image = read_image_bgr(path)
            self.annotated_image = self.current_image
            self._show_image(self.current_image)
            self._log(f"Imagen cargada: {path}")
        except Exception as exc:
            messagebox.showerror("Imagen", str(exc))
            self._log(f"Error al cargar imagen: {exc}")

    def capture_camera(self) -> None:
        try:
            import cv2

            if self.camera is not None:
                ok, frame = self.camera.read()
            else:
                cap = cv2.VideoCapture(0)
                ok, frame = cap.read()
                cap.release()
            if not ok:
                raise RuntimeError("No se pudo capturar imagen de la camara.")
            self.current_image = frame
            self.annotated_image = frame
            self._show_image(frame)
            self._log("Captura de camara realizada.")
        except Exception as exc:
            self._log(f"Camara no disponible: {exc}")
            messagebox.showwarning("Camara", "No se pudo usar la camara. Puedes cargar una imagen o registrar manualmente.")

    def start_object_detection(self) -> None:
        if self.detection_running:
            self._log("La deteccion automatica ya esta activa.")
            return
        try:
            import cv2

            self.camera = cv2.VideoCapture(0)
            if not self.camera.isOpened():
                self.camera.release()
                self.camera = None
                raise RuntimeError("No se pudo abrir la camara.")
            self.detection_running = True
            self.last_auto_detection = time.time()
            self.countdown_label.configure(text="Auto: 5.0 s")
            self.orchestrator.nao_adapter.scan_environment()
            self._set_response("Deteccion automatica iniciada. La camara registrara objetos cada 5 segundos.")
            self._log("Deteccion automatica iniciada: captura y registro cada 5 segundos.")
            self._refresh_all()
        except Exception as exc:
            self.detection_running = False
            self._release_camera()
            self._log(f"No se pudo iniciar deteccion automatica: {exc}")
            messagebox.showwarning("Camara", "No se pudo iniciar la camara. Puedes cargar imagen o registrar manualmente.")

    def stop_object_detection(self) -> None:
        if not self.detection_running:
            self.countdown_label.configure(text="Auto: detenido")
            self._log("La deteccion automatica ya estaba detenida.")
            return
        self.detection_running = False
        self._release_camera()
        self.countdown_label.configure(text="Auto: detenido")
        response = "Deteccion automatica detenida."
        self.orchestrator.nao_adapter.idle()
        self._set_response(response)
        self._log(response)
        self._refresh_all()

    def detect_objects(self) -> None:
        if self.current_image is None:
            messagebox.showinfo("Deteccion", "Primero carga una imagen o usa registro manual.")
            return
        detections, annotated, decision = self.orchestrator.process_image(self.current_image, self.confidence.get())
        self.annotated_image = annotated
        self._show_image(annotated)
        self._set_response(decision)
        self._refresh_detections(detections)
        self._log(decision)
        self._refresh_all()

    def add_manual_object(self) -> None:
        obj = self.object_entry.get().strip()
        category = self.category_entry.get().strip() or None
        if not obj:
            messagebox.showinfo("Manual", "Escribe el objeto, por ejemplo: cuchara.")
            return
        detection, message = self.orchestrator.add_manual_object(obj, category)
        self._set_response(message)
        self._log(message)
        self._refresh_detections(self.orchestrator.current_detections)
        self._refresh_all()

    def save_correction(self) -> None:
        obj = self.object_entry.get().strip()
        category = self.category_entry.get().strip()
        if not category:
            messagebox.showinfo("Correccion", "Escribe la nueva categoria.")
            return
        response = self.orchestrator.save_correction(obj, category)
        self._set_response(response)
        self._log(response)
        self._refresh_detections(self.orchestrator.current_detections)
        self._refresh_all()

    def register_detections(self) -> None:
        response = self.orchestrator.handle_command("Registra los objetos detectados")
        self._set_response(response)
        self._log(response)
        self._refresh_all()

    def show_inventory(self) -> None:
        response = self.orchestrator.handle_command("Muestra el inventario")
        self._set_response(response)
        self._log(response)
        self._refresh_all()

    def generate_report(self) -> None:
        response = self.orchestrator.handle_command("Genera reporte del inventario")
        self._set_response(response)
        self._log(response)
        self._refresh_all()

    def clear_inventory(self) -> None:
        response = self.orchestrator.handle_command("Limpia el inventario")
        self._set_response(response)
        self._log(response)
        self._refresh_all()

    def execute_command(self) -> None:
        command = self.command_entry.get().strip()
        if self._is_start_detection_command(command):
            self.start_object_detection()
            self._log(f"Comando: {command}")
            return
        if self._is_stop_detection_command(command):
            self.stop_object_detection()
            self._log(f"Comando: {command}")
            return
        response = self.orchestrator.handle_command(command)
        self._set_response(response)
        self._log(f"Comando: {command}")
        self._log(response)
        self._refresh_all()

    def listen_voice(self) -> None:
        self._set_response("Escuchando comando de voz...")
        self.root.update_idletasks()
        text = self.orchestrator.speech_agent.listen()
        if not text:
            detail = self.orchestrator.speech_agent.last_listen_error
            message = "No pude entender audio. Usa el campo de texto o revisa microfono/STT."
            if detail:
                message = f"{message} Detalle: {detail}"
            self._set_response(message)
            self._log(message)
            return
        self.command_entry.delete(0, tk.END)
        self.command_entry.insert(0, text)
        self.execute_command()

    def _camera_loop(self) -> None:
        try:
            if self.detection_running and self.camera is not None:
                ok, frame = self.camera.read()
                if not ok:
                    self._log("La camara dejo de entregar frames. Deteccion detenida.")
                    self.stop_object_detection()
                else:
                    self.current_image = frame
                    now = time.time()
                    remaining = max(0.0, self.auto_interval - (now - self.last_auto_detection))
                    self.countdown_label.configure(text=f"Auto: {remaining:.1f} s")
                    if now - self.last_auto_detection >= self.auto_interval:
                        detections, annotated, response = self.orchestrator.process_and_register_observation(
                            frame, self.confidence.get()
                        )
                        self.annotated_image = annotated
                        self._show_image(annotated)
                        self._refresh_detections(detections)
                        self._set_response(response)
                        self._log(response)
                        self._refresh_all()
                        self.last_auto_detection = now
                    else:
                        self._show_image(frame)
        finally:
            self.root.after(100, self._camera_loop)

    @staticmethod
    def _normalize_command(command: str) -> str:
        replacements = str.maketrans("áéíóúüñ", "aeiouun")
        return command.strip().lower().translate(replacements)

    def _is_start_detection_command(self, command: str) -> bool:
        text = self._normalize_command(command)
        return "iniciar" in text and "deteccion" in text

    def _is_stop_detection_command(self, command: str) -> bool:
        text = self._normalize_command(command)
        return (
            "deteccion" in text
            and any(word in text for word in ["detener", "deten", "para", "parar", "stop"])
        )

    def _show_image(self, image_bgr: Any) -> None:
        try:
            self.current_photo = bgr_to_tk_image(image_bgr)
            self.image_label.configure(image=self.current_photo, text="")
        except Exception as exc:
            self.image_label.configure(text=f"No se pudo mostrar imagen: {exc}")

    def _refresh_detections(self, detections: list[dict[str, Any]]) -> None:
        self.detection_tree.delete(*self.detection_tree.get_children())
        for idx, detection in enumerate(detections):
            self.detection_tree.insert(
                "",
                tk.END,
                iid=str(idx),
                values=(
                    detection.get("name_es", ""),
                    f"{float(detection.get('confidence', 0))*100:.1f}%",
                    detection.get("category", ""),
                    detection.get("source", ""),
                ),
            )

    def _refresh_inventory(self) -> None:
        self.inventory_tree.delete(*self.inventory_tree.get_children())
        for obj, info in self.orchestrator.inventory_agent.get_inventory().items():
            self.inventory_tree.insert("", tk.END, values=(obj, info.get("category", ""), info.get("count", 0)))

    def _refresh_status(self) -> None:
        nao = self.orchestrator.nao_adapter
        self.llm_label.configure(text=f"LLM: {self.orchestrator.llm_status}")
        self.vision_label.configure(text=f"Vision: {self.orchestrator.vision_agent.status}")
        self.nao_status_label.configure(text=f"Estado: {nao.status}")
        self.nao_action_label.configure(text=f"Ultima accion: {nao.last_action}")

    def _refresh_memory(self) -> None:
        self.memory_text.delete("1.0", tk.END)
        for event in self.orchestrator.memory_agent.recent_events(14):
            self.memory_text.insert(tk.END, f"[{event['timestamp']}] {event['type']}: {event['payload']}\n")
        self.memory_text.see(tk.END)

    def _refresh_all(self) -> None:
        self._refresh_inventory()
        self._refresh_status()
        self._refresh_memory()

    def _set_response(self, response: str) -> None:
        self.response_text.delete("1.0", tk.END)
        self.response_text.insert(tk.END, response)

    def _log(self, message: str) -> None:
        self.orchestrator.memory_agent.save_event("gui_log", message)
        self._refresh_memory()

    def _release_camera(self) -> None:
        if self.camera is not None:
            try:
                self.camera.release()
            except Exception:
                pass
            self.camera = None

    def _on_close(self) -> None:
        try:
            self.detection_running = False
            self._release_camera()
            self.orchestrator.speech_agent.shutdown()
        finally:
            self.root.destroy()
