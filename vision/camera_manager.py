import cv2
from contextlib import contextmanager


@contextmanager
def open_camera(index=0):
    camera = cv2.VideoCapture(index)
    try:
        if not camera.isOpened():
            raise RuntimeError(f"Cannot open camera {index}. Check permissions or try another index.")
        yield camera
    finally:
        camera.release()
