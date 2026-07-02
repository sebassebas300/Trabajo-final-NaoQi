from __future__ import annotations

from pathlib import Path
from typing import Any


def read_image_bgr(path: str | Path) -> Any:
    try:
        import cv2
    except Exception as exc:
        raise RuntimeError("OpenCV no esta disponible.") from exc
    image = cv2.imread(str(path))
    if image is None:
        raise FileNotFoundError(f"No se pudo cargar la imagen: {path}")
    return image


def bgr_to_tk_image(image_bgr: Any, max_size: tuple[int, int] = (760, 520)) -> Any:
    try:
        import cv2
        from PIL import Image, ImageTk
    except Exception as exc:
        raise RuntimeError("Pillow/OpenCV no estan disponibles.") from exc
    image_rgb = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2RGB)
    image = Image.fromarray(image_rgb)
    image.thumbnail(max_size)
    return ImageTk.PhotoImage(image=image)
