import ctypes

import cv2
import numpy as np

APP_WINDOW = "Dance Robot"
APP_WINDOW_READY = False
START_FULLSCREEN = True

BASE_WIDTH = 1280
BASE_HEIGHT = 720


def _detect_screen_size():
    try:
        user32 = ctypes.windll.user32
        width = int(user32.GetSystemMetrics(0))
        height = int(user32.GetSystemMetrics(1))
        if width >= BASE_WIDTH and height >= BASE_HEIGHT:
            return width, height
    except Exception:
        pass
    return 1920, 1080


FRAME_WIDTH, FRAME_HEIGHT = _detect_screen_size()
SCALE_X = FRAME_WIDTH / BASE_WIDTH
SCALE_Y = FRAME_HEIGHT / BASE_HEIGHT
SCALE = min(SCALE_X, SCALE_Y)


def sx(value):
    return int(round(value * SCALE_X))


def sy(value):
    return int(round(value * SCALE_Y))


def sf(value):
    return value * SCALE


def s(value):
    return max(1, int(round(value * SCALE)))


def create_frame():
    return np.zeros((FRAME_HEIGHT, FRAME_WIDTH, 3), dtype=np.uint8)


def fit_camera_frame(frame):
    height, width = frame.shape[:2]
    if width == FRAME_WIDTH and height == FRAME_HEIGHT:
        return frame
    if width > FRAME_WIDTH or height > FRAME_HEIGHT:
        interpolation = cv2.INTER_AREA
    else:
        interpolation = cv2.INTER_CUBIC
    return cv2.resize(frame, (FRAME_WIDTH, FRAME_HEIGHT), interpolation=interpolation)


def _apply_fullscreen():
    try:
        cv2.setWindowProperty(APP_WINDOW, cv2.WND_PROP_FULLSCREEN, cv2.WINDOW_FULLSCREEN)
        cv2.waitKey(50)
    except cv2.error:
        pass


def ensure_app_window(width=None, height=None):
    global APP_WINDOW_READY

    width = FRAME_WIDTH if width is None else width
    height = FRAME_HEIGHT if height is None else height

    if not APP_WINDOW_READY:
        cv2.namedWindow(APP_WINDOW, cv2.WINDOW_NORMAL)
        cv2.resizeWindow(APP_WINDOW, width, height)
        blank = np.zeros((height, width, 3), dtype=np.uint8)
        cv2.imshow(APP_WINDOW, blank)
        cv2.waitKey(100)
        if START_FULLSCREEN:
            _apply_fullscreen()
        APP_WINDOW_READY = True
    elif START_FULLSCREEN:
        _apply_fullscreen()

    return APP_WINDOW
