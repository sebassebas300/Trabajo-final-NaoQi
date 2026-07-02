# NAO-Agent: Asistente Humanoide Cognitivo basado en Agentes LLM

Aplicacion de escritorio para el caso de uso **asistente de inventario**: reconoce objetos con YOLOv8, los clasifica, los registra en inventario, habla mediante TTS, simula acciones de NAO y aprende correcciones del usuario.

## Objetos minimos

- `person` -> persona -> Persona
- `toothbrush` -> cepillo de dientes -> Higiene personal
- `spoon` -> cuchara -> Utensilios de cocina
- `fork` -> tenedor -> Utensilios de cocina

## Arquitectura

El sistema usa agentes modulares: `OrchestratorAgent`, `VisionAgent`, `SpeechAgent`, `InventoryAgent`, `MemoryAgent`, `LearningAgent`, `LLMCommandAgent`, `MotorControlAgent` y adaptadores `SimulatedNaoAdapter` / `RealNaoAdapter`.

El LLM es opcional. Si `OPENAI_API_KEY` no existe, la aplicacion entra en **modo fallback sin LLM** con parser por reglas.

## Instalacion

```powershell
cd nao_agent_inventory_assistant
python -m venv .venv
.venv\Scripts\activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

Opcional: copia `.env.example` a `.env` y agrega `OPENAI_API_KEY` si deseas usar LLM.

## Ejecucion local

```powershell
python app.py
```

Tambien puedes usar:

```powershell
run_app.bat
```

## Uso de la aplicacion

1. Presiona **Iniciar deteccion de objetos** para activar la camara.
2. La app muestra video en vivo y cada 5 segundos toma una captura, detecta objetos, los registra y lo dice por voz.
3. Usa **Detener deteccion de objetos** para parar la camara y el conteo.
4. Revisa objetos detectados, categorias y fuente.
5. Ejecuta comandos como `Muestra el inventario`, `Genera reporte del inventario`, `Iniciar deteccion`, `Detener deteccion`, `Detente` o `Corrige cuchara como Cocina`.
6. Presiona **Escuchar comando** para dictar comandos basicos por microfono. Si STT no esta disponible, usa el campo de texto.
7. Usa **Agregar objeto manualmente** si YOLO no detecta un objeto de demo.
8. Revisa el panel NAO simulado y memoria/log.

## Pruebas

```powershell
python scripts\smoke_test.py
pytest
```

El smoke test no requiere camara, internet ni API key.

## Compilar a .exe

```powershell
build_exe.bat
```

Salida esperada:

```text
dist\NAO-Agent\NAO-Agent.exe
```

Se usa modo `onedir`, mas estable para OpenCV, Ultralytics y modelos YOLO.

## Cumplimiento del proyecto nuevo

- Arquitectura basada en agentes: implementada en `src/agents`.
- Agente LLM: `LLMCommandAgent`, con fallback por reglas.
- Percepcion multimodal: vision YOLOv8 + voz TTS/STT opcional.
- Interaccion humano-robot: respuestas verbales y acciones NAO simuladas.
- Memoria: eventos persistidos en `data/memory.json`.
- Aprendizaje adaptativo: correcciones en `data/learning_corrections.json`.
- Simulacion NAO: `SimulatedNaoAdapter`.
- Control/PID: `MotorControlAgent` con `PIDController`.
- Credenciales seguras: variables de entorno en `.env`, sin claves reales.

## Limitaciones conocidas

- YOLOv8 puede fallar con objetos pequenos o imagenes borrosas; por eso existe registro manual.
- TTS usa una cola de voz para repetir anuncios cada 5 segundos; si no suena, revisa volumen y voces SAPI de Windows.
- STT depende de microfono. Intenta `SpeechRecognition` y, en Windows, SAPI mediante `pywin32`; el texto sigue siendo el fallback seguro.
- `RealNaoAdapter` es placeholder para NAOqi futuro.
- Si no hay internet y falta `models/yolov8n.pt`, la app sigue en modo manual.

## Proximas mejoras

- Integrar NAOqi real.
- Agregar Whisper/Vosk local para STT robusto.
- Guardar capturas de evidencia de demo.
- Mejorar reporte narrativo con historial temporal.
