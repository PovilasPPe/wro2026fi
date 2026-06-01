"""Generate original carnival / samba-style tracks for Dance Together mode."""

import wave
from pathlib import Path

import numpy as np

SAMPLE_RATE = 44100
MUSIC_DIR = Path(__file__).parent / "assets" / "music"

# Major carnival palette (Hz)
NOTE = {
    "C3": 130.81, "D3": 146.83, "E3": 164.81, "F3": 174.61, "G3": 196.00,
    "A3": 220.00, "B3": 246.94,
    "C4": 261.63, "D4": 293.66, "E4": 329.63, "F4": 349.23, "G4": 392.00,
    "A4": 440.00, "B4": 493.88, "C5": 523.25, "D5": 587.33, "E5": 659.25,
}


def _t(length):
    return np.linspace(0, length, int(SAMPLE_RATE * length), endpoint=False, dtype=np.float32)


def _env(length, attack=0.005, decay=0.08, sustain=0.4, release=0.06):
    n = max(1, int(SAMPLE_RATE * length))
    a = min(n, max(1, int(SAMPLE_RATE * attack)))
    d = min(max(0, n - a), max(1, int(SAMPLE_RATE * decay)))
    r = min(max(0, n - a - d), max(1, int(SAMPLE_RATE * release)))
    s = max(0, n - a - d - r)
    curve = np.ones(n, dtype=np.float32)
    idx = 0
    if a:
        curve[idx:idx + a] = np.linspace(0, 1, a, dtype=np.float32)
        idx += a
    if d:
        curve[idx:idx + d] = np.linspace(1, sustain, d, dtype=np.float32)
        idx += d
    if s:
        curve[idx:idx + s] = sustain
        idx += s
    if r and idx < n:
        curve[idx:n] = np.linspace(sustain, 0, n - idx, dtype=np.float32)
    return curve


def _sine(freq, length, amp=0.3):
    return amp * np.sin(2 * np.pi * freq * _t(length)).astype(np.float32)


def _noise(length, amp=0.2):
    return (amp * np.random.uniform(-1, 1, int(SAMPLE_RATE * length))).astype(np.float32)


def kick(length=0.18, amp=0.85):
    n = int(SAMPLE_RATE * length)
    t = _t(length)
    freq = np.linspace(120, 42, n, dtype=np.float32)
    phase = 2 * np.pi * np.cumsum(freq) / SAMPLE_RATE
    body = np.sin(phase) * _env(length, 0.001, 0.12, 0.0, 0.05)
    click = _noise(0.012, 0.35) * _env(0.012, 0.001, 0.01)
    out = np.zeros(n, dtype=np.float32)
    out[: len(body)] += body * amp
    out[: len(click)] += click * 0.5
    return out


def snare(length=0.14, amp=0.55):
    tone = _sine(180, length, 0.25) * _env(length, 0.001, 0.05, 0.0, 0.08)
    noise = _noise(length, 0.55) * _env(length, 0.001, 0.07, 0.0, 0.06)
    return (tone + noise) * amp


def hihat(length=0.05, amp=0.22, open_hat=False):
    n = int(SAMPLE_RATE * length)
    raw = _noise(length, 1.0)
    # Simple high-pass via differentiation
    bright = np.diff(raw, prepend=0.0)
    decay = 0.12 if open_hat else 0.04
    env = _env(length, 0.001, decay, 0.0, 0.02)
    return bright[:n] * env * amp


def agogo(freq, length=0.08, amp=0.18):
    tone = _sine(freq, length, 0.7) + _sine(freq * 2.1, length, 0.25)
    return tone * _env(length, 0.001, 0.03, 0.2, 0.04) * amp


def bass_note(freq, length, amp=0.35):
    wave_a = _sine(freq, length, 0.8) + _sine(freq * 0.5, length, 0.35)
    return wave_a * _env(length, 0.01, 0.08, 0.7, 0.12) * amp


def brass_stab(freqs, length=0.22, amp=0.28):
    mix = np.zeros(int(SAMPLE_RATE * length), dtype=np.float32)
    for f in freqs:
        mix += _sine(f, length, 0.35)
        mix += _sine(f * 1.002, length, 0.15)
    return mix * _env(length, 0.004, 0.08, 0.55, 0.1) * amp


def melody_note(freq, length, amp=0.16):
    mix = _sine(freq, length, 0.65) + _sine(freq * 2, length, 0.12)
    return mix * _env(length, 0.01, 0.06, 0.55, 0.15) * amp


def place(buffer, offset_samples, clip):
    end = offset_samples + len(clip)
    if offset_samples >= len(buffer):
        return
    end = min(end, len(buffer))
    clip_len = end - offset_samples
    buffer[offset_samples:end] += clip[:clip_len]


def beat_samples(bpm):
    return int(round(SAMPLE_RATE * 60.0 / bpm))


def bar_samples(bpm, beats=4):
    return beat_samples(bpm) * beats


def render_track(bpm, bars, profile):
    total = bar_samples(bpm) * bars
    mix = np.zeros(total, dtype=np.float32)
    beat = beat_samples(bpm)
    step = beat // 4  # 16th notes

    # Drum patterns (16 steps per bar)
    surdo_pat = profile.get("surdo", [1, 0, 0, 0, 1, 0, 0, 0, 1, 0, 0, 0, 1, 0, 0, 0])
    snare_pat = profile.get("snare", [0, 0, 1, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 1, 0, 0])
    hat_pat = profile.get("hat", [1, 0, 1, 0, 1, 0, 1, 0, 1, 0, 1, 0, 1, 0, 1, 0])
    agogo_pat = profile.get("agogo", [0, 0, 0, 1, 0, 0, 0, 1, 0, 0, 0, 1, 0, 0, 0, 1])
    open_hat_steps = set(profile.get("open_hat", [7, 15]))

    bass_line = profile["bass"]
    melody = profile.get("melody", [])
    brass = profile.get("brass", [])

    for bar in range(bars):
        bar_start = bar * bar_samples(bpm)
        for step_idx in range(16):
            pos = bar_start + step_idx * step
            if surdo_pat[step_idx % len(surdo_pat)]:
                place(mix, pos, kick(amp=profile.get("kick_amp", 0.85)))
            if snare_pat[step_idx % len(snare_pat)]:
                place(mix, pos, snare(amp=profile.get("snare_amp", 0.55)))
            if hat_pat[step_idx % len(hat_pat)]:
                open_it = (step_idx % 16) in open_hat_steps
                place(mix, pos, hihat(open_hat=open_it, amp=profile.get("hat_amp", 0.22)))
            if agogo_pat[step_idx % len(agogo_pat)]:
                freq = NOTE["A4"] if step_idx % 2 == 0 else NOTE["E5"]
                place(mix, pos, agogo(freq, amp=profile.get("agogo_amp", 0.16)))

        # Bass: one note per beat
        for beat_idx in range(4):
            pos = bar_start + beat_idx * beat
            note_name = bass_line[bar % len(bass_line)][beat_idx % 4]
            if note_name:
                note_len = beat * 0.92 / SAMPLE_RATE
                place(mix, pos, bass_note(NOTE[note_name], note_len, amp=profile.get("bass_amp", 0.32)))

        # Melody: 8th notes
        if melody:
            mel_row = melody[bar % len(melody)]
            for i, note_name in enumerate(mel_row):
                if not note_name:
                    continue
                pos = bar_start + i * (step * 2)
                note_len = (step * 2 * 0.85) / SAMPLE_RATE
                place(mix, pos, melody_note(NOTE[note_name], note_len, amp=profile.get("melody_amp", 0.14)))

        # Brass stabs on bar starts (every 2 bars for medium, every bar for high energy)
        brass_every = profile.get("brass_every", 2)
        if brass and bar % brass_every == 0:
            chord = brass[bar % len(brass)]
            freqs = [NOTE[n] for n in chord]
            place(mix, bar_start, brass_stab(freqs, amp=profile.get("brass_amp", 0.24)))

    # Normalize
    peak = np.max(np.abs(mix)) or 1.0
    mix = mix / peak * 0.92
    return mix.astype(np.float32)


def save_wav(path, samples):
    path.parent.mkdir(parents=True, exist_ok=True)
    pcm = np.int16(np.clip(samples, -1, 1) * 32767)
    with wave.open(str(path), "w") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SAMPLE_RATE)
        wf.writeframes(pcm.tobytes())


TRACKS = {
    "carnival_warmup.wav": {
        "bpm": 96,
        "bars": 32,
        "profile": {
            "kick_amp": 0.72,
            "snare_amp": 0.42,
            "hat_amp": 0.16,
            "bass_amp": 0.28,
            "melody_amp": 0.12,
            "brass_amp": 0.18,
            "brass_every": 4,
            "bass": [
                ["C3", "C3", "G3", "G3"],
                ["F3", "F3", "C3", "C3"],
                ["G3", "G3", "F3", "F3"],
                ["C3", "C3", "G3", "C3"],
            ],
            "melody": [
                ["E4", "G4", None, "G4", "A4", "G4", None, "E4"],
                ["F4", "A4", None, "A4", "G4", "F4", None, "E4"],
            ],
            "brass": [["C4", "E4", "G4"], ["F4", "A4", "C5"]],
            "snare": [0, 0, 1, 0, 0, 0, 1, 0, 0, 0, 1, 0, 0, 0, 1, 0],
        },
    },
    "samba_arms.wav": {
        "bpm": 112,
        "bars": 32,
        "profile": {
            "kick_amp": 0.82,
            "snare_amp": 0.52,
            "hat_amp": 0.2,
            "bass_amp": 0.34,
            "melody_amp": 0.15,
            "brass_amp": 0.26,
            "brass_every": 2,
            "bass": [
                ["C3", "E3", "G3", "E3"],
                ["F3", "A3", "C4", "A3"],
                ["G3", "B3", "D4", "B3"],
                ["C3", "G3", "E3", "C3"],
            ],
            "melody": [
                ["G4", "A4", "B4", "A4", "G4", "E4", None, "D4"],
                ["E4", "G4", "A4", "G4", "F4", "E4", "D4", "C4"],
                ["C5", "B4", "A4", "G4", "F4", "E4", "D4", "C4"],
            ],
            "brass": [["C4", "E4", "G4"], ["F4", "A4", "C5"], ["G4", "B4", "D5"]],
            "agogo": [0, 0, 1, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 1, 0, 0],
        },
    },
    "robot_carnival.wav": {
        "bpm": 128,
        "bars": 32,
        "profile": {
            "kick_amp": 0.9,
            "snare_amp": 0.58,
            "hat_amp": 0.24,
            "bass_amp": 0.38,
            "melody_amp": 0.17,
            "brass_amp": 0.32,
            "brass_every": 1,
            "open_hat": [3, 7, 11, 15],
            "bass": [
                ["C3", "C3", "D3", "E3"],
                ["F3", "F3", "G3", "A3"],
                ["G3", "G3", "A3", "B3"],
                ["C3", "B3", "A3", "G3"],
            ],
            "melody": [
                ["E5", "D5", "C5", "B4", "A4", "G4", "A4", "B4"],
                ["C5", "E5", "D5", "C5", "B4", "A4", "G4", "E4"],
            ],
            "brass": [
                ["C4", "E4", "G4", "C5"],
                ["F4", "A4", "C5", "F4"],
                ["G4", "B4", "D5", "G4"],
                ["C4", "E4", "G4", "B4"],
            ],
            "snare": [0, 0, 1, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 1, 0, 0],
        },
    },
    "final_show.wav": {
        "bpm": 120,
        "bars": 40,
        "profile": {
            "kick_amp": 0.88,
            "snare_amp": 0.56,
            "hat_amp": 0.22,
            "bass_amp": 0.36,
            "melody_amp": 0.16,
            "brass_amp": 0.3,
            "brass_every": 1,
            "bass": [
                ["C3", "G3", "C3", "G3"],
                ["F3", "C4", "F3", "C4"],
                ["G3", "D4", "G3", "D4"],
                ["C3", "E3", "G3", "C4"],
            ],
            "melody": [
                ["C5", "C5", "B4", "A4", "G4", "F4", "E4", "D4"],
                ["E4", "G4", "C5", "B4", "A4", "G4", "F4", "E4"],
                ["G4", "A4", "B4", "C5", "D5", "C5", "B4", "A4"],
            ],
            "brass": [["C4", "E4", "G4"], ["F4", "A4", "C5"], ["G4", "B4", "D5"], ["C4", "G4", "C5"]],
        },
    },
}


def generate_all(force=False):
    results = {}
    for filename, spec in TRACKS.items():
        path = MUSIC_DIR / filename
        if path.exists() and not force:
            results[filename] = path
            continue
        print(f"[MUSIC] Generating {filename} ({spec['bpm']} BPM, {spec['bars']} bars)...", flush=True)
        samples = render_track(spec["bpm"], spec["bars"], spec["profile"])
        save_wav(path, samples)
        duration = len(samples) / SAMPLE_RATE
        results[filename] = path
        print(f"[MUSIC] Saved {path.name} ({duration:.1f}s)", flush=True)
    return results


if __name__ == "__main__":
    generate_all(force=True)
