# -*- coding: utf-8 -*-
# MajorloginReqBuild_pb2.py — Stub for GLORY 7 (cs_engine compatibility)


class MajorLogin:
    """Minimal stub mimicking the generated protobuf class."""

    def __init__(self):
        self._fields: dict = {}

    def __setattr__(self, name, value):
        if name.startswith("_"):
            super().__setattr__(name, value)
        else:
            self._fields[name] = value

    def __getattr__(self, name):
        if name.startswith("_"):
            raise AttributeError(name)
        return self._fields.get(name, "")

    def SerializeToString(self) -> bytes:
        def _vi(n):
            buf = bytearray()
            while True:
                b = n & 0x7F; n >>= 7
                buf.append(b | (0x80 if n else 0))
                if not n:
                    break
            return bytes(buf)

        def _str(fn, s):
            enc = s.encode() if isinstance(s, str) else bytes(s)
            return _vi((fn << 3) | 2) + _vi(len(enc)) + enc

        field_map = {
            "event_time": 3, "game_name": 4, "platform_id": 5,
            "client_version": 7, "open_id": 22, "access_token": 29,
        }
        out = bytearray()
        for k, v in self._fields.items():
            fn = field_map.get(k)
            if fn and v:
                out += _str(fn, str(v))
        return bytes(out)
