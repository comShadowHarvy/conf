"""Bulletproof non-blocking terminal input & kernel window-size helpers."""

from __future__ import annotations

import os
import select
import shutil
import sys
from typing import Dict, Optional, Tuple

_INPUT_BUF = bytearray()
_KITTY_KEYMAP: Dict[int, str] = {
    27: "ESC", 13: "\r", 10: "\n", 9: "\t", 32: " ",
    57350: "LEFT", 57351: "RIGHT", 57352: "UP", 57353: "DOWN",
}


def get_term_size() -> Tuple[int, int]:
    """Query real kernel TIOCGWINSZ terminal size first (avoids stale env vars on tiling WMs)."""
    for fd in (sys.stdout.fileno(), sys.stdin.fileno(), sys.stderr.fileno()):
        try:
            sz = os.get_terminal_size(fd)
            if sz.columns > 0 and sz.lines > 0:
                return sz.columns, sz.lines
        except OSError:
            pass
    sz = shutil.get_terminal_size((120, 36))
    return sz.columns, sz.lines


def _fill_input_buf(timeout: float = 0.0) -> None:
    if not sys.stdin.isatty():
        return
    fd = sys.stdin.fileno()
    if select.select([fd], [], [], timeout)[0]:
        try:
            chunk = os.read(fd, 128)
            if chunk:
                _INPUT_BUF.extend(chunk)
        except OSError:
            pass


def read_key_nonblocking() -> Optional[str]:
    """Parse ASCII, CSI arrows, SS3 arrows, modified CSI arrows, and Kitty CSI-u keys."""
    _fill_input_buf(0.0)
    while _INPUT_BUF:
        b0 = _INPUT_BUF[0]
        if b0 != 0x1B:
            del _INPUT_BUF[0]
            if b0 < 0x80:
                return chr(b0)
            continue

        if len(_INPUT_BUF) == 1:
            _fill_input_buf(0.016)
        if len(_INPUT_BUF) == 1:
            del _INPUT_BUF[0]
            return "ESC"

        b1 = _INPUT_BUF[1]
        if b1 == ord("O"):
            if len(_INPUT_BUF) < 3:
                _fill_input_buf(0.015)
            if len(_INPUT_BUF) >= 3:
                b2 = _INPUT_BUF[2]
                del _INPUT_BUF[:3]
                if b2 == ord("A"):
                    return "UP"
                if b2 == ord("B"):
                    return "DOWN"
                if b2 == ord("C"):
                    return "RIGHT"
                if b2 == ord("D"):
                    return "LEFT"
                continue
            del _INPUT_BUF[:2]
            continue

        if b1 == ord("["):
            if len(_INPUT_BUF) < 3:
                _fill_input_buf(0.015)
            end_i = -1
            for i in range(2, min(len(_INPUT_BUF), 24)):
                if 0x40 <= _INPUT_BUF[i] <= 0x7E:
                    end_i = i
                    break
            if end_i == -1:
                _fill_input_buf(0.015)
                for i in range(2, min(len(_INPUT_BUF), 24)):
                    if 0x40 <= _INPUT_BUF[i] <= 0x7E:
                        end_i = i
                        break
            if end_i == -1:
                del _INPUT_BUF[:2]
                continue

            seq = bytes(_INPUT_BUF[2: end_i + 1]).decode("ascii", "ignore")
            del _INPUT_BUF[: end_i + 1]
            final = seq[-1]
            body = seq[:-1]
            if ":3" in body:
                continue  # Ignore Kitty key-release events
            if final == "A":
                return "UP"
            if final == "B":
                return "DOWN"
            if final == "C":
                return "RIGHT"
            if final == "D":
                return "LEFT"
            if final == "Z":
                return "SHIFT_TAB"
            if final == "u":
                code_str = body.split(";")[0].split(":")[0]
                if code_str.isdigit():
                    code = int(code_str)
                    if code in _KITTY_KEYMAP:
                        return _KITTY_KEYMAP[code]
                    if 32 <= code < 127:
                        return chr(code)
            continue

        del _INPUT_BUF[0]
    return None
