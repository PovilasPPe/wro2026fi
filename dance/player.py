import time

import cv2
import numpy as np

from webcam.window_util import create_frame, ensure_app_window, sf, sx, sy

try:
    from .audio import play_music, stop_music
except ImportError:
    from webcam.audio import play_music, stop_music


MOTOR_KEYS = ("AL", "AR", "LL", "LR", "W")


def commands_to_batch(commands, motor_state=None):
    if motor_state is None:
        motor_state = {k: 0 for k in MOTOR_KEYS}

    for cmd in commands:
        if cmd == "RST":
            return "RST", {k: 0 for k in MOTOR_KEYS}
        if "," not in cmd:
            continue
        part, value_text = cmd.split(",", 1)
        part = part.strip().upper()
        if part in motor_state:
            motor_state[part] = int(value_text)

    batch = (
        f"M,{motor_state['AL']},{motor_state['AR']},"
        f"{motor_state['LL']},{motor_state['LR']},{motor_state['W']}"
    )
    return batch, motor_state


def play_dance(send_func, dance):
    name = dance["name"]
    repeat = dance["repeat"]
    sequence = dance["sequence"]
    music_file = dance.get("music")
    bpm = dance.get("bpm", 120)

    window_name = ensure_app_window()

    print(f"[DANCE] Starting: {name} ({bpm} BPM)", flush=True)

    motor_state = {k: 0 for k in MOTOR_KEYS}
    last_commands = []
    music_started = False

    try:
        if music_file:
            music_started = play_music(music_file, loop=True, volume=0.75)

        dance_start = time.time()

        for loop_index in range(repeat):
            loop_start = time.time()

            for step_index, (step_time, commands) in enumerate(sequence):
                while time.time() - loop_start < step_time:
                    elapsed = time.time() - dance_start
                    frame = make_dance_frame(
                        name=name,
                        loop_num=loop_index + 1,
                        repeat=repeat,
                        step_num=step_index + 1,
                        total_steps=len(sequence),
                        commands=last_commands,
                        bpm=bpm,
                        elapsed=elapsed,
                    )

                    cv2.imshow(window_name, frame)

                    key = cv2.waitKey(10) & 0xFF
                    if key == 27:
                        send_func("RST")
                        return "BACK"

                ble_cmd, motor_state = commands_to_batch(commands, motor_state)
                send_func(ble_cmd)
                last_commands = commands

        send_func("RST")
        print(f"[DANCE] Finished: {name}", flush=True)

        end_time = time.time()
        while time.time() - end_time < 1.5:
            frame = make_end_frame(name)
            cv2.imshow(window_name, frame)
            key = cv2.waitKey(10) & 0xFF
            if key == 27:
                break

    finally:
        if music_started:
            stop_music()

    return "BACK"


def make_dance_frame(name, loop_num, repeat, step_num, total_steps, commands, bpm=120, elapsed=0.0):
    frame = create_frame()

    cv2.putText(frame, "Robot Dance Show", (sx(80), sy(90)),
                cv2.FONT_HERSHEY_SIMPLEX, sf(1.4), (255, 255, 255), 3, cv2.LINE_AA)

    cv2.putText(frame, name, (sx(80), sy(165)),
                cv2.FONT_HERSHEY_SIMPLEX, sf(1.1), (0, 255, 255), 2, cv2.LINE_AA)

    cv2.putText(frame, f"Loop {loop_num}/{repeat}   {bpm} BPM", (sx(80), sy(240)),
                cv2.FONT_HERSHEY_SIMPLEX, sf(0.9), (255, 255, 255), 2, cv2.LINE_AA)

    cv2.putText(frame, f"Step {step_num}/{total_steps}", (sx(80), sy(295)),
                cv2.FONT_HERSHEY_SIMPLEX, sf(0.9), (255, 255, 255), 2, cv2.LINE_AA)

    beat_len = 60.0 / max(1, bpm)
    beat_num = int(elapsed / beat_len) % 4 + 1
    pulse = 0.5 + 0.5 * np.sin(elapsed * (bpm / 60.0) * 2 * np.pi)
    bar_color = (int(40 + 180 * pulse), int(180 + 75 * pulse), 255)
    cv2.rectangle(frame, (sx(80), sy(318)), (sx(80) + sx(420), sy(328)), (60, 60, 60), -1)
    cv2.rectangle(
        frame,
        (sx(80), sy(318)),
        (sx(80) + int(sx(420) * (beat_num / 4.0)), sy(328)),
        bar_color,
        -1,
    )

    cv2.putText(frame, "Current robot commands:", (sx(80), sy(380)),
                cv2.FONT_HERSHEY_SIMPLEX, sf(0.8), (180, 180, 180), 2, cv2.LINE_AA)

    y = sy(430)
    if commands:
        for cmd in commands:
            cv2.putText(frame, cmd, (sx(120), y),
                        cv2.FONT_HERSHEY_SIMPLEX, sf(0.9), (0, 255, 0), 2, cv2.LINE_AA)
            y += sy(45)
    else:
        cv2.putText(frame, "Preparing...", (sx(120), y),
                    cv2.FONT_HERSHEY_SIMPLEX, sf(0.9), (120, 120, 120), 2, cv2.LINE_AA)

    cv2.putText(frame, "ESC back", (sx(80), sy(650)),
                cv2.FONT_HERSHEY_SIMPLEX, sf(0.8), (200, 200, 200), 2, cv2.LINE_AA)

    return frame


def make_end_frame(name):
    frame = create_frame()

    cv2.putText(frame, "Dance Complete!", (sx(330), sy(280)),
                cv2.FONT_HERSHEY_SIMPLEX, sf(1.6), (0, 255, 255), 3, cv2.LINE_AA)

    cv2.putText(frame, name, (sx(420), sy(360)),
                cv2.FONT_HERSHEY_SIMPLEX, sf(1.0), (255, 255, 255), 2, cv2.LINE_AA)

    cv2.putText(frame, "Returning to menu...", (sx(430), sy(440)),
                cv2.FONT_HERSHEY_SIMPLEX, sf(0.8), (200, 200, 200), 2, cv2.LINE_AA)

    return frame
