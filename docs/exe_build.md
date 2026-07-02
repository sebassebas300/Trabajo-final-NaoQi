# Construccion del ejecutable

## Requisitos

- Windows
- Python 3.11+
- Entorno virtual recomendado

## Pasos

```powershell
cd nao_agent_inventory_assistant
python -m venv .venv
.venv\Scripts\activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
build_exe.bat
```

Salida esperada:

```text
dist\NAO-Agent\NAO-Agent.exe
```

## Notas

- Se usa PyInstaller en modo `onedir` para evitar problemas comunes con Ultralytics, OpenCV y el modelo YOLO.
- `models/yolov8n.pt` y `data/*.json` se incluyen como datos.
- La app guarda inventario/memoria junto al ejecutable cuando corre empaquetada.
- La primera compilacion puede tardar bastante porque PyInstaller analiza Torch/Ultralytics. Si parece detenido, espera varios minutos antes de cancelar.

## Errores comunes

- Falta `cv2`: reinstala con `python -m pip install opencv-python`.
- Falta modelo: confirma `models\yolov8n.pt`.
- TTS no suena: la app sigue mostrando texto; revisa volumen y voces SAPI de Windows. Los anuncios automaticos se encolan cada 5 segundos mientras la deteccion esta activa.
- STT no escucha: instala `SpeechRecognition` y revisa microfono; en Windows tambien se intenta SAPI por `pywin32`.
- Antivirus bloquea `dist`: agrega excepcion temporal o recompila en carpeta de confianza.
