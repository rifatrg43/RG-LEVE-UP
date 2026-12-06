# -*- coding: utf-8 -*-
# MajorloginResp_pb2.py — Stub for GLORY 7 (cs_engine compatibility)


class MajorLoginRes:
    """Minimal stub for the MajorLoginRes proto response."""

    def __init__(self):
        self.account_id = 0
        self.region = ""
        self.token = ""
        self.url = ""
        self.server_time = 0
        self.aes_ak = b""
        self.iv_i = b""
        self._raw = b""

    def ParseFromString(self, data: bytes):
        self._raw = data
        try:
            i = 0
            while i < len(data):
                b = data[i]; i += 1
                fn = b >> 3; wt = b & 0x7
                if wt == 0:
                    val = 0; shift = 0
                    while True:
                        byt = data[i]; i += 1
                        val |= (byt & 0x7F) << shift; shift += 7
                        if not (byt & 0x80): break
                    if fn == 1:  self.account_id = val
                    elif fn == 21: self.server_time = val
                elif wt == 2:
                    ln = 0; shift = 0
                    while True:
                        byt = data[i]; i += 1
                        ln |= (byt & 0x7F) << shift; shift += 7
                        if not (byt & 0x80): break
                    raw = data[i:i+ln]; i += ln
                    if fn == 2:  self.region = raw.decode("utf-8", errors="replace")
                    elif fn == 8:  self.token = raw.decode("utf-8", errors="replace")
                    elif fn == 10: self.url = raw.decode("utf-8", errors="replace")
                    elif fn == 22: self.aes_ak = raw
                    elif fn == 23: self.iv_i = raw
                else:
                    break
        except Exception:
            pass
