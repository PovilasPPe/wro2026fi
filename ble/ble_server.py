import asyncio
import queue
import sys
import threading
import time
from pathlib import Path

from bleak import BleakClient, BleakScanner

PYBRICKS_COMMAND_EVENT_CHAR_UUID = "c5f50002-8280-46da-89f4-6d8051e4aeef"

HUB_NAME = "MTKC Burys"
VERSION = "0.4.121"

ROOT = Path(__file__).resolve().parents[1]
READY_FILE = ROOT / "hub_ready.flag"
STATUS_FILE = ROOT / "hub_status.txt"

FIRE_AND_FORGET_PREFIXES = ("M,", "AL,", "AR,", "LL,", "LR,", "W,")
LOG_SUMMARY_INTERVAL = 5.0

_cmd_queue = queue.Queue(maxsize=1)
_log_lock = threading.Lock()
_motor_send_count = 0
_last_summary = time.time()
_dropped_cmds = 0


def is_fire_and_forget(cmd):
    return cmd.upper().startswith(FIRE_AND_FORGET_PREFIXES)


def set_status(text):
    STATUS_FILE.write_text(text, encoding="utf-8")


def _stdin_worker():
    while True:
        line = sys.stdin.readline()
        if not line:
            break
        cmd = line.strip().upper()
        if not cmd:
            continue
        try:
            _cmd_queue.put_nowait(cmd)
        except queue.Full:
            global _dropped_cmds
            _dropped_cmds += 1
            try:
                _cmd_queue.get_nowait()
            except queue.Empty:
                pass
            _cmd_queue.put_nowait(cmd)


def _take_latest_command():
    try:
        cmd = _cmd_queue.get_nowait()
    except queue.Empty:
        return None
    while True:
        try:
            cmd = _cmd_queue.get_nowait()
        except queue.Empty:
            break
    return cmd


def _note_motor_send(cmd):
    global _motor_send_count, _last_summary, _dropped_cmds
    if not is_fire_and_forget(cmd):
        return
    with _log_lock:
        _motor_send_count += 1
        now = time.time()
        if now - _last_summary >= LOG_SUMMARY_INTERVAL:
            dropped = _dropped_cmds
            _dropped_cmds = 0
            _motor_send_count = 0
            _last_summary = now
            if dropped:
                print(
                    f"[BLE {VERSION}] {dropped} stale cmds dropped (last {LOG_SUMMARY_INTERVAL:.0f}s)",
                    flush=True,
                )


async def main():
    if READY_FILE.exists():
        READY_FILE.unlink()

    threading.Thread(target=_stdin_worker, daemon=True).start()

    set_status("STARTING")
    await asyncio.sleep(1.0)

    set_status("LOOKING_FOR_HUB")
    print(f"[BLE {VERSION}] Looking for hub named: {HUB_NAME}", flush=True)

    device = await BleakScanner.find_device_by_name(HUB_NAME, timeout=10.0)

    if device is None:
        set_status("HUB_NOT_FOUND")
        print(f"[BLE {VERSION}] Hub not found", flush=True)
        return

    set_status("HUB_CONNECTED")
    print(f"[BLE {VERSION}] Hub connected", flush=True)
    await asyncio.sleep(1.0)

    ready_event = asyncio.Event()

    def handle_rx(_, data: bytearray):
        if not data:
            return
        if data[0] != 0x01:
            return
        payload = data[1:].strip()
        if payload.startswith(b"READY") or payload == b"OK":
            ready_event.set()
            return
        text = payload.decode("utf-8", errors="replace")
        if text and not text.startswith("READY"):
            print(f"[HUB] {text}", flush=True)

    async with BleakClient(device) as client:
        await client.start_notify(PYBRICKS_COMMAND_EVENT_CHAR_UUID, handle_rx)

        set_status("PRESS_BUTTON")
        print(f"[BLE {VERSION}] Press hub main button", flush=True)

        await ready_event.wait()
        ready_event.clear()

        set_status("READY")
        READY_FILE.write_text("ready", encoding="utf-8")
        print(f"[BLE {VERSION}] Hub ready", flush=True)

        while True:
            cmd = _take_latest_command()
            if cmd is None:
                await asyncio.sleep(0.015)
                continue

            await client.write_gatt_char(
                PYBRICKS_COMMAND_EVENT_CHAR_UUID,
                b"\x06" + cmd.encode() + b"\n",
                response=True,
            )

            _note_motor_send(cmd)

            if cmd == "BYE":
                break

            if not is_fire_and_forget(cmd):
                print(f"[BLE {VERSION}] Sent: {cmd}", flush=True)
                await ready_event.wait()
                ready_event.clear()

    set_status("CLOSED")

    if READY_FILE.exists():
        READY_FILE.unlink()


if __name__ == "__main__":
    asyncio.run(main())
