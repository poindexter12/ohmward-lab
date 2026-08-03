#!/usr/bin/env python3
"""PowerPack (PES) BLE control probe.

Reverse-engineered from the Enphase app (com.enphaseenergy.myenlighten v4.6.2,
class PesBleDevice). Device control is PLAINTEXT JSON — no protocomm/Security1,
no nonce. You just connect and write a UTF-8 JSON string, write-with-response, to
the control characteristic (a sibling of the telemetry notify char on the same
custom service).

  Service (both chars):  6d1b33f8-0000-11eb-a8b3-0242ac130003
  Telemetry notify:      6d1b33f8-0010-11eb-a8b3-0242ac130003   (JSON stream)
  Control write:         6d1b33f8-0014-11eb-a8b3-0242ac130003   (write-with-response)

Command payload shapes:
  setting: {"i": 1, "v": 1, "t": 8, "s": "<key>", "n": <int>}
  poweroff:{"i": 1, "v": 1, "t": 5, "ts": 1, "m": <int>}        (status=powerOff)

Known setting keys: gicl (AC/grid input current limit), aicl (aux/DC input limit),
fchg (fast charge 0/1), usoe (USB out 0/1), axoe (aux out 0/1), slse (surround
light 0/1/2), dbri (brightness), dabr (auto-brightness), ttdd (dim timeout),
ttps (power-save-after), ttpo (power-off-after).

VALUE SEMANTICS ARE UNCONFIRMED. The app source maps gicl both as amps and as an
SOC-derived value in different paths — this probe exists to resolve that against
the real unit. Default action is read-only monitor; writes require an explicit
subcommand and --yes.

  pip install bleak
  ./pes_control.py monitor
  ./pes_control.py battery --yes        # gicl -> 0 (run on battery)
  ./pes_control.py grid 15 --yes        # gicl -> 15 (restore grid input)
  ./pes_control.py set gicl 0 --yes     # raw single setting
  ./pes_control.py raw '{"i":1,"v":1,"t":8,"s":"fchg","n":1}' --yes
"""
import argparse
import asyncio
import json
import sys

from bleak import BleakClient, BleakScanner

DEFAULT_MAC = "EC:C9:FF:95:76:52"
NOTIFY_UUID = "6d1b33f8-0010-11eb-a8b3-0242ac130003"
CONTROL_UUID = "6d1b33f8-0014-11eb-a8b3-0242ac130003"

# Telemetry fields worth watching while probing: does the write actually change
# grid draw / battery flow, and which settings echo back?
WATCH = ["soc", "grid_import_W", "storage_W", "uiP", "load_ac_W", "pv_dc_produce_W"]
WATCH_SETTINGS = ["gicl", "aicl", "fchg", "dmse", "slse", "usoe", "axoe"]


def _setting_cmd(key: str, value: int) -> str:
    return json.dumps({"i": 1, "v": 1, "t": 8, "s": key, "n": int(value)})


class Reassembler:
    """The unit streams one JSON object fragmented across ~180-byte notifies.
    Concatenate and emit each complete top-level {...}."""

    def __init__(self):
        self.buf = ""

    def feed(self, chunk: bytes):
        self.buf += chunk.decode("utf-8", "ignore")
        while True:
            start = self.buf.find("{")
            if start < 0:
                self.buf = ""
                return
            depth = 0
            for i in range(start, len(self.buf)):
                c = self.buf[i]
                if c == "{":
                    depth += 1
                elif c == "}":
                    depth -= 1
                    if depth == 0:
                        obj = self.buf[start : i + 1]
                        self.buf = self.buf[i + 1 :]
                        try:
                            yield json.loads(obj)
                        except json.JSONDecodeError:
                            pass
                        break
            else:
                if len(self.buf) > 65536:
                    self.buf = ""
                return


def _summarize(obj: dict) -> str:
    top = {k: obj.get(k) for k in WATCH if k in obj}
    st = obj.get("settings", {}) or {}
    sett = {k: st.get(k) for k in WATCH_SETTINGS if k in st}
    return f"vitals={top}  settings={sett}"


CONNECT_TIMEOUT = 20.0


async def _connect(addr: str, attempts: int = 4):
    """CoreBluetooth is flaky right after a bond is forgotten — the first connect
    often times out. Retry with a generous window before giving up."""
    last = None
    for n in range(1, attempts + 1):
        client = BleakClient(addr, timeout=CONNECT_TIMEOUT)
        try:
            await client.connect()
            return client
        except Exception as e:  # BleakError / TimeoutError
            last = e
            print(f"connect attempt {n}/{attempts} failed: {type(e).__name__}: {e}")
            await asyncio.sleep(2)
    raise last or RuntimeError("connect failed")


async def _resolve(mac: str) -> str:
    """bleak on macOS wants a device UUID, not a MAC — scan and match either."""
    dev = await BleakScanner.find_device_by_address(mac, timeout=10.0)
    if dev:
        return dev.address
    for d in await BleakScanner.discover(timeout=8.0):
        if (d.name or "").startswith("PES_"):
            print(f"note: matched by name {d.name} ({d.address}); pass --mac to pin it")
            return d.address
    print(f"error: PowerPack not found (looked for {mac} and PES_* advert)", file=sys.stderr)
    sys.exit(2)


async def monitor(mac: str, seconds: int):
    addr = await _resolve(mac)
    asm = Reassembler()
    client = await _connect(addr)
    try:
        print(f"connected {addr}; watching {seconds}s (Ctrl-C to stop)")

        def on_notify(_h, data: bytearray):
            for obj in asm.feed(bytes(data)):
                print(_summarize(obj))

        await client.start_notify(NOTIFY_UUID, on_notify)
        try:
            await asyncio.sleep(seconds)
        except asyncio.CancelledError:
            pass
        await client.stop_notify(NOTIFY_UUID)
    finally:
        await client.disconnect()


async def _read_current(client, asm, timeout=8.0) -> dict:
    """Grab one settings snapshot so 'grid' can restore what 'battery' overwrote."""
    fut = asyncio.get_event_loop().create_future()

    def on_notify(_h, data: bytearray):
        for obj in asm.feed(bytes(data)):
            if "settings" in obj and not fut.done():
                fut.set_result(obj["settings"])

    await client.start_notify(NOTIFY_UUID, on_notify)
    try:
        return await asyncio.wait_for(fut, timeout)
    except asyncio.TimeoutError:
        return {}
    finally:
        await client.stop_notify(NOTIFY_UUID)


async def write_cmd(mac: str, payload: str, watch_after: int):
    addr = await _resolve(mac)
    asm = Reassembler()
    client = await _connect(addr)
    try:
        before = await _read_current(client, asm)
        snapshot = {k: before.get(k) for k in WATCH_SETTINGS if k in before}
        print(f"connected {addr}")
        print(f"settings before: {snapshot}")
        print(f"writing -> {payload}")
        await client.write_gatt_char(CONTROL_UUID, payload.encode("utf-8"), response=True)
        print("write acked")
        if watch_after:
            print(f"watching {watch_after}s for effect...")

            def on_notify(_h, data: bytearray):
                for obj in asm.feed(bytes(data)):
                    print(_summarize(obj))

            await client.start_notify(NOTIFY_UUID, on_notify)
            await asyncio.sleep(watch_after)
            await client.stop_notify(NOTIFY_UUID)
    finally:
        await client.disconnect()


def main():
    # Common flags live on a parent so they're accepted BOTH before and after the
    # subcommand (argparse otherwise rejects `battery --yes`).
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--mac", default=DEFAULT_MAC, help=f"device address (default {DEFAULT_MAC})")
    common.add_argument("--watch", type=int, default=20, help="seconds of telemetry to print after a write")
    common.add_argument("--yes", action="store_true", help="required to actually write to the unit")

    p = argparse.ArgumentParser(description=__doc__, parents=[common],
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)

    sub.add_parser("monitor", parents=[common], help="read-only: print live vitals + settings")
    sub.add_parser("battery", parents=[common], help="gicl -> 0 (stop drawing from grid)")
    g = sub.add_parser("grid", parents=[common], help="gicl -> <amps> (restore grid input)")
    g.add_argument("amps", type=int)
    s = sub.add_parser("set", parents=[common], help="write one setting key")
    s.add_argument("key")
    s.add_argument("value", type=int)
    r = sub.add_parser("raw", parents=[common], help="write a raw JSON command string")
    r.add_argument("json")

    a = p.parse_args()

    if a.cmd == "monitor":
        asyncio.run(monitor(a.mac, a.watch if a.watch else 30))
        return

    if not a.yes:
        print("refusing to write without --yes (this changes the real unit)", file=sys.stderr)
        sys.exit(1)

    if a.cmd == "battery":
        payload = _setting_cmd("gicl", 0)
    elif a.cmd == "grid":
        payload = _setting_cmd("gicl", a.amps)
    elif a.cmd == "set":
        payload = _setting_cmd(a.key, a.value)
    else:  # raw
        payload = a.json
    asyncio.run(write_cmd(a.mac, payload, a.watch))


if __name__ == "__main__":
    main()
