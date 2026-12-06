# -*- coding: utf-8 -*-
# shared_accounts.py — Stub for GLORY 7 (cs_engine compatibility)
# Real account storage is managed by app.py's BotState + accounts.json.

import json
import os

_ACCOUNTS_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "accounts.json")


def load_accounts(path: str = None) -> list:
    """Load accounts from JSON file (returns list of dicts)."""
    fpath = path or _ACCOUNTS_FILE
    try:
        if os.path.exists(fpath):
            with open(fpath, "r", encoding="utf-8") as f:
                data = json.load(f)
                if isinstance(data, list):
                    return data
                return list(data.values()) if isinstance(data, dict) else []
    except Exception:
        pass
    return []


def append_account(account: dict, path: str = None) -> None:
    """Append a new account record to the JSON file."""
    fpath = path or _ACCOUNTS_FILE
    try:
        accounts = load_accounts(fpath)
        accounts.append(account)
        tmp = fpath + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(accounts, f, ensure_ascii=False, indent=2)
        os.replace(tmp, fpath)
    except Exception:
        pass
