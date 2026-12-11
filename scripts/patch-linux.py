#!/usr/bin/env python3
"""Mirror WhaleBridge's loader-slot injection for LinuxQQ.

WhaleBridge patches a 129-byte dead comment in QQ's embedded Node source so
that the real QQ process loads a small JS bootstrap. LinuxQQ keeps the same
loader text inside the `qq` ELF. This script creates a patched copy and never
modifies the signed app resources or the original executable.
"""
from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path

MARKER = b"function wrapModuleLoad(request, parent, isMain)"
COMMENT_END = b"*/"
MAX_SLOT = 4096


def locate_slot(data: bytes) -> tuple[int, int]:
    marker = data.find(MARKER)
    if marker < 0:
        raise RuntimeError("loader marker not found; LinuxQQ version is not compatible")
    end = marker
    while end > 0 and data[end - 1] in b" \t\r\n":
        end -= 1
    if data[end - 2:end] != COMMENT_END:
        raise RuntimeError("loader marker is not immediately preceded by a comment")
    start = data.rfind(b"/*", max(0, end - MAX_SLOT), end)
    if start < 0:
        raise RuntimeError("injectable loader comment not found")
    return start, end


def build_payload(boot: Path) -> bytes:
    boot_js = json.dumps(str(boot.resolve()), ensure_ascii=False)
    return (
        ";process.nextTick(function(){try{Module._load(" + boot_js
        + ")}catch(e){}})"
    ).encode("utf-8")


def patch_copy(source: Path, dest: Path, boot: Path) -> tuple[int, int]:
    tmp = dest.with_name(dest.name + ".tmp")
    shutil.copy2(source, tmp)
    try:
        data = bytearray(tmp.read_bytes())
        start, end = locate_slot(data)
        payload = build_payload(boot)
        slot_len = end - start
        if len(payload) > slot_len:
            raise RuntimeError(f"payload is {len(payload)} bytes, slot is only {slot_len}")
        data[start:end] = payload + b" " * (slot_len - len(payload))
        tmp.write_bytes(data)
        tmp.chmod(source.stat().st_mode | 0o111)
        tmp.replace(dest)
        return start, slot_len
    except Exception:
        tmp.unlink(missing_ok=True)
        raise


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=Path, required=True,
                        help="original LinuxQQ executable")
    parser.add_argument("--dest", type=Path, required=True,
                        help="patched executable to create")
    parser.add_argument("--boot", type=Path,
                        default=Path(__file__).resolve().parents[1] / "src/linux/boot.js")
    args = parser.parse_args()
    try:
        offset, slot_len = patch_copy(args.source, args.dest, args.boot)
    except Exception as exc:  # noqa: BLE001
        print(f"patch failed: {exc}", file=sys.stderr)
        return 1
    print(f"patched {args.dest}: comment offset=0x{offset:x}, slot={slot_len}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
