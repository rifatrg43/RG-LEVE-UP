# -*- coding: utf-8 -*-
# PorTs_pb2.py — Stub for GLORY 7 (cs_engine compatibility)


class GetLoginData:
    """Minimal stub for the GetLoginData proto response."""

    def __init__(self):
        self.nickname = ""
        self.functional_addrs = ""
        self.informational_addrs = ""
        self._raw = b""

    def ParseFromString(self, data: bytes):
        self._raw = data
        # Try to extract string fields (wire type 2) naively
        try:
            i = 0
            while i < len(data):
                b = data[i]; i += 1
                fn = b >> 3; wt = b & 0x7
                if wt == 2:
                    ln = 0; shift = 0
                    while True:
                        byt = data[i]; i += 1
                        ln |= (byt & 0x7F) << shift; shift += 7
                        if not (byt & 0x80): break
                    val = data[i:i+ln].decode("utf-8", errors="replace"); i += ln
                    if fn == 4:  self.nickname = val
                    elif fn == 14: self.functional_addrs = val
                    elif fn == 32: self.informational_addrs = val
                elif wt == 0:
                    while data[i] & 0x80: i += 1
                    i += 1
                else:
                    break
        except Exception:
            pass
