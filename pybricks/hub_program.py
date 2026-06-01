from pybricks.hubs import PrimeHub
from pybricks.pupdevices import Motor
from pybricks.parameters import Port
from pybricks.tools import wait
from usys import stdin
from uselect import poll

hub = PrimeHub()

VERSION = "1.1.1"

waist = Motor(Port.A)
right_arm = Motor(Port.C)
left_arm = Motor(Port.D)
right_leg = Motor(Port.E)
left_leg = Motor(Port.F)

for m in [waist, left_arm, right_arm, left_leg, right_leg]:
    m.reset_angle(0)

keyboard = poll()
keyboard.register(stdin)

ARM_SPEED = 900
LEG_SPEED = 720
WAIST_SPEED = 240

LAST_BATCH = None


def write_line(text):
    print(text)


def clamp(v, lo, hi):
    return max(lo, min(hi, v))


def move(part, value):
    if part == b"AL":
        left_arm.run_target(ARM_SPEED, clamp(value, 0, 180), wait=False)

    elif part == b"AR":
        right_arm.run_target(ARM_SPEED, -clamp(value, 0, 180), wait=False)

    elif part == b"LL":
        left_leg.run_target(LEG_SPEED, clamp(value, -20, 90), wait=False)

    elif part == b"LR":
        right_leg.run_target(LEG_SPEED, -clamp(value, -20, 90), wait=False)

    elif part == b"W":
        waist.run_target(WAIST_SPEED, clamp(value, -30, 30), wait=False)

    else:
        write_line("BAD_PART")
        return False

    return True


def move_batch(al, ar, ll, lr, w):
    move(b"AL", al)
    move(b"AR", ar)
    move(b"LL", ll)
    move(b"LR", lr)
    move(b"W", w)
    return True


def reset_all():
    global LAST_BATCH
    left_arm.run_target(ARM_SPEED, 0, wait=False)
    right_arm.run_target(ARM_SPEED, 0, wait=False)
    left_leg.run_target(LEG_SPEED, 0, wait=False)
    right_leg.run_target(LEG_SPEED, 0, wait=False)
    waist.run_target(WAIST_SPEED, 0, wait=False)
    LAST_BATCH = None


def read_latest_line():
    raw = stdin.buffer.readline()
    if not raw:
        return None
    while keyboard.poll(0):
        nxt = stdin.buffer.readline()
        if nxt:
            raw = nxt
        else:
            break
    return raw


write_line("READY " + VERSION)

while True:
    while not keyboard.poll(0):
        wait(5)

    raw = read_latest_line()
    if not raw:
        continue

    cmd = raw.strip().upper()

    if cmd == b"BYE":
        write_line("BYE")
        break

    if cmd == b"RST":
        reset_all()
        write_line("OK")
        write_line("READY " + VERSION)
        continue

    if cmd.startswith(b"M,"):
        if cmd == LAST_BATCH:
            continue
        try:
            _, al, ar, ll, lr, w = cmd.split(b",")
            move_batch(int(al), int(ar), int(ll), int(lr), int(w))
            LAST_BATCH = cmd
        except Exception:
            write_line("BAD_FORMAT")
        continue

    try:
        part, value_text = cmd.split(b",", 1)
    except Exception:
        write_line("BAD_FORMAT")
        write_line("READY " + VERSION)
        continue

    try:
        value = int(value_text)
    except Exception:
        write_line("BAD_VALUE")
        write_line("READY " + VERSION)
        continue

    ok = move(part, value)
    LAST_BATCH = None

    if ok:
        write_line("OK")

    write_line("READY " + VERSION)
