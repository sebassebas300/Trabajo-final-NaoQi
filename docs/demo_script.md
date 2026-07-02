# Guion de demo de 3 a 5 minutos

1. Abrir `python app.py` y mostrar estado: LLM activo o fallback, YOLO pendiente/listo y NAO idle.
2. Presionar **Iniciar deteccion de objetos** y mostrar que la camara queda activa.
3. Esperar 5 segundos: la app toma una captura, detecta objetos, los registra y NAO dice algo como `Persona y tenedor registrados`.
4. Abrir **Mostrar inventario** para confirmar cantidades.
5. Probar **Escuchar comando** diciendo `Muestra el inventario` o `Genera reporte del inventario`.
6. Agregar manualmente un objeto si YOLO no lo detecta, aclarando que la fuente dice `registro manual`.
7. Corregir una categoria, por ejemplo `cuchara` -> `Cocina demo`, y mostrar que se guarda el aprendizaje.
8. Decir o escribir `Detener deteccion` para parar el ciclo automatico, o presionar **Detener deteccion de objetos**.
9. Ejecutar `Detente` para mostrar parada de emergencia del NAO simulado.
10. Cerrar y reabrir si hay tiempo para demostrar persistencia en JSON.
