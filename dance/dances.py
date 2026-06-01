def beat(bpm, beats):
    """Seconds from song start for a beat position."""
    return round((60.0 / bpm) * beats, 4)


def loop_beats(bpm, step_defs):
    """Build sequence from (beat_offset, commands) pairs."""
    return [(beat(bpm, b), cmds) for b, cmds in step_defs]


DANCES = {
    "1": {
        "name": "Carnival Warmup",
        "repeat": 4,
        "bpm": 96,
        "music": "carnival_warmup.wav",
        "sequence": loop_beats(96, [
            (0, ["AL,100", "AR,100", "W,15"]),
            (2, ["LL,40", "W,-15"]),
            (4, ["LL,0", "AL,40", "AR,130"]),
            (6, ["LR,40", "W,15"]),
            (8, ["LR,0", "AL,130", "AR,40"]),
            (10, ["AL,150", "AR,150", "W,0"]),
            (12, ["RST"]),
        ]),
    },
    "2": {
        "name": "Samba Arms",
        "repeat": 5,
        "bpm": 112,
        "music": "samba_arms.wav",
        "sequence": loop_beats(112, [
            (0, ["AL,150", "AR,20", "W,22"]),
            (2, ["LL,35"]),
            (4, ["LL,0", "AL,25", "AR,150", "W,-22"]),
            (6, ["LR,35"]),
            (8, ["LR,0", "AL,130", "AR,130", "W,12"]),
            (10, ["AL,90", "AR,90", "W,-12"]),
            (12, ["RST"]),
        ]),
    },
    "3": {
        "name": "Side Carnival",
        "repeat": 4,
        "bpm": 112,
        "music": "samba_arms.wav",
        "sequence": loop_beats(112, [
            (0, ["AL,160", "AR,70", "W,25"]),
            (2, ["LL,45", "W,-10"]),
            (4, ["LL,0", "AR,160", "AL,70", "W,25"]),
            (6, ["LR,45", "W,-10"]),
            (8, ["LR,0", "AL,150", "AR,150", "W,0"]),
            (10, ["AL,120", "AR,120"]),
            (12, ["RST"]),
        ]),
    },
    "4": {
        "name": "Robot Carnival",
        "repeat": 4,
        "bpm": 128,
        "music": "robot_carnival.wav",
        "sequence": loop_beats(128, [
            (0, ["AL,90", "AR,10", "W,22"]),
            (2, ["AL,10", "AR,90", "W,-22"]),
            (4, ["LL,55", "AL,140", "W,18"]),
            (6, ["LL,0", "AR,140", "W,-18"]),
            (8, ["LR,55", "AL,20", "AR,160"]),
            (10, ["LR,0", "AL,170", "AR,170", "W,0"]),
            (12, ["RST"]),
        ]),
    },
    "5": {
        "name": "Final Show",
        "repeat": 5,
        "bpm": 120,
        "music": "final_show.wav",
        "sequence": loop_beats(120, [
            (0, ["AL,150", "AR,150", "W,25"]),
            (2, ["LL,50", "AL,80", "W,-15"]),
            (4, ["LL,0", "LR,50", "AR,80", "W,15"]),
            (6, ["LR,0", "AL,165", "AR,165", "W,22"]),
            (8, ["AL,60", "AR,155", "W,-22"]),
            (10, ["AL,155", "AR,60", "W,22"]),
            (12, ["AL,180", "AR,180", "W,0"]),
            (14, ["RST"]),
        ]),
    },
}
