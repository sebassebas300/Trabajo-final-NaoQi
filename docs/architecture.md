# Arquitectura Tecnica

```mermaid
flowchart LR
    A["Imagen o camara"] --> B["VisionAgent YOLOv8"]
    B --> C["LearningAgent aplica correcciones"]
    C --> D["OrchestratorAgent ReAct simplificado"]
    D --> E["InventoryAgent JSON"]
    D --> F["MemoryAgent JSON"]
    D --> G["SpeechAgent TTS/STT opcional"]
    D --> H["MotorControlAgent PID"]
    D --> I["NaoAdapter"]
    I --> J["SimulatedNaoAdapter"]
    I --> K["RealNaoAdapter placeholder"]
    L["Comando texto/voz"] --> M["LLMCommandAgent o reglas"]
    M --> D
```

## Agentes

- `OrchestratorAgent`: coordina el ciclo pensamiento/intencion -> accion -> resultado. Usa LLM si existe API key y reglas si no.
- `VisionAgent`: carga YOLOv8n, detecta `person`, `toothbrush`, `spoon`, `fork`, traduce a espanol y dibuja cajas.
- `SpeechAgent`: usa `pyttsx3` para TTS offline. Si falla, retorna texto sin romper la app. STT es opcional.
- `InventoryAgent`: registra objetos, categorias, cantidades y reportes en JSON.
- `MemoryAgent`: guarda eventos, errores no criticos, detecciones, comandos y acciones.
- `LearningAgent`: guarda correcciones del usuario y reaplica categorias aprendidas.
- `LLMCommandAgent`: interpreta comandos y puede generar reportes naturales. Sin API key usa parser por reglas.
- `MotorControlAgent`: simula orientacion de cabeza/brazo con un `PIDController`.

## Flujo de datos

1. El usuario carga imagen o captura camara.
2. `VisionAgent` ejecuta YOLOv8 y filtra objetos minimos.
3. `LearningAgent` ajusta categorias si existe correccion previa.
4. `OrchestratorAgent` evalua reglas y actualiza memoria.
5. El usuario registra detecciones en `InventoryAgent`.
6. `SpeechAgent` y `SimulatedNaoAdapter` comunican la accion.
7. Las correcciones quedan persistidas para futuras clasificaciones.

## ReAct simplificado

Cada comando genera una traza en memoria:

- Pensamiento/intencion: interpretar comando.
- Accion: detectar, registrar, reportar, corregir, escanear o detener.
- Resultado: respuesta textual/verbal y accion simulada del NAO.

## Simulacion NAO

`SimulatedNaoAdapter` no depende de robot fisico. Expone `speak`, `look_at_object`, `point_to_object`, `scan_environment`, `idle` y `emergency_stop`, mostrando estado `idle`, `scanning`, `speaking`, `pointing` o `stopped`.

## Memoria y aprendizaje

- `data/memory.json`: historial de eventos.
- `data/inventory.json`: inventario persistente.
- `data/learning_corrections.json`: mapa objeto -> categoria aprendida.
