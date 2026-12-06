# -*- coding: utf-8 -*-
# rank_config.py — Mode enforcement for GLORY 7 (CS-only build)
# CS Ranked mode ID: 15

SUPPORTED_MODE = "CS"
CS_MODE_ID = 15


def require_mode(value=None):
    """
    Enforce CS-only mode.  Any explicit BR/unknown value is rejected.
    None / 0 / '' → default to CS.
    """
    if value in (None, "", 0, "0"):
        return CS_MODE_ID
    try:
        v = int(value)
    except (TypeError, ValueError):
        raise ValueError(f"Unsupported match mode: {value!r}. Only CS (mode {CS_MODE_ID}) is active.")
    if v != CS_MODE_ID:
        raise ValueError(
            f"Unsupported match mode {v}. Only CS RANK (mode {CS_MODE_ID}) is active in this build."
        )
    return CS_MODE_ID
