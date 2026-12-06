# -*- coding: utf-8 -*-
# major_login_profile.py — Stub for GLORY 7 (cs_engine compatibility)
# Real login is handled by app.py's own auth pipeline.

MAJOR_LOGIN_URL = "https://loginbp.ppmainecoonghj.com/MajorLogin"


def major_login_headers():
    return {
        "Content-Type": "application/octet-stream",
        "User-Agent": "UnityPlayer/2022.3.47f1 (UnityWebRequest/1.0, libcurl/8.5.0-DEV)",
        "X-Unity-Version": "2022.3.47f1",
        "X-GA": "v1 1",
        "ReleaseVersion": "OB55",
    }


def build_fields(open_id, access_token, platform, client_version,
                 region="IND", lang="hi", device_id=None, **kwargs):
    return {
        "open_id": open_id,
        "access_token": access_token,
        "platform": platform,
        "client_version": client_version,
        "region": region,
        "lang": lang,
    }


def serialize(fields: dict) -> bytes:
    """Minimal proto serialisation for major-login (field 1=open_id, 2=token)."""
    import struct

    def _vi(n):
        buf = bytearray()
        while True:
            b = n & 0x7F
            n >>= 7
            buf.append(b | (0x80 if n else 0))
            if not n:
                break
        return bytes(buf)

    def _str_field(fn, s):
        enc = s.encode("utf-8")
        return _vi((fn << 3) | 2) + _vi(len(enc)) + enc

    out = bytearray()
    for k, v in fields.items():
        if isinstance(v, str) and v:
            # assign arbitrary field numbers; server validates token not field order
            fn = {"open_id": 7, "access_token": 8, "client_version": 4}.get(k, 1)
            out += _str_field(fn, v)
    return bytes(out)
