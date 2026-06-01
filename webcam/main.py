import cv2
import mediapipe as mp
import subprocess
import sys
import time
import numpy as np
import urllib.request
from pathlib import Path
from functools import lru_cache
from mediapipe.tasks import python
from mediapipe.tasks.python import vision
try:
    from PIL import Image, ImageDraw, ImageFont
    PIL_AVAILABLE = True
except Exception:
    PIL_AVAILABLE = False

from dance.dances import DANCES
from dance.player import commands_to_batch, play_dance

try:
    from .audio import (
        ensure_music_assets,
        pause_music,
        play_hit,
        play_menu_confirm,
        play_menu_navigate,
        play_miss,
        play_mode_start,
        play_music,
        stop_music,
        unpause_music,
    )
except ImportError:
    from webcam.audio import (
        ensure_music_assets,
        pause_music,
        play_hit,
        play_menu_confirm,
        play_menu_navigate,
        play_miss,
        play_mode_start,
        play_music,
        stop_music,
        unpause_music,
    )

VERSION = "0.4.121"

DEMO_MODE = False
MIRROR_VIEW = True
ROBOT_MIRROR = True
DANCE_TOGETHER_SPEED_PRESETS = {
    "1": 2.8,   # slow
    "2": 2.4,   # normal
    "3": 1.8,   # fast
    "4": 1.2,   # very fast
}
DEFAULT_DANCE_TOGETHER_SPEED = 2.4
APP_WINDOW = "Dance Robot"

try:
    from .window_util import (
        APP_WINDOW,
        BASE_HEIGHT,
        BASE_WIDTH,
        FRAME_HEIGHT,
        FRAME_WIDTH,
        START_FULLSCREEN,
        create_frame,
        ensure_app_window,
        fit_camera_frame,
        s,
        sf,
        sx,
        sy,
    )
except ImportError:
    from webcam.window_util import (
        APP_WINDOW,
        BASE_HEIGHT,
        BASE_WIDTH,
        FRAME_HEIGHT,
        FRAME_WIDTH,
        START_FULLSCREEN,
        create_frame,
        ensure_app_window,
        fit_camera_frame,
        s,
        sf,
        sx,
        sy,
    )
TARGET_PREVIEW_TIME = 1.0
CURRENT_LANG = "lt"
MTKC_LOGO_URL = "https://www.mtkc.lt/wp-content/uploads/2022/11/MTKC_LT_Juodas-01.png"
LOCAL_LOGO_PATH = Path(__file__).parent / "assets" / "mtkc_logo.png"

TEXTS = {
    "en": {
        "language_title": "Select Language",
        "language_english": "English",
        "language_lithuanian": "Lithuanian",
        "footer_lang": "ESC exit   |   F fullscreen",
        "starting": "Starting...",
        "looking_hub": "Looking for HUB...",
        "hub_not_found": "HUB not found",
        "turn_on_hub": "Turn on HUB and restart app",
        "hub_connected": "HUB Connected",
        "press_hub_button": "Press main button on HUB to start",
        "hub_ready_opening": "Opening menu...",
        "hub_ready": "HUB Ready",
        "demo_ready": "Demo Mode Ready",
        "demo_opening": "Opening menu...",
        "main_menu_title": "Dance Robot - Main Menu",
        "menu_track": "Track Movement",
        "menu_show": "Robot Dance Show",
        "menu_together": "Dance Together",
        "controls_line": "ESC back   |   SPACE pause/start   |   M mirror L/R",
        "calibrating_legs": "Calibrating legs in {seconds}...",
        "stand_still": "Stand still",
        "paused": "PAUSED",
        "press_space_then_still": "Press SPACE, then stand still for 5 seconds",
        "dance_together_title": "Dance Together",
        "press_space_calibrate": "Press SPACE to calibrate",
        "calibrating_in": "Calibrating in {seconds}...",
        "ready_in": "Ready in {seconds}...",
        "dance_complete": "Dance Complete!",
        "space_restart_esc_back": "SPACE restart   |   ESC back",
        "controls_together": "ESC back   |   SPACE pause/start/restart   |   M mirror L/R",
        "mirror_on": "Sides: Mirrored",
        "mirror_off": "Sides: Direct",
        "mirror_hint": "Click box or M to toggle L/R",
        "robot_dance_show_title": "Robot Dance Show",
        "waist_twist_hint": "Twist torso",
        "score_line": "Score: {score}  Hits: {hits}  Misses: {misses}",
        "speed_menu_title": "Select Speed",
        "speed_slow": "Slow",
        "speed_normal": "Normal",
        "speed_fast": "Fast",
        "speed_very_fast": "Very Fast",
        "speed_line": "Speed: {label}  ([ slower  ] faster)",
        "menu_hint": "Click or W/S / ↑↓ select   ENTER confirm   ESC change language",
        "menu_subtitle": "Music Carnivals",
        "exit_confirm_title": "Exit Application?",
        "exit_yes": "Yes",
        "exit_no": "No",
        "exit_confirm_hint": "Click or W/S / ↑↓ select   ENTER confirm   ESC cancel",
    },
    "lt": {
        "language_title": "Pasirinkite kalbą",
        "language_english": "Anglų",
        "language_lithuanian": "Lietuvių",
        "footer_lang": "ESC išeiti   |   F pilnas ekranas",
        "starting": "Paleidžiama...",
        "looking_hub": "Ieškoma HUB...",
        "hub_not_found": "HUB nerastas",
        "turn_on_hub": "Įjunkite HUB ir paleiskite programą iš naujo",
        "hub_connected": "HUB prijungtas",
        "press_hub_button": "Paspauskite pagrindinį HUB mygtuką, kad pradėtumėte",
        "hub_ready_opening": "Atidaromas meniu...",
        "hub_ready": "HUB paruoštas",
        "demo_ready": "Demonstracinis režimas paruoštas",
        "demo_opening": "Atidaromas meniu...",
        "main_menu_title": "Šokių robotas - Pagrindinis meniu",
        "menu_track": "Judesio sekimas",
        "menu_show": "Roboto šokių pasirodymas",
        "menu_together": "Šokime kartu",
        "controls_line": "ESC atgal   |   SPACE pauzė/pradėti   |   M veidrodis K/D",
        "calibrating_legs": "Kojų kalibravimas: {seconds}...",
        "stand_still": "Stovėkite ramiai",
        "paused": "PAUZĖ",
        "press_space_then_still": "Spauskite SPACE ir 5 s stovėkite ramiai",
        "dance_together_title": "Šokime kartu",
        "press_space_calibrate": "Spauskite SPACE, kad kalibruotumėte",
        "calibrating_in": "Kalibruojama: {seconds}...",
        "ready_in": "Pradžia po {seconds}...",
        "dance_complete": "Šokis baigtas!",
        "space_restart_esc_back": "SPACE iš naujo   |   ESC atgal",
        "controls_together": "ESC atgal   |   SPACE pauzė/pradėti/iš naujo   |   M veidrodis K/D",
        "mirror_on": "Pusės: veidrodinis",
        "mirror_off": "Pusės: tiesioginis",
        "mirror_hint": "Spustelėkite arba M — perjungti K/D",
        "robot_dance_show_title": "Roboto šokių pasirodymas",
        "waist_twist_hint": "Sukite liemenį",
        "score_line": "Taskai: {score}  Pataikyta: {hits}  Praleista: {misses}",
        "speed_menu_title": "Pasirinkite greitį",
        "speed_slow": "Lėtas",
        "speed_normal": "Vidutinis",
        "speed_fast": "Greitas",
        "speed_very_fast": "Labai greitas",
        "speed_line": "Greitis: {label}  ([ lėčiau  ] greičiau)",
        "menu_hint": "Spustelėkite arba W/S / ↑↓   ENTER patvirtinti   ESC keisti kalbą",
        "menu_subtitle": "Music Carnivals",
        "exit_confirm_title": "Išeiti iš programos?",
        "exit_yes": "Taip",
        "exit_no": "Ne",
        "exit_confirm_hint": "Spustelėkite arba W/S / ↑↓   ENTER patvirtinti   ESC atšaukti",

        # Abbreviations shown in Dance Together targets
        "lbl_left_arm": "K.R.",     # Kairė ranka
        "lbl_right_arm": "D.R.",    # Dešinė ranka
        "lbl_left_leg": "K.K.",     # Kairė koja
        "lbl_right_leg": "D.K.",    # Dešinė koja
        "lbl_waist_left": "L ←",    # Liemuo
        "lbl_waist_right": "L →",
        "lbl_waist_center": "L C",
    },
}

ARM_SEND_INTERVAL = 0.04
LEG_SEND_INTERVAL = 0.04
WAIST_SEND_INTERVAL = 0.04
MOTOR_BATCH_INTERVAL = 0.045

ARM_MIN_SEND_DELTA = 1
LEG_MIN_SEND_DELTA = 1
WAIST_MIN_SEND_DELTA = 1
MOTOR_MIN_SEND_DELTA = 2
MOTOR_IDLE_DEADBAND = 5

TRACK_SMOOTH_ALPHA = 0.78
TRACK_SMOOTH_FAST_ALPHA = 0.95
SCALE_FACTOR_MIN = 0.65
SCALE_FACTOR_MAX = 1.75

ARM_MAX = 180
LEG_MAX = 90
WAIST_MAX = 30

CALIBRATION_DELAY = 5.0
READY_DELAY = 5.0

ROOT = Path(__file__).resolve().parents[1]
READY_FILE = ROOT / "hub_ready.flag"
STATUS_FILE = ROOT / "hub_status.txt"
FONT_CANDIDATES = [
    str(Path(__file__).parent / "fonts" / "NotoSans-Regular.ttf"),
    str(Path(__file__).parent / "fonts" / "Inter-Regular.ttf"),
    r"C:\Windows\Fonts\arial.ttf",
    r"C:\Windows\Fonts\calibri.ttf",
    r"C:\Windows\Fonts\tahoma.ttf",
    r"C:\Windows\Fonts\segoeui.ttf",
]

LEG_BASELINE = {"LEFT": None, "RIGHT": None}
BODY_BASELINE = {}
LAST_SCALE_FACTOR = 1.0
MTKC_LOGO_CACHE = None
MTKC_LOGO_ATTEMPTED = False
MTKC_LOGO_SURFACE_CACHE = {}

model_path = Path(__file__).parent / "pose_landmarker_full.task"
if not model_path.exists():
    raise FileNotFoundError(f"Model file not found: {model_path}")

model_buffer = model_path.read_bytes()
if len(model_buffer) == 0:
    raise ValueError(f"Model file is empty: {model_path}")

BaseOptions = python.BaseOptions
PoseLandmarker = vision.PoseLandmarker
PoseLandmarkerOptions = vision.PoseLandmarkerOptions
VisionRunningMode = vision.RunningMode

options = PoseLandmarkerOptions(
    base_options=BaseOptions(model_asset_buffer=model_buffer),
    running_mode=VisionRunningMode.VIDEO,
    num_poses=1,
    min_pose_detection_confidence=0.5,
    min_pose_presence_confidence=0.5,
    min_tracking_confidence=0.5,
)


def clamp(value, lo, hi):
    return max(lo, min(hi, value))


def lerp_to_range(value, in_lo, in_hi, out_lo, out_hi):
    if in_hi == in_lo:
        return out_lo
    t = (value - in_lo) / (in_hi - in_lo)
    t = clamp(t, 0.0, 1.0)
    return out_lo + t * (out_hi - out_lo)


def deadzone(value, threshold):
    return 0 if abs(value) < threshold else value


def tr(key, **kwargs):
    text = TEXTS.get(CURRENT_LANG, TEXTS["lt"]).get(key, TEXTS["en"].get(key, key))
    if kwargs:
        return text.format(**kwargs)
    return text


@lru_cache(maxsize=8)
def get_ui_font(font_size):
    if not PIL_AVAILABLE:
        return None
    for candidate in FONT_CANDIDATES:
        candidate_path = Path(candidate)
        if candidate_path.exists():
            try:
                return ImageFont.truetype(str(candidate_path), font_size)
            except Exception:
                continue
    for family in ("arial.ttf", "segoeui.ttf", "calibri.ttf", "tahoma.ttf"):
        try:
            return ImageFont.truetype(family, font_size)
        except Exception:
            continue
    return None


def _needs_unicode_font(text):
    return PIL_AVAILABLE


@lru_cache(maxsize=256)
def _render_text_rgba(text, font_scale, color_bgr, thickness, outline):
    font_size = max(14, int(round(28 * font_scale)))
    font = get_ui_font(font_size)
    if font is None:
        return None

    stroke = max(1, thickness - 1) if outline else 0
    bbox = font.getbbox(text, stroke_width=stroke)
    pad = stroke + 2
    w = max(1, bbox[2] - bbox[0] + pad * 2)
    h = max(1, bbox[3] - bbox[1] + pad * 2)
    image = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    bgr = tuple(int(c) for c in color_bgr)
    rgb_color = (bgr[2], bgr[1], bgr[0])
    if outline:
        brightness = bgr[2] * 0.299 + bgr[1] * 0.587 + bgr[0] * 0.114
        stroke_rgb = (255, 255, 255) if brightness < 140 else (0, 0, 0)
    else:
        stroke_rgb = None
    draw.text(
        (pad - bbox[0], pad - bbox[1]),
        text,
        font=font,
        fill=(*rgb_color, 255),
        stroke_width=stroke,
        stroke_fill=(*stroke_rgb, 255) if stroke_rgb else None,
    )
    return np.array(image)


def measure_ui_text(text, font_scale=0.8, thickness=2, outline=True):
    if not isinstance(text, str):
        text = str(text)
    font_scale = sf(font_scale)
    thickness = max(1, s(thickness))
    if not PIL_AVAILABLE or not _needs_unicode_font(text):
        size = cv2.getTextSize(text, cv2.FONT_HERSHEY_SIMPLEX, font_scale, thickness)[0]
        return int(size[0]), int(size[1])

    rgba = _render_text_rgba(text, font_scale, (255, 255, 255), thickness, outline)
    if rgba is None:
        size = cv2.getTextSize(text, cv2.FONT_HERSHEY_SIMPLEX, font_scale, thickness)[0]
        return int(size[0]), int(size[1])
    return rgba.shape[1], rgba.shape[0]


def blit_rgba_text(frame, rgba, org):
    if rgba is None:
        return
    x, y = org
    h, w, _ = frame.shape
    th, tw = rgba.shape[:2]
    x0 = max(0, x)
    y0 = max(0, y)
    x1 = min(w, x + tw)
    y1 = min(h, y + th)
    if x0 >= x1 or y0 >= y1:
        return

    sx0 = x0 - x
    sy0 = y0 - y
    sx1 = sx0 + (x1 - x0)
    sy1 = sy0 + (y1 - y0)
    patch = rgba[sy0:sy1, sx0:sx1]
    alpha = patch[:, :, 3:4].astype(np.float32) / 255.0
    rgb = patch[:, :, :3].astype(np.float32)
    roi = frame[y0:y1, x0:x1].astype(np.float32)
    frame[y0:y1, x0:x1] = (alpha * rgb + (1.0 - alpha) * roi).astype(np.uint8)


def put_ui_text(frame, text, org, font_scale=0.8, color=(255, 255, 255), thickness=2, outline=True):
    if not isinstance(text, str):
        text = str(text)
    font_scale = sf(font_scale)
    thickness = max(1, s(thickness))
    if not PIL_AVAILABLE or not _needs_unicode_font(text):
        cv2.putText(frame, text, org, cv2.FONT_HERSHEY_SIMPLEX, font_scale, color, thickness, cv2.LINE_AA)
        return

    rgba = _render_text_rgba(text, font_scale, color, thickness, outline)
    if rgba is None:
        cv2.putText(frame, text, org, cv2.FONT_HERSHEY_SIMPLEX, font_scale, color, thickness, cv2.LINE_AA)
        return
    blit_rgba_text(frame, rgba, org)


def put_hud_text(frame, text, org, font_scale=0.8, color=(255, 255, 255), thickness=2):
    x, y = org
    put_ui_text(frame, text, (sx(x), sy(y)), font_scale=font_scale, color=color, thickness=thickness, outline=True)


def draw_gradient_background(frame, top_color=(38, 28, 52), bottom_color=(26, 40, 32)):
    h, w, _ = frame.shape
    t = np.linspace(0.0, 1.0, h, dtype=np.float32).reshape(h, 1, 1)
    top = np.array(top_color, dtype=np.float32).reshape(1, 1, 3)
    bottom = np.array(bottom_color, dtype=np.float32).reshape(1, 1, 3)
    frame[:] = (top * (1.0 - t) + bottom * t).astype(np.uint8)


# StepMania-inspired menu palette (BGR)
SM_YELLOW = (40, 210, 255)
SM_YELLOW_LIGHT = (170, 235, 255)
SM_YELLOW_DARK = (110, 220, 255)
SM_MENU_DIM = (175, 175, 180)
SM_MENU_ACTIVE = (255, 255, 255)
SM_BAR = (35, 35, 35)


def draw_stepmania_background(frame):
    h, w, _ = frame.shape
    horizon = int(h * 0.56)
    frame[:horizon, :] = SM_YELLOW

    cell = sx(44)
    for y in range(horizon, h, cell):
        row = (y - horizon) // cell
        for x in range(0, w, cell):
            col = x // cell
            color = SM_YELLOW_LIGHT if (row + col) % 2 == 0 else SM_YELLOW_DARK
            y2 = min(y + cell, h)
            x2 = min(x + cell, w)
            frame[y:y2, x:x2] = color

    fade = np.linspace(0.0, 0.18, h - horizon, dtype=np.float32).reshape(-1, 1, 1)
    floor = frame[horizon:, :].astype(np.float32)
    frame[horizon:, :] = np.clip(floor * (1.0 - fade), 0, 255).astype(np.uint8)


def _clean_logo_alpha(logo_bgra):
    if logo_bgra is None or logo_bgra.shape[2] < 4:
        return logo_bgra
    cleaned = logo_bgra.copy()
    alpha = cleaned[:, :, 3].astype(np.float32)
    # Drop soft export shadow/fringe pixels that cause grey halos when scaled.
    alpha = np.where(alpha >= 175, alpha, 0)
    cleaned[:, :, 3] = alpha.astype(np.uint8)
    return cleaned


def _resize_logo_high_quality(logo, target_w, target_h):
    src_h, src_w = logo.shape[:2]
    if target_w >= src_w:
        return cv2.resize(logo, (target_w, target_h), interpolation=cv2.INTER_CUBIC)
    big_w = max(target_w * 2, src_w)
    big_h = max(target_h * 2, int(src_h * (big_w / src_w)))
    enlarged = cv2.resize(logo, (big_w, big_h), interpolation=cv2.INTER_CUBIC)
    return cv2.resize(enlarged, (target_w, target_h), interpolation=cv2.INTER_AREA)


def get_prepared_logo_surface(target_w, bg_color_bgr=SM_YELLOW):
    cache_key = (target_w, bg_color_bgr)
    if cache_key in MTKC_LOGO_SURFACE_CACHE:
        return MTKC_LOGO_SURFACE_CACHE[cache_key]

    logo = get_mtkc_logo()
    if logo is None:
        return None

    logo = _clean_logo_alpha(logo)
    src_h, src_w = logo.shape[:2]
    target_h = max(1, int(src_h * (target_w / max(1, src_w))))
    scaled = _resize_logo_high_quality(logo, target_w, target_h)

    bg = np.array(bg_color_bgr, dtype=np.float32)
    if scaled.shape[2] == 4:
        alpha = scaled[:, :, 3].astype(np.float32) / 255.0
        rgb = scaled[:, :, :3].astype(np.float32)
        surface = (rgb * alpha[..., None] + bg * (1.0 - alpha[..., None])).astype(np.uint8)
    else:
        surface = scaled[:, :, :3]

    MTKC_LOGO_SURFACE_CACHE[cache_key] = surface
    return surface


def draw_logo_centered(frame, max_w=320, y_offset=36):
    surface = get_prepared_logo_surface(max_w, SM_YELLOW)
    if surface is None:
        return 0

    h, w, _ = frame.shape
    new_h, new_w = surface.shape[:2]
    x0 = (w - new_w) // 2
    y0 = y_offset
    y1 = y0 + new_h
    x1 = x0 + new_w
    if x0 < 0 or y0 < 0 or x1 > w or y1 > h:
        return 0

    frame[y0:y1, x0:x1] = surface
    return new_h


def draw_stepmania_menu_item(frame, text, y_center, selected):
    h, w, _ = frame.shape
    scale = 1.12 if selected else 0.88
    thickness = 3 if selected else 2
    if selected:
        color = SM_MENU_ACTIVE
        use_outline = False
    else:
        color = (28, 28, 32)
        use_outline = True

    tw, th = measure_ui_text(text, font_scale=scale, thickness=thickness, outline=use_outline)
    x = (w - tw) // 2
    bar_pad_x = max(sx(42), tw // 6 + sx(28))
    bar_h = th + sy(26)
    bar_top = y_center - bar_h // 2
    bar_bottom = bar_top + bar_h

    if selected:
        overlay = frame.copy()
        cv2.rectangle(
            overlay,
            (max(0, x - bar_pad_x), bar_top),
            (min(w, x + tw + bar_pad_x), bar_bottom),
            SM_BAR,
            -1,
        )
        cv2.addWeighted(overlay, 0.58, frame, 0.42, 0, frame)

    text_y = y_center - th // 2
    put_ui_text(
        frame,
        text,
        (x, text_y),
        font_scale=scale,
        color=color,
        thickness=thickness,
        outline=use_outline,
    )

    hit_x0 = max(0, x - bar_pad_x)
    hit_x1 = min(w, x + tw + bar_pad_x)
    return (hit_x0, bar_top, hit_x1, bar_bottom)


def compute_menu_layout(options):
    max_label_w = 0
    row_h = sy(54)
    for _, text in options:
        tw, th = measure_ui_text(text, font_scale=1.12, thickness=3, outline=False)
        max_label_w = max(max_label_w, tw)
        _, th_dim = measure_ui_text(text, font_scale=0.88, thickness=2, outline=True)
        row_h = max(row_h, max(th, th_dim) + sy(28))
    return max_label_w, row_h


def is_menu_up_key(key):
    return key in (ord("w"), ord("W"), 65362, 2490368)


def is_menu_down_key(key):
    return key in (ord("s"), ord("S"), 65364, 2621440)


def is_menu_confirm_key(key):
    return key in (13, 10, ord(" "))


def get_mtkc_logo():
    global MTKC_LOGO_CACHE, MTKC_LOGO_ATTEMPTED
    if MTKC_LOGO_ATTEMPTED:
        return MTKC_LOGO_CACHE
    MTKC_LOGO_ATTEMPTED = True
    try:
        if LOCAL_LOGO_PATH.exists():
            data = LOCAL_LOGO_PATH.read_bytes()
        else:
            with urllib.request.urlopen(MTKC_LOGO_URL, timeout=2.5) as response:
                data = response.read()
        arr = np.frombuffer(data, dtype=np.uint8)
        logo = cv2.imdecode(arr, cv2.IMREAD_UNCHANGED)
        MTKC_LOGO_CACHE = logo
        return logo
    except Exception:
        MTKC_LOGO_CACHE = None
        return None


def draw_logo_top_right(frame):
    logo = get_mtkc_logo()
    if logo is None:
        return

    h, w, _ = frame.shape
    max_w = 210
    scale = min(1.0, max_w / max(1, logo.shape[1]))
    new_w = max(1, int(logo.shape[1] * scale))
    new_h = max(1, int(logo.shape[0] * scale))
    logo_rs = cv2.resize(logo, (new_w, new_h), interpolation=cv2.INTER_AREA)

    x0 = w - new_w - 22
    y0 = 18
    x1 = x0 + new_w
    y1 = y0 + new_h
    if x0 < 0 or y0 < 0 or x1 > w or y1 > h:
        return

    if logo_rs.shape[2] == 4:
        alpha = logo_rs[:, :, 3:4].astype(np.float32) / 255.0
        rgb = logo_rs[:, :, :3].astype(np.float32)
        roi = frame[y0:y1, x0:x1].astype(np.float32)
        blended = alpha * rgb + (1.0 - alpha) * roi
        frame[y0:y1, x0:x1] = blended.astype(np.uint8)
    else:
        frame[y0:y1, x0:x1] = logo_rs[:, :, :3]


def mirror_ble_command(cmd):
    if ROBOT_MIRROR or cmd in ("RST", "BYE"):
        return cmd
    if cmd.startswith("M,"):
        parts = cmd.split(",")
        if len(parts) != 6:
            return cmd
        _, al, ar, ll, lr, w = parts
        return f"M,{ar},{al},{lr},{ll},{-int(w)}"
    if "," not in cmd:
        return cmd
    part, value_text = cmd.split(",", 1)
    part = part.strip().upper()
    if part == "AL":
        return f"AR,{value_text}"
    if part == "AR":
        return f"AL,{value_text}"
    if part == "LL":
        return f"LR,{value_text}"
    if part == "LR":
        return f"LL,{value_text}"
    if part == "W":
        try:
            return f"W,{-int(value_text)}"
        except ValueError:
            return cmd
    return cmd


def toggle_robot_mirror(ble_proc=None):
    global ROBOT_MIRROR
    ROBOT_MIRROR = not ROBOT_MIRROR
    if ble_proc is not None:
        send_to_ble(ble_proc, "RST")
    return ROBOT_MIRROR


def send_to_ble(proc, cmd):
    if DEMO_MODE:
        print("[DEMO SEND]", mirror_ble_command(cmd), flush=True)
        return
    if proc is None or proc.poll() is not None:
        return
    if proc.stdin:
        proc.stdin.write(mirror_ble_command(cmd) + "\n")
        proc.stdin.flush()


def send_motor_batch(proc, controls):
    cmd = (
        f"M,{controls['AL']},{controls['AR']},"
        f"{controls['LL']},{controls['LR']},{controls['W']}"
    )
    send_to_ble(proc, cmd)


def motor_batch_changed(controls, last_sent, min_delta=MOTOR_MIN_SEND_DELTA):
    for key in ("AL", "AR", "LL", "LR", "W"):
        value = controls[key]
        prev = last_sent.get(key)
        if prev is None or abs(value - prev) >= min_delta:
            return True
    return False


def motor_batch_big_change(controls, last_sent, threshold=10):
    for key in ("AL", "AR", "LL", "LR", "W"):
        prev = last_sent.get(key)
        if prev is None:
            return True
        if abs(controls[key] - prev) >= threshold:
            return True
    return False


def apply_control_deadband(controls, last_sent, band=MOTOR_IDLE_DEADBAND):
    if not last_sent or last_sent.get("AL") is None:
        return controls
    stable = dict(controls)
    for key in ("AL", "AR", "LL", "LR", "W"):
        prev = last_sent.get(key)
        if prev is not None and abs(stable[key] - prev) < band:
            stable[key] = prev
    return stable


def open_window(name, width=None, height=None):
    return ensure_app_window(width, height)


def read_status():
    if STATUS_FILE.exists():
        return STATUS_FILE.read_text(encoding="utf-8").strip()
    return "STARTING"


def draw_center_text(frame, lines):
    h, w, _ = frame.shape
    y = h // 2 - (len(lines) * sy(45)) // 2
    for line in lines:
        tw, _ = measure_ui_text(line, font_scale=0.9, thickness=2)
        x = (w - tw) // 2
        put_ui_text(frame, line, (x, y), font_scale=0.9, color=(255, 255, 255), thickness=2)
        y += sy(45)


def show_startup_screen():
    window_name = ensure_app_window()

    while True:
        frame = create_frame()
        draw_stepmania_background(frame)
        status = read_status()
        draw_logo_centered(frame, max_w=sx(280), y_offset=sy(24))

        if DEMO_MODE:
            lines = [tr("demo_ready"), tr("demo_opening")]
            draw_center_text(frame, lines)
            cv2.imshow(window_name, frame)
            cv2.waitKey(800)
            return True

        if status == "STARTING":
            lines = [tr("starting")]
        elif status in ["LOOKING_FOR_HUB", "SCANNING"]:
            lines = [tr("looking_hub")]
        elif status == "HUB_NOT_FOUND":
            lines = [tr("hub_not_found"), "", tr("turn_on_hub")]
        elif status in ["HUB_CONNECTED", "CONNECTED"]:
            lines = [tr("hub_connected")]
        elif status in ["PRESS_BUTTON", "CONNECTED_WAITING_BUTTON"]:
            lines = [tr("hub_connected"), "", tr("press_hub_button")]
        elif status == "READY":
            lines = [tr("hub_ready"), "", tr("hub_ready_opening")]
            draw_center_text(frame, lines)
            cv2.imshow(window_name, frame)
            cv2.waitKey(800)
            return True
        else:
            lines = [tr("starting")]

        draw_center_text(frame, lines)
        cv2.imshow(window_name, frame)

        key = cv2.waitKey(100) & 0xFF
        if key == 27:
            if confirm_exit():
                return False


def confirm_exit():
    choice = show_menu(
        tr("exit_confirm_title"),
        [("1", tr("exit_yes")), ("2", tr("exit_no"))],
        footer=tr("exit_confirm_hint"),
    )
    if choice == "1":
        return True
    return False


def set_fullscreen(window_name, is_fullscreen):
    if is_fullscreen:
        cv2.setWindowProperty(window_name, cv2.WND_PROP_FULLSCREEN, cv2.WINDOW_FULLSCREEN)
    else:
        cv2.setWindowProperty(window_name, cv2.WND_PROP_FULLSCREEN, cv2.WINDOW_NORMAL)


def show_menu(title, options, footer=None):
    window_name = ensure_app_window()

    selected = 0
    menu_state = {"selected": 0, "confirm": None}

    if footer is None:
        footer = tr("menu_hint")

    _, row_h = compute_menu_layout(options)

    def on_menu_mouse(event, x, y, flags, param):
        hitboxes, state = param
        if event == cv2.EVENT_MOUSEMOVE:
            for idx, (x0, y0, x1, y1) in enumerate(hitboxes):
                if x0 <= x <= x1 and y0 <= y <= y1:
                    if state["selected"] != idx:
                        state["selected"] = idx
                        play_menu_navigate()
                    return
        elif event == cv2.EVENT_LBUTTONDOWN:
            for idx, (x0, y0, x1, y1) in enumerate(hitboxes):
                if x0 <= x <= x1 and y0 <= y <= y1:
                    state["selected"] = idx
                    state["confirm"] = idx
                    play_menu_confirm()
                    return

    cv2.setMouseCallback(window_name, on_menu_mouse, ([], menu_state))

    while True:
        frame = create_frame()
        draw_stepmania_background(frame)

        h, w, _ = frame.shape
        logo_h = draw_logo_centered(frame, max_w=sx(340), y_offset=sy(28))

        title_y = sy(34) + logo_h + sy(18)
        title_w, title_h = measure_ui_text(title, font_scale=1.05, thickness=3, outline=True)
        put_ui_text(
            frame,
            title,
            ((w - title_w) // 2, title_y),
            font_scale=1.05,
            color=(28, 28, 32),
            thickness=3,
            outline=True,
        )

        menu_start_y = title_y + title_h + sy(56)
        y = menu_start_y
        hitboxes = []
        selected = menu_state["selected"]
        for idx, (_, text) in enumerate(options):
            box = draw_stepmania_menu_item(frame, text, y, selected=(idx == selected))
            hitboxes.append(box)
            y += row_h

        info_lines = [
            f"Dance Robot v{VERSION}" + ("  DEMO" if DEMO_MODE else ""),
            tr("menu_subtitle"),
        ]
        info_y = sy(28)
        for line in info_lines:
            put_ui_text(frame, line, (sx(28), info_y + sy(18)), font_scale=0.58, color=(35, 35, 35), thickness=2, outline=True)
            info_y += sy(28)

        footer_w, _ = measure_ui_text(footer, font_scale=0.52, thickness=2, outline=True)
        put_ui_text(frame, footer, ((w - footer_w) // 2, h - sy(22)), font_scale=0.52, color=(60, 60, 60), thickness=2, outline=True)

        cv2.setMouseCallback(window_name, on_menu_mouse, (hitboxes, menu_state))
        cv2.imshow(window_name, frame)

        if menu_state["confirm"] is not None:
            choice = options[menu_state["confirm"]][0]
            cv2.setMouseCallback(window_name, lambda *args: None)
            return choice

        key = cv2.waitKeyEx(30)

        if key == 27:
            cv2.setMouseCallback(window_name, lambda *args: None)
            return "EXIT"
        elif is_menu_up_key(key):
            menu_state["selected"] = (menu_state["selected"] - 1) % len(options)
            play_menu_navigate()
        elif is_menu_down_key(key):
            menu_state["selected"] = (menu_state["selected"] + 1) % len(options)
            play_menu_navigate()
        elif is_menu_confirm_key(key):
            play_menu_confirm()
            cv2.setMouseCallback(window_name, lambda *args: None)
            return options[menu_state["selected"]][0]
        elif key != -1 and key != 255:
            key_char = chr(key & 0xFF)
            for idx, (option_key, _) in enumerate(options):
                if key_char == option_key:
                    menu_state["selected"] = idx
                    play_menu_confirm()
                    cv2.setMouseCallback(window_name, lambda *args: None)
                    return option_key
            if key_char.isdigit():
                digit = int(key_char)
                if 1 <= digit <= len(options):
                    play_menu_confirm()
                    cv2.setMouseCallback(window_name, lambda *args: None)
                    return options[digit - 1][0]


def landmark_ok(lm):
    if hasattr(lm, "visibility"):
        return lm.visibility >= 0.35
    return True


def compute_body_scale(landmarks):
    ls, rs = landmarks[11], landmarks[12]
    lh, rh = landmarks[23], landmarks[24]
    shoulder_mid_y = (ls.y + rs.y) / 2.0
    hip_mid_y = (lh.y + rh.y) / 2.0
    torso = abs(hip_mid_y - shoulder_mid_y)
    shoulder_w = abs(ls.x - rs.x)
    return max(0.10, (torso + shoulder_w) / 2.0)


def get_scale_factor(landmarks):
    global LAST_SCALE_FACTOR
    ref_scale = BODY_BASELINE.get("scale")
    if ref_scale is None:
        return 1.0

    ls, rs, lh, rh = landmarks[11], landmarks[12], landmarks[23], landmarks[24]
    if not all(landmark_ok(lm) for lm in (ls, rs)):
        return LAST_SCALE_FACTOR
    if not all(landmark_ok(lm) for lm in (lh, rh)):
        # Too close — upper body only; avoid over-amplifying arm jitter.
        return min(LAST_SCALE_FACTOR, 1.0)

    current_scale = compute_body_scale(landmarks)
    factor = ref_scale / current_scale
    factor = clamp(factor, SCALE_FACTOR_MIN, SCALE_FACTOR_MAX)
    LAST_SCALE_FACTOR = factor
    return factor


def arm_control(shoulder, wrist, scale_factor=1.0):
    if not landmark_ok(shoulder) or not landmark_ok(wrist):
        return 0
    arm_raise = (shoulder.y - wrist.y) * 1.7 * scale_factor
    value = int(round(lerp_to_range(arm_raise, 0.00, 0.40, 0, ARM_MAX)))
    return clamp(value, 0, ARM_MAX)


def leg_knee_to_hip(knee, hip, side, scale_factor=1.0):
    if not landmark_ok(knee) or not landmark_ok(hip):
        return 0
    if LEG_BASELINE[side] is None:
        return 0

    current_dist = abs(knee.y - hip.y)
    baseline = LEG_BASELINE[side]
    lift = (baseline - current_dist) * scale_factor

    if lift < baseline * 0.08:
        return 0

    value = int(round(lerp_to_range(lift, baseline * 0.08, baseline * 0.40, 0, LEG_MAX)))
    return clamp(value, 0, LEG_MAX)


def waist_control_z(left_shoulder, right_shoulder):
    if not landmark_ok(left_shoulder) or not landmark_ok(right_shoulder):
        return 0

    z_diff = left_shoulder.z - right_shoulder.z
    value = int(round(lerp_to_range(z_diff, -0.18, 0.18, -WAIST_MAX, WAIST_MAX)))
    value = deadzone(value, 5)
    return clamp(value, -WAIST_MAX, WAIST_MAX)


def calibrate_body(landmarks):
    global LAST_SCALE_FACTOR
    LEG_BASELINE["LEFT"] = abs(landmarks[25].y - landmarks[23].y)
    LEG_BASELINE["RIGHT"] = abs(landmarks[26].y - landmarks[24].y)
    BODY_BASELINE["left_hip_knee"] = LEG_BASELINE["LEFT"]
    BODY_BASELINE["right_hip_knee"] = LEG_BASELINE["RIGHT"]
    BODY_BASELINE["scale"] = compute_body_scale(landmarks)
    LAST_SCALE_FACTOR = 1.0
    print("[BODY CALIBRATED]", BODY_BASELINE, flush=True)


def compute_controls(landmarks):
    ls = landmarks[11]
    rs = landmarks[12]
    lw = landmarks[15]
    rw = landmarks[16]
    lh = landmarks[23]
    rh = landmarks[24]
    lk = landmarks[25]
    rk = landmarks[26]
    scale_factor = get_scale_factor(landmarks)

    return {
        "AL": arm_control(ls, lw, scale_factor),
        "AR": arm_control(rs, rw, scale_factor),
        "LL": leg_knee_to_hip(lk, lh, "LEFT", scale_factor),
        "LR": leg_knee_to_hip(rk, rh, "RIGHT", scale_factor),
        "W": waist_control_z(ls, rs),
    }


def smooth_controls(current, previous, alpha=TRACK_SMOOTH_ALPHA, fast_alpha=TRACK_SMOOTH_FAST_ALPHA):
    if previous is None:
        return dict(current)
    out = {}
    for key, value in current.items():
        prev = previous.get(key, value)
        diff = abs(value - prev)
        if diff >= 14:
            blend = fast_alpha
        elif diff >= 7:
            blend = (alpha + fast_alpha) / 2.0
        else:
            blend = alpha
        out[key] = int(round(prev * (1.0 - blend) + value * blend))
    return out


def mirror_x(x, width):
    return width - x if MIRROR_VIEW else x


def draw_landmarks(frame, landmarks):
    h, w, _ = frame.shape
    points = {
        0: "HEAD", 11: "LS", 12: "RS", 15: "LW", 16: "RW",
        23: "LH", 24: "RH", 25: "LK", 26: "RK", 31: "LTOE", 32: "RTOE",
    }
    connections = [
        (0, 11), (0, 12), (11, 12), (11, 15), (12, 16),
        (11, 23), (12, 24), (23, 24), (23, 25), (24, 26),
        (25, 31), (26, 32),
    ]

    for a, b in connections:
        if a >= len(landmarks) or b >= len(landmarks):
            continue
        x1 = mirror_x(int(landmarks[a].x * w), w)
        y1 = int(landmarks[a].y * h)
        x2 = mirror_x(int(landmarks[b].x * w), w)
        y2 = int(landmarks[b].y * h)
        cv2.line(frame, (x1, y1), (x2, y2), (255, 0, 0), s(2))

    for idx, label in points.items():
        lm = landmarks[idx]
        x = mirror_x(int(lm.x * w), w)
        y = int(lm.y * h)
        cv2.circle(frame, (x, y), s(7), (0, 255, 255), -1)
        cv2.putText(frame, label, (x + s(7), y - s(7)), cv2.FONT_HERSHEY_SIMPLEX,
                    sf(0.45), (0, 255, 255), max(1, s(1)), cv2.LINE_AA)


def draw_mirror_toggle(frame, mirror_on):
    h, w, _ = frame.shape
    label = tr("mirror_on") if mirror_on else tr("mirror_off")
    hint = tr("mirror_hint")
    pad_x = sx(14)
    pad_y = sy(10)
    label_w, label_h = measure_ui_text(label, font_scale=0.62, thickness=2, outline=True)
    hint_w, hint_h = measure_ui_text(hint, font_scale=0.48, thickness=2, outline=True)
    box_w = max(label_w, hint_w) + pad_x * 2
    box_h = label_h + hint_h + pad_y * 3
    x1 = w - sx(20)
    x0 = x1 - box_w
    y0 = sy(20)
    y1 = y0 + box_h

    overlay = frame.copy()
    color = (40, 170, 60) if mirror_on else (80, 120, 220)
    cv2.rectangle(overlay, (x0, y0), (x1, y1), color, -1)
    cv2.addWeighted(overlay, 0.72, frame, 0.28, 0, frame)
    cv2.rectangle(frame, (x0, y0), (x1, y1), (255, 255, 255), s(2))

    put_ui_text(
        frame,
        label,
        (x0 + pad_x, y0 + pad_y),
        font_scale=0.62,
        color=(255, 255, 255),
        thickness=2,
        outline=True,
    )
    put_ui_text(
        frame,
        hint,
        (x0 + pad_x, y0 + pad_y + label_h + sy(6)),
        font_scale=0.48,
        color=(240, 240, 240),
        thickness=2,
        outline=True,
    )
    return (x0, y0, x1, y1)


def draw_tracking_ui(frame, paused, calibrating, countdown_remaining):
    put_hud_text(frame, tr("controls_line"), (20, 40), font_scale=0.65, color=(255, 255, 255), thickness=2)

    if calibrating:
        put_hud_text(frame, tr("calibrating_legs", seconds=countdown_remaining), (390, 330), font_scale=1.5, color=(0, 255, 255), thickness=3)
        put_hud_text(frame, tr("stand_still"), (520, 390), font_scale=1.0, color=(255, 255, 255), thickness=2)

    elif paused:
        put_hud_text(frame, tr("paused"), (520, 320), font_scale=1.5, color=(0, 0, 255), thickness=3)
        put_hud_text(frame, tr("press_space_then_still"), (320, 380), font_scale=0.85, color=(0, 255, 255), thickness=2)


def get_target_label(part, value):
    if CURRENT_LANG == "lt":
        if part == "AL":
            return tr("lbl_left_arm")
        if part == "AR":
            return tr("lbl_right_arm")
        if part == "LL":
            return tr("lbl_left_leg")
        if part == "LR":
            return tr("lbl_right_leg")
        if part == "W":
            if value > 5:
                return tr("lbl_waist_right")
            if value < -5:
                return tr("lbl_waist_left")
            return tr("lbl_waist_center")

    if part == "AL":
        return "L.A."
    if part == "AR":
        return "R.A."
    if part == "LL":
        return "L.L."
    if part == "LR":
        return "R.L."
    if part == "W":
        if value > 5:
            return "W →"
        if value < -5:
            return "W ←"
        return "W C"
    return part


def get_target_point(part, value, landmarks, frame_w, frame_h):
    ls, rs = landmarks[11], landmarks[12]
    lw, rw = landmarks[15], landmarks[16]
    lh, rh = landmarks[23], landmarks[24]
    lk, rk = landmarks[25], landmarks[26]

    if part == "AL":
        x = ls.x
        y = ls.y - (value / 180.0) * 0.40
        check_lm = lw
        tolerance = 28
        anchor_x = ls.x
        anchor_y = ls.y

    elif part == "AR":
        x = rs.x
        y = rs.y - (value / 180.0) * 0.40
        check_lm = rw
        tolerance = 28
        anchor_x = rs.x
        anchor_y = rs.y

    elif part == "LL":
        baseline = BODY_BASELINE.get("left_hip_knee", 0.20)
        x = lk.x
        y = lh.y + baseline * (1.0 - (value / 90.0) * 0.40)
        check_lm = lk
        tolerance = 20
        anchor_x = lh.x
        anchor_y = lh.y

    elif part == "LR":
        baseline = BODY_BASELINE.get("right_hip_knee", 0.20)
        x = rk.x
        y = rh.y + baseline * (1.0 - (value / 90.0) * 0.40)
        check_lm = rk
        tolerance = 20
        anchor_x = rh.x
        anchor_y = rh.y

    elif part == "W":
        center_x = (lh.x + rh.x) / 2
        center_y = (lh.y + rh.y) / 2
        x = center_x + (value / 30.0) * 0.18
        y = center_y
        check_lm = None
        tolerance = 14
        anchor_x = center_x
        anchor_y = center_y

    else:
        return None

    px = mirror_x(int(x * frame_w), frame_w)
    py = int(y * frame_h)
    anchor_px = mirror_x(int(anchor_x * frame_w), frame_w)
    anchor_py = int(anchor_y * frame_h)
    return {
        "part": part,
        "value": value,
        "label": get_target_label(part, value),
        "px": px,
        "py": py,
        "anchor_px": anchor_px,
        "anchor_py": anchor_py,
        "check": check_lm,
        "tolerance": tolerance,
        "hit": False,
        "color": (255, 255, 255),
        "frame_w": frame_w,
        "frame_h": frame_h,
    }


def check_target_hit(target, landmarks):
    part = target["part"]
    controls = compute_controls(landmarks)
    current = controls.get(part)
    if current is None:
        return False

    target_value = target["value"]
    tolerance = target["tolerance"]

    if part in ("AL", "AR", "LL", "LR"):
        if target_value == 0:
            return current <= tolerance
        return abs(current - target_value) <= tolerance

    if part == "W":
        return abs(current - target_value) <= tolerance

    return False


def draw_transparent_circle(frame, target, alpha=0.42, radius=46):
    x = target["px"]
    y = target["py"]
    color = target["color"]
    radius = s(radius)
    overlay = frame.copy()

    cv2.circle(overlay, (x, y), radius, color, -1)
    cv2.circle(overlay, (x, y), radius, (255, 255, 255), s(3))
    cv2.addWeighted(overlay, alpha, frame, 1 - alpha, 0, frame)

    label = target["label"]
    lw, lh = measure_ui_text(label, font_scale=0.75, thickness=2)
    put_ui_text(frame, label, (x - lw // 2, y + s(8) - lh // 2), font_scale=0.75, color=(255, 255, 255), thickness=2)


def draw_curved_arrow(img, start, end, color, thickness=10, curvature=0.20):
    x0, y0 = start
    x1, y1 = end
    dx = x1 - x0
    dy = y1 - y0
    dist = float((dx * dx + dy * dy) ** 0.5)
    if dist < 2:
        return

    # Perpendicular (normalized)
    px = -dy / dist
    py = dx / dist

    # Quadratic Bezier control point
    cx = int(round((x0 + x1) / 2 + px * dist * curvature))
    cy = int(round((y0 + y1) / 2 + py * dist * curvature))

    steps = max(12, int(dist / 12))
    pts = []
    for i in range(steps + 1):
        t = i / steps
        xt = (1 - t) * (1 - t) * x0 + 2 * (1 - t) * t * cx + t * t * x1
        yt = (1 - t) * (1 - t) * y0 + 2 * (1 - t) * t * cy + t * t * y1
        pts.append((int(round(xt)), int(round(yt))))

    for a, b in zip(pts, pts[1:]):
        cv2.line(img, a, b, color, thickness, cv2.LINE_AA)

    # Arrow head from last segment direction
    p2 = pts[-2]
    p3 = pts[-1]
    vx = p3[0] - p2[0]
    vy = p3[1] - p2[1]
    vlen = float((vx * vx + vy * vy) ** 0.5) or 1.0
    ux = vx / vlen
    uy = vy / vlen

    head_len = max(14, int(thickness * 2.2))
    head_w = max(10, int(thickness * 1.4))

    left = (
        int(round(p3[0] - ux * head_len - uy * head_w)),
        int(round(p3[1] - uy * head_len + ux * head_w)),
    )
    right = (
        int(round(p3[0] - ux * head_len + uy * head_w)),
        int(round(p3[1] - uy * head_len - ux * head_w)),
    )
    cv2.fillConvexPoly(img, np.array([p3, left, right], dtype=np.int32), color, cv2.LINE_AA)


def draw_twist_arc_arrow(img, center, direction, color, radius=64, thickness=9):
    cx, cy = center
    if direction > 0:
        start_deg, end_deg = 230, 310
    elif direction < 0:
        start_deg, end_deg = -50, -130
    else:
        # Center: show short symmetric arcs (neutral waist)
        cv2.ellipse(img, (cx, cy), (radius, radius), 0, 220, 320, color, max(2, thickness - 3), cv2.LINE_AA)
        cv2.ellipse(img, (cx, cy), (radius, radius), 0, 40, 140, color, max(2, thickness - 3), cv2.LINE_AA)
        return

    cv2.ellipse(img, (cx, cy), (radius, radius), 0, start_deg, end_deg, color, thickness, cv2.LINE_AA)

    # Arrow head tangent to the arc end
    end_rad = np.deg2rad(end_deg)
    tip_x = int(round(cx + radius * np.cos(end_rad)))
    tip_y = int(round(cy + radius * np.sin(end_rad)))

    # Tangent direction for clockwise/counter-clockwise feeling
    tx = -np.sin(end_rad)
    ty = np.cos(end_rad)
    if direction < 0:
        tx, ty = -tx, -ty

    tlen = float((tx * tx + ty * ty) ** 0.5) or 1.0
    tx /= tlen
    ty /= tlen

    head_len = max(14, int(thickness * 2.0))
    head_w = max(10, int(thickness * 1.3))
    left = (
        int(round(tip_x - tx * head_len - ty * head_w)),
        int(round(tip_y - ty * head_len + tx * head_w)),
    )
    right = (
        int(round(tip_x - tx * head_len + ty * head_w)),
        int(round(tip_y - ty * head_len - tx * head_w)),
    )
    cv2.fillConvexPoly(img, np.array([(tip_x, tip_y), left, right], dtype=np.int32), color, cv2.LINE_AA)


def draw_target_guide(frame, target, alpha=0.40):
    part = target["part"]
    color = target["color"]
    x = target["px"]
    y = target["py"]
    ax = target.get("anchor_px", x)
    ay = target.get("anchor_py", y)
    overlay = frame.copy()

    # Draw a "ghost limb" guide instead of only circles.
    if part in ("AL", "AR", "LL", "LR"):
        cv2.line(overlay, (ax, ay), (x, y), color, s(8))
        cv2.circle(overlay, (ax, ay), s(12), (255, 255, 255), s(2))
        cv2.circle(overlay, (x, y), s(20), color, -1)
        cv2.circle(overlay, (x, y), s(24), (255, 255, 255), s(2))
    elif part == "W":
        cv2.circle(overlay, (ax, ay), s(18), (255, 255, 255), s(2))
        twist_dir = 0
        if target.get("value", 0) > 5:
            twist_dir = 1
        elif target.get("value", 0) < -5:
            twist_dir = -1

        draw_twist_arc_arrow(overlay, (ax, ay), twist_dir, color, radius=s(64), thickness=s(9))
        cv2.circle(overlay, (ax, ay), s(10), color, -1)
    else:
        cv2.circle(overlay, (x, y), s(24), color, -1)
        cv2.circle(overlay, (x, y), s(24), (255, 255, 255), s(2))

    cv2.addWeighted(overlay, alpha, frame, 1 - alpha, 0, frame)

    label = target["label"]
    lw, lh = measure_ui_text(label, font_scale=0.7, thickness=2)
    put_ui_text(frame, label, (x - lw // 2, y - lh - sy(12)), font_scale=0.7, color=(255, 255, 255), thickness=2)

    if part == "W":
        hint = tr("waist_twist_hint")
        hw, hh = measure_ui_text(hint, font_scale=0.62, thickness=2)
        put_ui_text(frame, hint, (ax - hw // 2, ay + sy(88)), font_scale=0.62, color=(255, 255, 255), thickness=2)


def get_current_part_point(part, landmarks, frame_w, frame_h):
    if landmarks is None:
        return None

    if part == "AL":
        lm = landmarks[15]  # left wrist
        return mirror_x(int(lm.x * frame_w), frame_w), int(lm.y * frame_h)
    if part == "AR":
        lm = landmarks[16]  # right wrist
        return mirror_x(int(lm.x * frame_w), frame_w), int(lm.y * frame_h)
    if part == "LL":
        lm = landmarks[25]  # left knee
        return mirror_x(int(lm.x * frame_w), frame_w), int(lm.y * frame_h)
    if part == "LR":
        lm = landmarks[26]  # right knee
        return mirror_x(int(lm.x * frame_w), frame_w), int(lm.y * frame_h)
    if part == "W":
        lh = landmarks[23]
        rh = landmarks[24]
        cx = (lh.x + rh.x) / 2
        cy = (lh.y + rh.y) / 2
        return mirror_x(int(cx * frame_w), frame_w), int(cy * frame_h)
    return None


def draw_player_progress_guide(frame, target, landmarks, frame_w, frame_h, alpha=0.35):
    current = get_current_part_point(target["part"], landmarks, frame_w, frame_h)
    if current is None:
        return

    tx, ty = target["px"], target["py"]
    cx, cy = current
    overlay = frame.copy()

    # Path from current body position to required target.
    cv2.line(overlay, (cx, cy), (tx, ty), (0, 255, 255), s(4), cv2.LINE_AA)

    cv2.circle(overlay, (cx, cy), s(16), (0, 255, 255), -1)
    cv2.circle(overlay, (cx, cy), s(20), (255, 255, 255), s(2))

    cv2.addWeighted(overlay, alpha, frame, 1 - alpha, 0, frame)


def parse_targets(commands, landmarks, frame_w, frame_h):
    targets = []
    for cmd in commands:
        if cmd == "RST" or "," not in cmd:
            continue

        part, value_text = cmd.split(",", 1)
        try:
            value = int(value_text)
        except ValueError:
            continue

        # Center target for waist is useful; zero arms/legs are not.
        if value == 0 and part != "W":
            continue

        target = get_target_point(part, value, landmarks, frame_w, frame_h)
        if target is not None:
            targets.append(target)
    return targets


def track_movement_mode(ble_proc):
    cap = cv2.VideoCapture(0)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, FRAME_WIDTH)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, FRAME_HEIGHT)

    if not cap.isOpened():
        raise RuntimeError("Could not open webcam")

    window_name = ensure_app_window()

    paused = True
    calibration_countdown_start = None

    last_sent = {"AL": None, "AR": None, "LL": None, "LR": None, "W": None}
    smoothed_controls = None
    last_motor_send = 0
    latest_landmarks = None
    mirror_hitbox = None

    def on_mirror_mouse(event, x, y, flags, param):
        nonlocal mirror_hitbox, last_sent
        if event != cv2.EVENT_LBUTTONDOWN or mirror_hitbox is None:
            return
        x0, y0, x1, y1 = mirror_hitbox
        if x0 <= x <= x1 and y0 <= y <= y1:
            toggle_robot_mirror(ble_proc)
            last_sent = {k: None for k in last_sent}

    cv2.setMouseCallback(window_name, on_mirror_mouse)

    with PoseLandmarker.create_from_options(options) as landmarker:
        frame_idx = 0
        while True:
            ok, frame = cap.read()
            if not ok:
                break

            frame = fit_camera_frame(frame)
            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
            timestamp_ms = int(cap.get(cv2.CAP_PROP_POS_MSEC))
            if timestamp_ms <= 0:
                timestamp_ms = frame_idx * 33

            result = landmarker.detect_for_video(mp_image, timestamp_ms)
            display_frame = cv2.flip(frame, 1) if MIRROR_VIEW else frame.copy()

            if result.pose_landmarks:
                latest_landmarks = result.pose_landmarks[0]
                draw_landmarks(display_frame, latest_landmarks)

            calibrating = calibration_countdown_start is not None
            countdown_remaining = 0

            if calibrating:
                elapsed = time.time() - calibration_countdown_start
                countdown_remaining = max(0, int(np.ceil(CALIBRATION_DELAY - elapsed)))
                if elapsed >= CALIBRATION_DELAY:
                    if latest_landmarks is not None:
                        calibrate_body(latest_landmarks)
                        paused = False
                        calibration_countdown_start = None
                        last_sent = {k: None for k in last_sent}
                        send_to_ble(ble_proc, "RST")
                    else:
                        calibration_countdown_start = time.time()

            elif not paused and latest_landmarks is not None:
                raw_controls = compute_controls(latest_landmarks)
                smoothed_controls = smooth_controls(raw_controls, smoothed_controls)
                controls = apply_control_deadband(smoothed_controls, last_sent)
                now = time.time()

                if motor_batch_changed(controls, last_sent):
                    send_now = (
                        motor_batch_big_change(controls, last_sent)
                        or now - last_motor_send >= MOTOR_BATCH_INTERVAL
                    )
                    if send_now:
                        send_motor_batch(ble_proc, controls)
                        last_sent = dict(controls)
                        last_motor_send = now

            draw_tracking_ui(display_frame, paused, calibrating, countdown_remaining)
            mirror_hitbox = draw_mirror_toggle(display_frame, ROBOT_MIRROR)
            cv2.imshow(window_name, display_frame)

            key = cv2.waitKey(1) & 0xFF
            if key == 27:
                send_to_ble(ble_proc, "RST")
                cap.release()
                cv2.setMouseCallback(window_name, lambda *args: None)
                return "BACK"
            elif key in (ord("m"), ord("M")):
                toggle_robot_mirror(ble_proc)
                last_sent = {k: None for k in last_sent}
            elif key == ord(" "):
                if paused:
                    send_to_ble(ble_proc, "RST")
                    calibration_countdown_start = time.time()
                    LEG_BASELINE["LEFT"] = None
                    LEG_BASELINE["RIGHT"] = None
                else:
                    paused = True
                    send_to_ble(ble_proc, "RST")

            frame_idx += 1

    cap.release()
    send_to_ble(ble_proc, "RST")
    return "BACK"


def dance_show_mode(ble_proc):
    dance_options = [(key, dance["name"]) for key, dance in DANCES.items()]
    while True:
        choice = show_menu(tr("robot_dance_show_title"), dance_options)
        if choice == "EXIT":
            return "BACK"

        dance = DANCES[choice]

        def send_func(cmd):
            send_to_ble(ble_proc, cmd)

        play_dance(send_func, dance)


def dance_speed_label(speed_value):
    if speed_value >= 2.6:
        return tr("speed_slow")
    if speed_value >= 2.1:
        return tr("speed_normal")
    if speed_value >= 1.5:
        return tr("speed_fast")
    return tr("speed_very_fast")


def choose_dance_speed():
    speed_options = [
        ("1", tr("speed_slow")),
        ("2", tr("speed_normal")),
        ("3", tr("speed_fast")),
        ("4", tr("speed_very_fast")),
    ]
    choice = show_menu(tr("speed_menu_title"), speed_options)
    if choice == "EXIT":
        return None
    return DANCE_TOGETHER_SPEED_PRESETS.get(choice, DEFAULT_DANCE_TOGETHER_SPEED)


def dance_together_mode(ble_proc):
    dance_options = [(key, dance["name"]) for key, dance in DANCES.items()]

    while True:
        choice = show_menu(tr("dance_together_title"), dance_options)
        if choice == "EXIT":
            return "BACK"

        speed = choose_dance_speed()
        if speed is None:
            continue

        result = run_dance_together(ble_proc, DANCES[choice], speed)
        if result == "BACK_TO_SELECTION":
            continue


def run_dance_together(ble_proc, dance, dance_speed=DEFAULT_DANCE_TOGETHER_SPEED):
    sequence = dance["sequence"]
    repeat = dance["repeat"]
    music_file = dance.get("music")

    cap = cv2.VideoCapture(0)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, FRAME_WIDTH)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, FRAME_HEIGHT)

    if not cap.isOpened():
        raise RuntimeError("Could not open webcam")

    window_name = ensure_app_window()

    stage = "WAIT_START"
    timer_start = None
    paused = False
    pause_start = None

    latest_landmarks = None
    active_targets = []
    preview_targets = []

    step_index = 0
    loop_index = 0
    step_start = None
    sent_steps = set()
    score = 0
    hits = 0
    misses = 0
    speed = dance_speed
    dance_motor_state = {k: 0 for k in ("AL", "AR", "LL", "LR", "W")}
    mirror_hitbox = None

    def on_mirror_mouse(event, x, y, flags, param):
        nonlocal mirror_hitbox
        if event != cv2.EVENT_LBUTTONDOWN or mirror_hitbox is None:
            return
        x0, y0, x1, y1 = mirror_hitbox
        if x0 <= x <= x1 and y0 <= y <= y1:
            toggle_robot_mirror(ble_proc)

    cv2.setMouseCallback(window_name, on_mirror_mouse)

    with PoseLandmarker.create_from_options(options) as landmarker:
        frame_idx = 0

        while True:
            ok, frame = cap.read()
            if not ok:
                break

            frame = fit_camera_frame(frame)
            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)

            timestamp_ms = int(cap.get(cv2.CAP_PROP_POS_MSEC))
            if timestamp_ms <= 0:
                timestamp_ms = frame_idx * 33

            result = landmarker.detect_for_video(mp_image, timestamp_ms)
            display_frame = cv2.flip(frame, 1) if MIRROR_VIEW else frame.copy()
            h, w, _ = display_frame.shape

            if result.pose_landmarks:
                latest_landmarks = result.pose_landmarks[0]
                draw_landmarks(display_frame, latest_landmarks)

            now = time.time()

            if stage == "WAIT_START":
                put_hud_text(display_frame, tr("dance_together_title"), (390, 260), font_scale=1.5, color=(255, 255, 255), thickness=3)
                put_hud_text(display_frame, tr("press_space_calibrate"), (360, 330), font_scale=1.0, color=(0, 255, 255), thickness=2)

            elif stage == "CALIBRATING":
                remaining = max(0, int(np.ceil(CALIBRATION_DELAY - (now - timer_start))))
                put_hud_text(display_frame, tr("calibrating_in", seconds=remaining), (390, 330), font_scale=1.5, color=(0, 255, 255), thickness=3)
                put_hud_text(display_frame, tr("stand_still"), (520, 390), font_scale=1.0, color=(255, 255, 255), thickness=2)

                if now - timer_start >= CALIBRATION_DELAY and latest_landmarks is not None:
                    calibrate_body(latest_landmarks)
                    stage = "READY"
                    timer_start = now

            elif stage == "READY":
                remaining = max(0, int(np.ceil(READY_DELAY - (now - timer_start))))
                put_hud_text(display_frame, tr("ready_in", seconds=remaining), (440, 330), font_scale=1.5, color=(0, 255, 255), thickness=3)

                if now - timer_start >= READY_DELAY:
                    send_to_ble(ble_proc, "RST")
                    stage = "PLAYING"
                    step_start = time.time()
                    step_index = 0
                    loop_index = 0
                    sent_steps = set()
                    active_targets = []
                    preview_targets = []
                    score = 0
                    hits = 0
                    misses = 0
                    if music_file:
                        try:
                            play_music(music_file, loop=True, volume=0.7)
                        except Exception as exc:
                            print(f"[DANCE] Music start failed: {exc}", flush=True)

            elif stage == "PLAYING":
                if latest_landmarks is None:
                    put_hud_text(display_frame, tr("stand_still"), (440, 330), font_scale=1.0, color=(0, 255, 255), thickness=2)

                if paused:
                    put_hud_text(display_frame, tr("paused"), (520, 330), font_scale=1.5, color=(0, 0, 255), thickness=3)
                else:
                    elapsed = (now - step_start) / speed

                    if step_index >= len(sequence):
                        loop_index += 1
                        if loop_index >= repeat:
                            send_to_ble(ble_proc, "RST")
                            stop_music()
                            stage = "DONE"
                        else:
                            step_index = 0
                            step_start = now
                            elapsed = 0
                            sent_steps = set()
                            active_targets = []
                            preview_targets = []

                    if stage == "PLAYING":
                        if latest_landmarks is not None:
                            preview_targets = []
                            for i in range(step_index, len(sequence)):
                                next_step_time, next_commands = sequence[i]
                                time_until = next_step_time - elapsed
                                if 0 <= time_until <= TARGET_PREVIEW_TIME:
                                    preview_targets = parse_targets(next_commands, latest_landmarks, w, h)
                                    break

                        if step_index < len(sequence):
                            step_time, commands = sequence[step_index]

                            if elapsed >= step_time and step_index not in sent_steps:
                                for target in active_targets:
                                    if not target["hit"]:
                                        misses += 1
                                        score = max(0, score - 5)
                                        play_miss()

                                if latest_landmarks is not None:
                                    active_targets = parse_targets(commands, latest_landmarks, w, h)
                                else:
                                    active_targets = []
                                preview_targets = []

                                ble_cmd, dance_motor_state = commands_to_batch(commands, dance_motor_state)
                                send_to_ble(ble_proc, ble_cmd)

                                sent_steps.add(step_index)
                                step_index += 1

                        if latest_landmarks is not None:
                            for target in active_targets:
                                if not target["hit"] and check_target_hit(target, latest_landmarks):
                                    target["hit"] = True
                                    target["color"] = (0, 255, 0)
                                    hits += 1
                                    score += 10
                                    play_hit()

                if stage == "PLAYING" and latest_landmarks is not None:
                    for target in preview_targets:
                        target["color"] = (255, 255, 255)
                        draw_player_progress_guide(display_frame, target, latest_landmarks, w, h, alpha=0.18)
                        draw_target_guide(display_frame, target, alpha=0.22)

                    for target in active_targets:
                        target["color"] = (0, 255, 0) if target["hit"] else (255, 255, 255)
                        draw_player_progress_guide(display_frame, target, latest_landmarks, w, h, alpha=0.35)
                        draw_target_guide(display_frame, target, alpha=0.42)

                if stage == "PLAYING":
                    put_hud_text(display_frame, f"{dance['name']}  Loop {loop_index + 1}/{repeat}", (20, 40), font_scale=0.7, color=(255, 255, 255), thickness=2)
                    put_hud_text(
                        display_frame,
                        tr("score_line", score=score, hits=hits, misses=misses),
                        (20, 72),
                        font_scale=0.62,
                        color=(190, 255, 190),
                        thickness=2,
                    )
                    put_hud_text(
                        display_frame,
                        tr("speed_line", label=dance_speed_label(speed)),
                        (20, 104),
                        font_scale=0.58,
                        color=(255, 230, 170),
                        thickness=2,
                    )

            elif stage == "DONE":
                put_hud_text(display_frame, tr("dance_complete"), (390, 300), font_scale=1.5, color=(0, 255, 255), thickness=3)
                put_hud_text(display_frame, tr("space_restart_esc_back"), (390, 370), font_scale=0.9, color=(255, 255, 255), thickness=2)

            put_hud_text(display_frame, tr("controls_together"), (20, 690), font_scale=0.65, color=(255, 255, 255), thickness=2)
            mirror_hitbox = draw_mirror_toggle(display_frame, ROBOT_MIRROR)

            cv2.imshow(window_name, display_frame)
            key = cv2.waitKey(1) & 0xFF

            if key == 27:
                send_to_ble(ble_proc, "RST")
                stop_music()
                cap.release()
                cv2.setMouseCallback(window_name, lambda *args: None)
                return "BACK_TO_SELECTION"
            elif key in (ord("m"), ord("M")):
                toggle_robot_mirror(ble_proc)

            elif key == ord(" "):
                if stage == "WAIT_START":
                    send_to_ble(ble_proc, "RST")
                    timer_start = time.time()
                    stage = "CALIBRATING"

                elif stage == "PLAYING":
                    paused = not paused
                    if paused:
                        pause_start = time.time()
                        send_to_ble(ble_proc, "RST")
                        pause_music()
                    else:
                        if pause_start and step_start:
                            step_start += (time.time() - pause_start)
                        pause_start = None
                        unpause_music()

                elif stage == "DONE":
                    send_to_ble(ble_proc, "RST")
                    stop_music()
                    stage = "WAIT_START"
                    timer_start = None
                    paused = False
                    active_targets = []
                    preview_targets = []
                    step_index = 0
                    loop_index = 0

            elif key == ord("[") and stage in ("WAIT_START", "PLAYING", "READY", "CALIBRATING"):
                speed = min(3.2, round(speed + 0.2, 1))
            elif key == ord("]") and stage in ("WAIT_START", "PLAYING", "READY", "CALIBRATING"):
                speed = max(1.0, round(speed - 0.2, 1))

            frame_idx += 1

    cap.release()
    stop_music()
    cv2.setMouseCallback(window_name, lambda *args: None)
    send_to_ble(ble_proc, "RST")
    return "BACK_TO_SELECTION"


def main():
    global CURRENT_LANG, DEMO_MODE

    import argparse
    parser = argparse.ArgumentParser(description="Dance Robot")
    parser.add_argument("--demo", action="store_true", help="Run without LEGO hub (demo mode)")
    args = parser.parse_args()
    if args.demo:
        DEMO_MODE = True

    mode_label = "DEMO" if DEMO_MODE else "ROBOT"
    print(f"[APP {VERSION}] Starting ({mode_label})", flush=True)

    ensure_music_assets()

    if READY_FILE.exists():
        READY_FILE.unlink()
    if STATUS_FILE.exists():
        STATUS_FILE.unlink()

    ble_proc = None

    if DEMO_MODE:
        STATUS_FILE.write_text("READY", encoding="utf-8")
        READY_FILE.write_text("ready", encoding="utf-8")
        if not show_startup_screen():
            return
    else:
        ble_script = ROOT / "ble" / "ble_server.py"
        ble_proc = subprocess.Popen(
            [sys.executable, str(ble_script)],
            stdin=subprocess.PIPE,
            text=True,
            cwd=str(ROOT),
            bufsize=1,
        )
        if not show_startup_screen():
            send_to_ble(ble_proc, "BYE")
            return

    while True:
        language_choice = show_menu(
            tr("language_title"),
            [("1", tr("language_lithuanian")), ("2", tr("language_english"))],
            footer=tr("footer_lang"),
        )
        if language_choice == "EXIT":
            if confirm_exit():
                break
            continue

        CURRENT_LANG = "en" if language_choice == "2" else "lt"
        _render_text_rgba.cache_clear()

        while True:
            choice = show_menu(
                tr("main_menu_title"),
                [
                    ("1", tr("menu_track")),
                    ("2", tr("menu_show")),
                    ("3", tr("menu_together")),
                ],
            )

            if choice == "EXIT":
                break
            elif choice == "1":
                track_movement_mode(ble_proc)
            elif choice == "2":
                play_mode_start()
                dance_show_mode(ble_proc)
            elif choice == "3":
                play_mode_start()
                dance_together_mode(ble_proc)

    try:
        send_to_ble(ble_proc, "RST")
        time.sleep(0.2)
        send_to_ble(ble_proc, "BYE")
        time.sleep(0.2)
    except Exception:
        pass

    if ble_proc is not None:
        try:
            ble_proc.terminate()
        except Exception:
            pass

    if READY_FILE.exists():
        READY_FILE.unlink()
    if STATUS_FILE.exists():
        STATUS_FILE.unlink()

    cv2.destroyAllWindows()


if __name__ == "__main__":
    main()