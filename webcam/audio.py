import sys
import threading
from pathlib import Path

MUSIC_DIR = Path(__file__).parent / "assets" / "music"
_music_lock = threading.Lock()
_music_loaded = None
_music_paused = False
_music_loop = True


def _play_beep(freq, duration_ms):
    if sys.platform == "win32":
        try:
            import winsound
            winsound.Beep(int(freq), int(duration_ms))
        except Exception:
            pass


def _play_async(freq, duration_ms):
    threading.Thread(target=_play_beep, args=(freq, duration_ms), daemon=True).start()


def play_menu_navigate():
    _play_async(520, 35)


def play_menu_confirm():
    _play_async(740, 55)
    threading.Timer(0.07, lambda: _play_beep(980, 70)).start()


def play_mode_start():
    _play_async(620, 45)
    threading.Timer(0.06, lambda: _play_beep(880, 55)).start()
    threading.Timer(0.13, lambda: _play_beep(1040, 80)).start()


def play_hit():
    _play_async(880, 40)
    threading.Timer(0.05, lambda: _play_beep(1180, 55)).start()


def play_miss():
    _play_async(220, 90)


def play_perfect():
    _play_async(1040, 35)
    threading.Timer(0.05, lambda: _play_beep(1318, 45)).start()
    threading.Timer(0.10, lambda: _play_beep(1568, 60)).start()


def ensure_music_assets():
    try:
        from .music_gen import generate_all
    except ImportError:
        from webcam.music_gen import generate_all
    generate_all(force=False)


def resolve_music_path(filename_or_path):
    if not filename_or_path:
        return None
    path = Path(filename_or_path)
    if path.exists():
        return path
    candidate = MUSIC_DIR / filename_or_path
    if candidate.exists():
        return candidate
    return None


def _winsound_play(path, loop=True):
    import winsound
    flags = winsound.SND_FILENAME | winsound.SND_ASYNC
    if loop:
        flags |= winsound.SND_LOOP
    winsound.PlaySound(str(path), flags)


def _winsound_stop():
    import winsound
    winsound.PlaySound(None, winsound.SND_PURGE)


def play_music(filename_or_path, loop=True, volume=0.72):
    global _music_loaded, _music_paused, _music_loop

    path = resolve_music_path(filename_or_path)
    if path is None:
        print(f"[AUDIO] Music not found: {filename_or_path}", flush=True)
        return False
    if sys.platform != "win32":
        print("[AUDIO] Background music requires Windows", flush=True)
        return False

    with _music_lock:
        _winsound_stop()
        try:
            _winsound_play(path, loop=loop)
            _music_loaded = str(path)
            _music_paused = False
            _music_loop = loop
            return True
        except Exception as exc:
            print(f"[AUDIO] Failed to play {path.name}: {exc}", flush=True)
            _music_loaded = None
            return False


def pause_music():
    global _music_paused
    with _music_lock:
        if _music_loaded and not _music_paused:
            _winsound_stop()
            _music_paused = True


def unpause_music():
    global _music_paused
    with _music_lock:
        if _music_loaded and _music_paused:
            try:
                _winsound_play(_music_loaded, loop=_music_loop)
                _music_paused = False
            except Exception as exc:
                print(f"[AUDIO] Failed to resume music: {exc}", flush=True)


def stop_music():
    global _music_loaded, _music_paused
    with _music_lock:
        _winsound_stop()
        _music_loaded = None
        _music_paused = False


def is_music_playing():
    return _music_loaded is not None and not _music_paused


def set_music_volume(volume):
    # winsound does not support volume control
    pass
