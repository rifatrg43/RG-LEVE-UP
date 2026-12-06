"""CS RANK account/TCP controller, specialized from the supplied build.
BR gameplay/startup/lifecycle is not included in this module.
"""
# Direct engine launch is supported in addition to the normal app/worker paths.
if __name__ == '__main__':
    from google_dns import install as _install_google_dns
    _install_google_dns()

import os
import sys
import re
import ssl
import json
import time
import uuid
import hmac
import string
import base64
import random
import hashlib
import asyncio
import queue
import socket
import signal
import struct
import threading
import traceback
import math
from datetime import datetime

from rank_config import require_mode


import aiohttp
import requests
import urllib3
from Crypto.Cipher import AES
from Crypto.Util.Padding import pad, unpad

import major_login_profile
import MajorloginReqBuild_pb2
import PorTs_pb2
from MajorloginResp_pb2 import MajorLoginRes as MajorLoginResponse

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

try:
    from protobuf_decoder.protobuf_decoder import Parser
    HAS_PARSER = True
except ImportError:
    HAS_PARSER = False
    Parser = None

REGION_LIST = ["IND", "ID", "TH", "ME", "EUROPE", "VN", "BD", "PK", "TW", "RU", "NA", "SAC", "BR", "SG", "US"]

REGION_LANG = {
    "ME": "ar", "IND": "hi", "ID": "id", "VN": "vi", "TH": "th",
    "BD": "bn", "PK": "ur", "TW": "zh", "EUROPE": "fr", "RU": "ru",
    "NA": "na", "SAC": "es", "BR": "pt", "SG": "ms", "US": "us",
}

REGION_GROUP = {
    "IND": "IND",
    "BR": "AMERICA", "US": "AMERICA", "NA": "AMERICA", "SAC": "AMERICA",
    "ID": "OTHERS", "TH": "OTHERS", "ME": "OTHERS", "EUROPE": "OTHERS",
    "VN": "OTHERS", "BD": "OTHERS", "PK": "OTHERS", "TW": "OTHERS",
    "RU": "OTHERS", "SG": "OTHERS",
}

REGION_URLS = {
    "IND": {"server": "https://loginbp.ppmainecoonghj.com/", "client": "https://client.ind.freefiremobile.com/"},
    "AMERICA": {"server": "https://loginbp.ppmainecoonghj.com/", "client": "https://client.us.freefiremobile.com/"},
    "OTHERS": {"server": "https://loginbp.ppmainecoonghj.com/", "client": "https://clientbp.ggpolarbear.com/"},
}

APP_ID = 100067
CLIENT_TYPE = 2
SOURCE = 2
SECRET = "2ee44819e9b4598845141067b281621874d0d5d7af9d8f7e00c1e54715b7d1e3"

GARENA_BASE = "https://100067.connect.garena.com/api/v2/oauth"
REGISTER_URL = f"{GARENA_BASE}/guest:register"
GRANT_URL = f"{GARENA_BASE}/guest/token:grant"
DATADOME_URL = "https://datadome.garena.com/js/"
VER_URL_BASE = "https://version.ggwhitehawk.com/live/ver.php"
PLAYSTORE_URL = "https://play.google.com/store/apps/details?id=com.dts.freefireth&hl=en&gl=US"

MIN_REGISTER_INTERVAL = 1.0
REGISTER_BACKOFF_START = 10.0
REGISTER_BACKOFF_MAX = 60.0
REGISTER_MAX_RETRIES = 6
DATADOME_MAX_RETRIES = 4
VER_MAX_ATTEMPTS = 3

USER_AGENT_MSDK = "GarenaMSDK/4.0.44(V2538 ;Android 16;en;US;app 1.132.1 2019121227;)"
USER_AGENT_UNITY = "UnityPlayer/2018.4.12f1 (UnityWebRequest/1.0, libcurl/8.5.0-DEV)"
USER_AGENT_WEB = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"

KEY = bytes([89, 103, 38, 116, 99, 37, 68, 69, 117, 104, 54, 37, 90, 99, 94, 56])
IV = bytes([54, 111, 121, 90, 68, 114, 50, 50, 69, 51, 121, 99, 104, 106, 77, 37])

_KEYSTREAM = bytes([
    0x30, 0x30, 0x30, 0x32, 0x30, 0x31, 0x37, 0x30, 0x30, 0x30, 0x30, 0x30, 0x32, 0x30, 0x31, 0x37,
    0x30, 0x30, 0x30, 0x30, 0x30, 0x32, 0x30, 0x31, 0x37, 0x30, 0x30, 0x30, 0x30, 0x30, 0x32, 0x30,
])

SESSION_HASH = "1ac4b80ecf0478a44203bf8fac6120f5"

ACCOUNTS_FILE = "accs.txt"
CLAN_TRACKER_FILE = "clan_tracker.json"
UDP_LOG_FILE = "udp_logs.txt"
AUTO_ACCEPT_FRIEND_REQUESTS = True

REGION = "IND"
LANG_CODE = "hi"

SETTLE_AFTER_ALL_JOIN = 1.5
SQUAD_PLAYERS = 4
CS_MODE_ID = 15
CS_MAP_ID = 1


def normalize_match_mode(value=None):
    """This standalone build has one supported queue; reject the other mode."""
    return require_mode(value)


def assignment_mode(value, default_mode_id):
    """Parse an assignment mode, defaulting only missing/zero values."""
    if value in (None, "", 0, "0"):
        return int(default_mode_id)
    try:
        return int(value)
    except (TypeError, ValueError, OverflowError):
        return None





_PLAY_VERSION = "2.133.21"      # match/UDP content line (kept at 2.133 per request).
_OB_VERSION = "OB55"

HARDCODED_CONFIG = {
    "latest_release_version": "OB55",
    "remote_version": "1.132.13",
    "cdn_url": "https://dl-bs.ggpolarbear.com/live/ABHotUpdates/",
    "abhotupdate_cdn_url": "https://core-bs.ggpolarbear.com/live/ABHotUpdates/",
    "client_ip": "103.200.36.133",
    "vercfg_sign": "1.f46ddde8bb35d74e",
    "region": REGION,
    "lang": LANG_CODE,
    "country_code": REGION,
    "server_url": "https://loginbp.ppmainecoonghj.com/",
    "client_url": "https://client.ind.freefiremobile.com/",
}

_print_lock = threading.Lock()
_file_lock = threading.Lock()
_gate_lock = threading.Lock()
_dd_lock = threading.Lock()
_count_lock = threading.Lock()

_last_register_time = 0.0
_success_count = 0
_failure_count = 0

_dd_session_cookie = None
_dd_expires_at = 0.0

_log_lock = threading.Lock()
_PENDING_FRIEND_ACCEPT_TASKS = set()

def _log(line):
    ts = datetime.now().strftime("%H:%M:%S.%f")[:-3]
    with _log_lock:
        print(f"[{ts}] {line}", flush=True)
        try:
            with open(UDP_LOG_FILE, "a", encoding="utf-8") as f:
                f.write(f"[{ts}] {line}\n")
        except Exception:
            pass

def _tag(i, n):
    return f"{i:>2}/{n}"

def gen_nickname(prefix="vai"):
    chars = string.ascii_lowercase + string.digits
    suffix = ''.join(random.choices(chars, k=4))
    return f"{prefix}_{suffix}"

def enc_aes(data):
    return AES.new(KEY, AES.MODE_CBC, IV).encrypt(pad(data, 16))

def dec_aes(data):
    try:
        return unpad(AES.new(KEY, AES.MODE_CBC, IV).decrypt(data), 16)
    except ValueError:
        return AES.new(KEY, AES.MODE_CBC, IV).decrypt(data)

def sign_body(body):
    return hmac.new(SECRET.encode(), body.encode(), hashlib.sha256).hexdigest()

def encode_open_id(open_id):
    return bytes(ord(open_id[i]) ^ _KEYSTREAM[i % len(_KEYSTREAM)] for i in range(len(open_id)))

def decode_jwt_payload(token):
    try:
        parts = token.split(".")
        if len(parts) != 3:
            return {}
        p2 = parts[1] + "=" * (-len(parts[1]) % 4)
        return json.loads(base64.urlsafe_b64decode(p2))
    except Exception:
        return {}

def enc_varint(v):
    out = bytearray()
    while True:
        b = v & 0x7F
        v >>= 7
        out.append(b | (0x80 if v else 0))
        if not v:
            return bytes(out)

def read_varint(data, off):
    v, s = 0, 0
    while True:
        b = data[off]
        off += 1
        v |= (b & 0x7F) << s
        if not (b & 0x80):
            return v, off
        s += 7

def ptag(f, wt):
    return enc_varint((f << 3) | wt)

def f_vint(f, n):
    return ptag(f, 0) + enc_varint(n)

def f_bytes(f, b):
    return ptag(f, 2) + enc_varint(len(b)) + b

def f_str(f, s):
    b = s.encode("utf-8")
    return ptag(f, 2) + enc_varint(len(b)) + b

def parse_proto(data):
    fields = {}
    i = 0
    while i < len(data):
        try:
            key, i = read_varint(data, i)
        except Exception:
            break
        fn, wt = key >> 3, key & 7
        try:
            if wt == 0:
                v, i = read_varint(data, i)
                fields.setdefault(fn, []).append(("varint", v))
            elif wt == 1:
                v = int.from_bytes(data[i:i+8], "little")
                i += 8
                fields.setdefault(fn, []).append(("u64", v))
            elif wt == 2:
                ln, i = read_varint(data, i)
                raw = data[i:i+ln]
                i += ln
                s_ok = False
                try:
                    s = raw.decode("utf-8")
                    if s.isprintable():
                        fields.setdefault(fn, []).append(("string", s))
                        s_ok = True
                except UnicodeDecodeError:
                    pass
                if not s_ok:
                    fields.setdefault(fn, []).append(("bytes", raw.hex()))
            elif wt == 5:
                v = int.from_bytes(data[i:i+4], "little")
                i += 4
                fields.setdefault(fn, []).append(("u32", v))
            else:
                break
        except Exception:
            break
    return fields

def first_value(fields, field_num, want_kind=None):
    for kind, v in fields.get(field_num, []):
        if want_kind is None or kind == want_kind:
            return v
    return None

def _load_json_dict(path):
    if not os.path.exists(path):
        return {}
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}

from shared_accounts import load_accounts, append_account


def load_clan_tracker():
    return _load_json_dict(CLAN_TRACKER_FILE)

def save_clan_tracker(tracker):
    with _file_lock:
        with open(CLAN_TRACKER_FILE, "w", encoding="utf-8") as f:
            json.dump(tracker, f, indent=2, ensure_ascii=False)

def track_account_clan(uid, clan_id, account_name="", ingame_id=""):
    tracker = load_clan_tracker()
    if "clans" not in tracker:
        tracker["clans"] = {}
    if "accounts" not in tracker:
        tracker["accounts"] = {}
    clan_key = str(clan_id)
    if clan_key not in tracker["clans"]:
        tracker["clans"][clan_key] = {"accounts": [], "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S")}
    if uid not in tracker["clans"][clan_key]["accounts"]:
        tracker["clans"][clan_key]["accounts"].append(uid)
    tracker["accounts"][uid] = {
        "clan_id": clan_key,
        "name": account_name,
        "ingame_id": ingame_id,
        "joined_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    }
    save_clan_tracker(tracker)
    return True

def get_play_store_version():
    headers = {"User-Agent": USER_AGENT_WEB, "Accept-Language": "en-US,en;q=0.9"}
    response = requests.get(PLAYSTORE_URL, headers=headers, timeout=15,
                            verify=True, allow_redirects=False)
    if response.status_code != 200:
        raise RuntimeError("Play Store HTTP status was not 200")
    html = response.text
    versions = re.findall(r"\b(1\.\d{1,3}\.\d{1,3})\b", html)
    if not versions:
        raise RuntimeError("no version on playstore page")
    real = [v for v in versions if v != "1.000.000"]
    return (real or versions)[-1]

def fetch_ver_config(initial_version, region=None, lang=None):
    region = region or REGION
    lang = lang or REGION_LANG.get(region, "en")
    version = initial_version
    last = None
    for attempt in range(1, VER_MAX_ATTEMPTS + 1):
        url = (
            f"{VER_URL_BASE}?version={version}"
            f"&lang={lang}&device=android&channel=3rd_party&appstore=thirdparty"
            f"&region={region}&whitelist_version=1.7.0&whitelist_sp_version=1.0.0"
            f"&device_name=vivo%20V2538"
            f"&device_CPU=ARM64%20FP%20ASIMD%20AES"
            f"&device_GPU=Adreno%20%28TM%29%20722"
            f"&device_mem=7282"
        )
        try:
            response = requests.get(url, timeout=15, verify=True, allow_redirects=False)
            if response.status_code != 200:
                raise RuntimeError("Version config HTTP status was not 200")
            cfg = response.json()
        except Exception as e:
            last = e
            time.sleep(1.0 * attempt)
            continue
        if cfg.get("code") == 0:
            grp = REGION_GROUP.get(region, "OTHERS")
            cfg["region"] = region
            cfg["lang"] = lang
            cfg["country_code"] = region
            cfg["server_url"] = REGION_URLS[grp]["server"]
            cfg["client_url"] = REGION_URLS[grp]["client"]
            return cfg
        if cfg.get("remote_version"):
            version = cfg["remote_version"]
        last = cfg
        time.sleep(1.0 * attempt)
    raise RuntimeError(f"ver.php failed: {last}")

def get_datadome(tag, force=False):
    global _dd_session_cookie, _dd_expires_at
    with _dd_lock:
        now = time.time()
        if not force and _dd_session_cookie and _dd_expires_at > now:
            return _dd_session_cookie
        headers = {
            "User-Agent": USER_AGENT_WEB,
            "Content-Type": "application/x-www-form-urlencoded",
            "Referer": "https://sso.garena.com/universal/register?locale=en-SG",
            "Origin": "https://sso.garena.com",
            "Accept": "application/json, text/plain, */*",
            "Accept-Language": "en-US,en;q=0.9",
        }
        payload = {
            "jsType": "le",
            "eventCounters": '{"mousemove":1,"click":1,"keydown":11}',
            "ddk": "AE3F04AD3F0D3A462481A337485081",
            "Referer": "https://sso.garena.com/universal/register?locale=en-SG",
            "request": "/universal/register?locale=en-SG",
            "responsePage": "origin",
            "ddv": "5.7.0",
        }
        last = None
        for attempt in range(1, DATADOME_MAX_RETRIES + 1):
            try:
                r = requests.post(DATADOME_URL, data=payload, headers=headers, timeout=15,
                                  verify=True, allow_redirects=False)
                if r.status_code != 200:
                    raise RuntimeError("DataDome HTTP status was not 200")
                result = r.json()
            except Exception as e:
                last = e
                time.sleep(1.5 * attempt)
                continue
            if result.get("status") == 200 and result.get("cookie"):
                for part in result["cookie"].split(";"):
                    if "datadome=" in part:
                        dd = part.replace("datadome=", "").strip()
                        if dd:
                            _dd_session_cookie = dd
                            _dd_expires_at = now + 300.0
                            return dd
            last = result
            time.sleep(1.5 * attempt)
        raise RuntimeError(f"DataDome failed: {last}")

def _normalize_uid(uid):
    s = str(uid).strip()
    if s.isdigit():
        return int(s)
    return s

def _wait_register_slot(tag):
    global _last_register_time
    while True:
        with _gate_lock:
            now = time.time()
            wait = MIN_REGISTER_INTERVAL - (now - _last_register_time)
            if wait <= 0:
                _last_register_time = now
                return
        time.sleep(min(wait, 0.5))

def guest_register(tag, device_id, max_retries=REGISTER_MAX_RETRIES):
    pwd = ''.join(random.choices(string.ascii_uppercase + string.digits, k=64))
    payload = {"app_id": APP_ID, "client_type": CLIENT_TYPE, "password": pwd, "source": SOURCE}
    body = json.dumps(payload, separators=(",", ":"))
    last_err = None
    for attempt in range(1, max_retries + 1):
        _wait_register_slot(tag)
        datadome = get_datadome(tag, force=(attempt > 1 and attempt % 3 == 0))
        headers = {
            "User-Agent": USER_AGENT_MSDK,
            "Authorization": f"Signature {sign_body(body)}",
            "Cookie": f"datadome={datadome}",
            "Accept": "application/json",
            "Content-Type": "application/json; charset=utf-8",
        }
        try:
            r = requests.post(REGISTER_URL, data=body, headers=headers, timeout=25)
            data = r.json()
        except Exception as e:
            last_err = e
            time.sleep(2.0 * attempt)
            continue
        code = data.get("code")
        if code == 0:
            return str(data["data"]["uid"]), pwd
        if code in (1006, 1005):
            wait = min(REGISTER_BACKOFF_START * (2 ** (attempt - 1)), REGISTER_BACKOFF_MAX)
            last_err = data
            time.sleep(wait)
            continue
        raise RuntimeError(f"guest:register failed: {data}")
    raise RuntimeError(f"guest:register gave up: {last_err}")

def guest_token(tag, uid, device_id, password):
    uid_val = _normalize_uid(uid)
    payload = {
        "client_id": APP_ID, "client_secret": SECRET, "client_type": CLIENT_TYPE,
        "device_id": device_id, "password": password, "response_type": "token", "uid": uid_val,
    }
    body = json.dumps(payload, separators=(",", ":"))
    datadome = get_datadome(tag)
    last_err = None
    for attempt in range(1, 5):
        headers = {
            "User-Agent": USER_AGENT_MSDK,
            "Authorization": f"Signature {sign_body(body)}",
            "Cookie": f"datadome={datadome}",
            "Accept": "application/json",
            "Content-Type": "application/json; charset=utf-8",
        }
        try:
            r = requests.post(GRANT_URL, data=body, headers=headers, timeout=20,
                              verify=True, allow_redirects=False)
            if r.status_code != 200:
                raise RuntimeError("Token grant HTTP status was not 200")
            data = r.json()
        except Exception as e:
            last_err = e
            time.sleep(2.0 * attempt)
            continue
        code = data.get("code")
        if code == 0:
            return data["data"]
        if code in (1006, 1005):
            wait = min(REGISTER_BACKOFF_START * (2 ** (attempt - 1)), REGISTER_BACKOFF_MAX)
            last_err = data
            time.sleep(wait)
            continue
        last_err = data
        if attempt < 4:
            datadome = get_datadome(tag, force=True)
            time.sleep(1.5 * attempt)
            continue
    raise RuntimeError(f"guest/token:grant failed: {last_err}")

def major_register(tag, open_id, access_token, name, password, cfg):
    url = cfg["server_url"].rstrip("/") + "/MajorRegister"
    lang = cfg.get("lang", "en")
    body = f_str(1, name)
    body += f_str(2, access_token)
    body += f_str(3, open_id)
    body += f_vint(5, 102000007)
    body += f_vint(6, 4)
    body += f_vint(7, 1)
    body += f_vint(13, 1)
    body += f_bytes(14, encode_open_id(open_id))
    body += f_str(15, lang)
    body += f_vint(16, 2)
    body += f_str(22, password)
    headers = {
        "User-Agent": USER_AGENT_UNITY,
        "Accept": "*/*",
        "Accept-Encoding": "deflate, gzip",
        "Authorization": "Bearer",
        "X-GA": "v1 1",
        "X-GA-SV": str(int(time.time())),
        "ReleaseVersion": cfg["latest_release_version"],
        "Content-Type": "application/x-www-form-urlencoded",
        "X-Unity-Version": "2018.4.12f1",
    }
    r = requests.post(url, data=enc_aes(body), headers=headers, timeout=20)
    try:
        fields = parse_proto(dec_aes(r.content))
    except Exception:
        fields = parse_proto(r.content)
    result = first_value(fields, 1, "varint")
    return result == 1

def build_major_login_pb2(open_id, access_token, platform, client_version, region="IND",
                          country="IND", lang="en"):
    p = MajorloginReqBuild_pb2.MajorLogin()
    p.open_id = open_id
    p.access_token = access_token
    p.client_version = client_version
    p.event_time = str(int(time.time()))
    p.game_name = "free fire"
    p.platform_id = 1
    p.system_software = "Android OS 16 / API-36 (BP4A.251205.006/M066BXXS8CZI1)"
    p.system_hardware = "Handheld"
    p.telecom_operator = "WIFI"
    p.network_type = "WIFI"
    p.screen_width = 1600
    p.screen_height = 720
    p.screen_dpi = "300"
    p.processor_details = "ARM64 FP ASIMD AES | 2400 | 8"
    p.memory = 3507
    p.gpu_renderer = "Mali-G57 MC2"
    p.gpu_version = "OpenGL ES 3.2 v1.r38p1"
    p.unique_device_id = "Google|6acc6a56-b955-42d6-9920-7c3faa8992e3"
    p.client_ip = "122.174.21.30"
    p.language = lang
    p.open_id_type = "4"
    p.device_type = "Handheld"
    p.device_model = "samsung SM-M066B"
    p.country_code = country
    p.platform_sdk_id = 1
    p.network_operator_a = "WIFI"
    p.network_type_a = "WIFI"
    p.client_using_version = SESSION_HASH
    p.external_storage_total = 47195
    p.external_storage_available = 19418
    p.internal_storage_total = 5135
    p.internal_storage_available = 5135
    p.game_disk_storage_available = 19546
    p.game_disk_storage_total = 47195
    p.external_sdcard_avail_storage = 19546
    p.external_sdcard_total_storage = 47195
    p.field_70 = 4
    p.login_by = 3
    p.library_path = "/data/app/~~bsxEK2UVui2u9YoL_QKi_w==/com.garena.game.ffi-p7Uh_JDc-8hCjRgLvsaRqg==/lib/arm64"
    p.reg_avatar = 3
    p.library_token = ("dd9d4c174e0472d34b7fd34bd5924bc9|"
                       "/data/app/~~bsxEK2UVui2u9YoL_QKi_w==/com.garena.game.ffi-p7Uh_JDc-8hCjRgLvsaRqg==/base.apk")
    p.channel_type = 3
    p.cpu_type = 2
    p.cpu_architecture = "64"
    p.client_version_code = "2019121269"
    p.field_85 = 3
    p.graphics_api = "OpenGLES2"
    p.supported_astc_bitset = 8191
    p.login_open_id_type = 4
    p.loading_time = 13070
    p.release_channel = "android"
    p.extra_info = ("KqsHT3kf8XDT3vqFEnlSSQFMl5SRiWL2SxIxcx47LozWRI7AqvwWJ9eJ/"
                    "fXX0amawG9xA6DLOyWSJCij9Fp7M5o3bzp7/MjO1jDqX8PwDD8qq5vO")
    p.android_engine_init_flag = 111107
    p.field_96 = json.dumps({"cur_rate": [90, 60], "support_etc2": False},
                            separators=(",", ":"))
    p.if_push = 1
    p.is_vpn = 1
    p.origin_platform_type = "4"
    p.primary_platform_type = "4"
    p.field_102 = b""
    p.field_104 = 80395
    p.field_105 = 1
    p.field_106 = ("https://dl-tata.freefireind.in/live/ABHotUpdates/"
                   "|https://core-tata.freefireind.in/live/ABHotUpdates/"
                   "|dff941d41e6e3a9e76f05ed71fdc8d87")
    p.field_107 = "1.6168622e0868ddbd"
    if str(region or country).upper() == "IND":
        # Reuse this engine's existing reported device/IP rather than copying
        # the individual device identifier and IP from the reference script.
        fields = major_login_profile.build_fields(
            open_id, access_token, device_id=p.unique_device_id,
            reported_ip=p.client_ip, platform=platform)
        return enc_aes(major_login_profile.serialize(fields))
    return enc_aes(p.SerializeToString())

def build_get_login_data_pb2(open_id, access_token, platform, client_version, jwt,
                             server_url, region="IND", country="IND", lang="en"):
    p = MajorloginReqBuild_pb2.MajorLogin()
    p.open_id = open_id
    p.access_token = access_token
    p.client_version = client_version
    p.event_time = str(int(time.time()))
    p.game_name = "free fire"
    p.platform_id = 1
    p.system_software = "Android OS 16 / API-36 (BP4A.251205.006/M066BXXS8CZI1)"
    p.system_hardware = "Handheld"
    p.telecom_operator = "WIFI"
    p.network_type = "WIFI"
    p.screen_width = 1600
    p.screen_height = 720
    p.screen_dpi = "300"
    p.processor_details = "ARM64 FP ASIMD AES | 2400 | 8"
    p.memory = 3507
    p.gpu_renderer = "Mali-G57 MC2"
    p.gpu_version = "OpenGL ES 3.2 v1.r38p1"
    p.unique_device_id = "Google|6acc6a56-b955-42d6-9920-7c3faa8992e3"
    p.client_ip = "122.174.21.30"
    p.language = lang
    p.open_id_type = "4"
    p.device_type = "Handheld"
    p.device_model = "samsung SM-M066B"
    p.country_code = country
    p.platform_sdk_id = 1
    p.network_operator_a = "WIFI"
    p.network_type_a = "WIFI"
    p.client_using_version = SESSION_HASH
    p.external_storage_total = 47195
    p.external_storage_available = 19418
    p.internal_storage_total = 5135
    p.internal_storage_available = 5135
    p.game_disk_storage_available = 19546
    p.game_disk_storage_total = 47195
    p.external_sdcard_avail_storage = 19546
    p.external_sdcard_total_storage = 47195
    p.field_70 = 4
    p.login_by = 3
    p.library_path = "/data/app/~~bsxEK2UVui2u9YoL_QKi_w==/com.garena.game.ffi-p7Uh_JDc-8hCjRgLvsaRqg==/lib/arm64"
    p.reg_avatar = 3
    p.library_token = ("dd9d4c174e0472d34b7fd34bd5924bc9|"
                       "/data/app/~~bsxEK2UVui2u9YoL_QKi_w==/com.garena.game.ffi-p7Uh_JDc-8hCjRgLvsaRqg==/base.apk")
    p.channel_type = 3
    p.cpu_type = 2
    p.cpu_architecture = "64"
    p.client_version_code = "2019121269"
    p.field_85 = 3
    p.graphics_api = "OpenGLES2"
    p.supported_astc_bitset = 8191
    p.login_open_id_type = 4
    p.loading_time = 13070
    p.release_channel = "android"
    p.extra_info = ("KqsHT3kf8XDT3vqFEnlSSQFMl5SRiWL2SxIxcx47LozWRI7AqvwWJ9eJ/"
                    "fXX0amawG9xA6DLOyWSJCij9Fp7M5o3bzp7/MjO1jDqX8PwDD8qq5vO")
    p.android_engine_init_flag = 111107
    p.field_96 = json.dumps({"cur_rate": [90, 60], "support_etc2": False},
                            separators=(",", ":"))
    p.if_push = 1
    p.is_vpn = 1
    p.origin_platform_type = "4"
    p.primary_platform_type = "4"
    p.field_102 = b""
    p.field_104 = 80395
    p.field_105 = 1
    p.field_106 = ("https://dl-tata.freefireind.in/live/ABHotUpdates/"
                   "|https://core-tata.freefireind.in/live/ABHotUpdates/"
                   "|dff941d41e6e3a9e76f05ed71fdc8d87")
    p.field_107 = "1.6168622e0868ddbd"
    return enc_aes(p.SerializeToString())

def major_login(tag, open_id, access_token, cfg, platform, region=None):
    url = cfg["server_url"].rstrip("/") + "/MajorLogin"
    selected_region = str(cfg.get("region") or region or "IND").upper()
    plain = build_major_login_pb2(open_id, access_token, platform,
                                  cfg["remote_version"], selected_region,
                                  cfg.get("country_code", "IN"), cfg.get("lang", "en"))
    headers = {
        "User-Agent": USER_AGENT_UNITY,
        "Accept": "*/*",
        "Accept-Encoding": "deflate, gzip",
        "Authorization": "Bearer",
        "X-GA": "v1 1",
        "X-GA-SV": str(int(time.time())),
        "ReleaseVersion": cfg["latest_release_version"],
        "Content-Type": "application/x-www-form-urlencoded",
        "X-Unity-Version": "2018.4.12f1",
    }
    reference_profile = selected_region == "IND"
    if reference_profile:
        url = major_login_profile.MAJOR_LOGIN_URL
        headers = major_login_profile.major_login_headers()
    r = requests.post(url, data=plain, headers=headers,
                      timeout=30 if reference_profile else 20)
    if r.status_code != 200:
        raise RuntimeError(f"MajorLogin HTTP {r.status_code}")
    body = r.content

    def _try(blob):
        if len(blob) < 10:
            return None
        try:
            m = MajorLoginResponse()
            m.ParseFromString(blob)
            if getattr(m, "token", "") and getattr(m, "account_id", 0):
                return m
        except Exception:
            return None

    cand = _try(body)
    if not cand and len(body) > 64:
        cand = _try(body[64:])
    if not cand:
        for off in range(1, min(128, len(body))):
            cand = _try(body[off:])
            if cand:
                break
    if not cand:
        raise RuntimeError("MajorLogin parse failed")
    return {
        "account_id": cand.account_id,
        "jwt": cand.token,
        "game_url": getattr(cand, "server_url", "") or cfg["server_url"],
        "region": getattr(cand, "lock_region", "") or selected_region,
        "aes_key": getattr(cand, "ak", b""),
        "aes_iv": getattr(cand, "aiv", b""),
        "server_time": getattr(cand, "kts", 0),
    }

def get_login_data(tag, open_id, access_token, cfg, platform, jwt):
    url = cfg["client_url"].rstrip("/") + "/GetLoginData"
    plain = build_get_login_data_pb2(open_id, access_token, platform,
                                     cfg["remote_version"], jwt,
                                     cfg["client_url"], cfg.get("region", "IND"),
                                     cfg.get("country_code", "IN"), cfg.get("lang", "en"))
    headers = {
        "User-Agent": USER_AGENT_UNITY,
        "Accept": "*/*",
        "Accept-Encoding": "deflate, gzip",
        "Authorization": f"Bearer {jwt}",
        "X-GA": "v1 1",
        "X-GA-SV": str(int(time.time())),
        "ReleaseVersion": cfg["latest_release_version"],
        "Content-Type": "application/x-www-form-urlencoded",
        "X-Unity-Version": "2018.4.12f1",
    }
    r = requests.post(url, data=plain, headers=headers, timeout=20)
    if r.status_code != 200:
        raise RuntimeError(f"GetLoginData HTTP {r.status_code}")
    body = r.content

    def _try(blob):
        try:
            m = PorTs_pb2.GetLoginData()
            m.ParseFromString(blob)
            if getattr(m, "AccountUID", 0) or getattr(m, "Online_IP_Port", ""):
                return m
        except Exception:
            return None

    cand = _try(body)
    if not cand and len(body) > 64:
        cand = _try(body[64:])
    if not cand:
        for off in range(1, min(128, len(body))):
            cand = _try(body[off:])
            if cand:
                break
    if not cand:
        raise RuntimeError("GetLoginData parse failed")
    return {
        "account_id": getattr(cand, "AccountUID", 0),
        "region": getattr(cand, "Region", "") or cfg.get("region", "IND"),
        "nickname": getattr(cand, "Nickname", ""),
        "game_server": getattr(cand, "Online_IP_Port", ""),
        "chat_server": getattr(cand, "Chat_IP_Port", ""),
        "event_url": getattr(cand, "Event_URL", ""),
    }

def build_region_cfg(region):
    region = region.upper()
    grp = REGION_GROUP.get(region, "OTHERS")
    cfg = dict(HARDCODED_CONFIG)
    cfg["region"] = region
    cfg["lang"] = REGION_LANG.get(region, "en")
    cfg["country_code"] = region
    cfg["server_url"] = REGION_URLS[grp]["server"]
    cfg["client_url"] = REGION_URLS[grp]["client"]
    return cfg


def create_one_account(index, total, cfg, custom_name=None):
    tag = _tag(index, total)
    time.sleep(random.uniform(0.05, 0.5))
    try:
        print(f"  [{tag}] register...", end="", flush=True)
        device_id = "02-" + str(uuid.uuid4())
        uid, password = guest_register(tag, device_id)
        print(f" uid={uid}", end="", flush=True)

        print(f"  token...", end="", flush=True)
        tokens = guest_token(tag, uid, device_id, password)
        open_id = tokens["open_id"]
        access_token = tokens["access_token"]
        platform = int(tokens.get("platform", tokens.get("main_active_platform", 4)) or 4)
        print(f" ok", end="", flush=True)

        print(f"  nick...", end="", flush=True)
        nickname = gen_nickname(custom_name if custom_name else "vai")
        print(f" {nickname}", end="", flush=True)

        print(f"  majreg...", end="", flush=True)
        ok = major_register(tag, open_id, access_token, nickname, password, cfg)
        if not ok:
            print(f" skip", end="", flush=True)
        else:
            print(f" ok", end="", flush=True)

        print(f"  login...", end="", flush=True)
        login = major_login(tag, open_id, access_token, cfg, platform, region=cfg["country_code"])
        payload = decode_jwt_payload(login["jwt"]) if login.get("jwt") else {}
        lock_reg = (payload.get("lock_region") or cfg["country_code"]).upper()

        cfg_use = cfg
        if lock_reg != cfg.get("country_code", cfg["region"]):
            cfg_use = build_region_cfg(lock_reg)
            login = major_login(tag, open_id, access_token, cfg_use, platform, region=lock_reg)

        print(f"  data...", end="", flush=True)
        ld = get_login_data(tag, open_id, access_token, cfg_use, platform, login["jwt"])
        print(f" done", flush=True)

        account = {
            "uid": uid,
            "pass": password,
            "name": nickname,
            "ingame_id": login.get("account_id"),
            "region": lock_reg,
            "open_id": open_id,
            "access_token": access_token,
            "refresh_token": tokens.get("refresh_token"),
            "jwt": login.get("jwt"),
            "game_server": ld.get("game_server"),
            "chat_server": ld.get("chat_server"),
            "game_url": login.get("game_url") or cfg_use["server_url"],
            "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        }
        append_account(account)
        global _success_count
        with _count_lock:
            _success_count += 1
        return account
    except Exception as e:
        global _failure_count
        with _count_lock:
            _failure_count += 1
        print(f"  X [{tag}] FAILED: {e}")
        return None

def ask_region_menu(default="IND"):
    print(f"\n  Choose Region:")
    row = []
    for i, r in enumerate(REGION_LIST, 1):
        row.append(f"{i:>2}. {r}")
        if i % 3 == 0:
            print(f"      " + "      ".join(row))
            row = []
    if row:
        print(f"      " + "      ".join(row))
    while True:
        try:
            raw = input("  > ").strip().upper()
        except (EOFError, KeyboardInterrupt):
            sys.exit(0)
        if not raw:
            return default
        if raw in REGION_LIST:
            return raw
        if raw.isdigit() and 1 <= int(raw) <= len(REGION_LIST):
            return REGION_LIST[int(raw) - 1]
        print(f"  ! invalid, try again")

def generate_accounts_interactive():
    print(f"\n  Gen Count => ", end="")
    try:
        count = int(input().strip())
    except (ValueError, EOFError, KeyboardInterrupt):
        return []
    if count <= 0:
        return []

    print(f"  Name => ", end="")
    try:
        name_prefix = input().strip()
    except (EOFError, KeyboardInterrupt):
        return []
    if not name_prefix:
        name_prefix = "vai"

    global REGION, LANG_CODE
    REGION = ask_region_menu(default=REGION)
    LANG_CODE = REGION_LANG.get(REGION, "en")
    print(f"\n  Region => {REGION}\n")

    cfg = build_region_cfg(REGION)

    try:
        pv = get_play_store_version()
        fresh = fetch_ver_config(pv, region=REGION, lang=LANG_CODE)
        # Registration may use the existing version-config response without
        # executing the supplied program's remote configuration subprocess.
        # The MIDx adapter validates it and otherwise uses the source fallback.
        if fresh.get("remote_version"):
            cfg["registration_version"] = fresh["remote_version"]
        for k, v in fresh.items():
            # Pin the login client_version to the hardcoded seed (1.132.13);
            # never let ver.php override it. Other negotiated fields (cdn, sign) kept.
            if v and k != "remote_version":
                cfg[k] = v
    except Exception:
        pass

    from midx_guest import create_one_account as create_midx_account
    accounts = []
    for i in range(1, count + 1):
        try:
            acc = create_midx_account(sys.modules[__name__], i, count, cfg, name_prefix)
            if acc:
                accounts.append(acc)
                print(f"  Gen => {acc['name']}")
        except Exception as e:
            # Request exceptions can contain credentials; report only the type.
            print(f"  X [{i}/{count}] failed: {type(e).__name__}")
        time.sleep(0.5)

    return accounts

async def EnC_Vr(N):
    if N < 0:
        return b''
    H = []
    while True:
        BesTo = N & 0x7F
        N >>= 7
        if N:
            BesTo |= 0x80
        H.append(BesTo)
        if not N:
            break
    return bytes(H)

async def CrEaTe_VarianT(field_number, value):
    field_header = (field_number << 3) | 0
    return await EnC_Vr(field_header) + await EnC_Vr(value)

async def CrEaTe_LenGTh(field_number, value):
    field_header = (field_number << 3) | 2
    encoded_value = value.encode() if isinstance(value, str) else value
    return await EnC_Vr(field_header) + await EnC_Vr(len(encoded_value)) + encoded_value

async def CrEaTe_ProTo(fields):
    packet = bytearray()
    for field, value in fields.items():
        if isinstance(value, list):
            for item in value:
                if isinstance(item, dict):
                    nested = await CrEaTe_ProTo(item)
                    packet.extend(await CrEaTe_LenGTh(field, nested))
                elif isinstance(item, int):
                    packet.extend(await CrEaTe_VarianT(field, item))
                elif isinstance(item, (str, bytes)):
                    packet.extend(await CrEaTe_LenGTh(field, item))
        elif isinstance(value, dict):
            nested_packet = await CrEaTe_ProTo(value)
            packet.extend(await CrEaTe_LenGTh(field, nested_packet))
        elif isinstance(value, int):
            packet.extend(await CrEaTe_VarianT(field, value))
        elif isinstance(value, (str, bytes)):
            packet.extend(await CrEaTe_LenGTh(field, value))
    return packet

async def encrypted_proto(encoded_hex):
    key = b'Yg&tc%DEuh6%Zc^8'
    iv = b'6oyZDr22E3ychjM%'
    cipher = AES.new(key, AES.MODE_CBC, iv)
    padded_message = pad(bytes(encoded_hex), AES.block_size)
    return cipher.encrypt(padded_message)

async def GeNeRaTeAccEss(uid, password):
    url = "https://100067.connect.garena.com/oauth/guest/token/grant"
    versions = ['4.0.18P6', '4.0.19P7', '4.0.20P1', '4.1.0P3', '4.1.5P2', '4.2.1P8',
                '4.2.3P1', '5.0.1B2', '5.0.2P4', '5.1.0P1', '5.2.0B1', '5.2.5P3',
                '5.3.0B1', '5.3.2P2', '5.4.0P1', '5.4.3B2', '5.5.0P1', '5.5.2P3']
    models = ['SM-A125F', 'SM-A225F', 'SM-A325M', 'SM-A515F', 'SM-A725F', 'SM-M215F', 'SM-M325FV',
              'Redmi 9A', 'Redmi 9C', 'POCO M3', 'POCO M4 Pro', 'RMX2185', 'RMX3085',
              'moto g(9) play', 'CPH2239', 'V2027', 'OnePlus Nord', 'ASUS_Z01QD']
    android_versions = ['9', '10', '11', '12', '13', '14']
    languages = ['en-US', 'es-MX', 'pt-BR', 'id-ID', 'ru-RU', 'hi-IN']
    countries = ['USA', 'MEX', 'BRA', 'IDN', 'RUS', 'IND']
    ua = (f"GarenaMSDK/{random.choice(versions)}({random.choice(models)};"
          f"Android {random.choice(android_versions)};"
          f"{random.choice(languages)};{random.choice(countries)};)")
    headers = {
        "Host": "100067.connect.garena.com",
        "User-Agent": ua,
        "Content-Type": "application/x-www-form-urlencoded",
        "Accept-Encoding": "gzip, deflate, br",
        "Connection": "close"
    }
    data = {
        "uid": uid, "password": password,
        "response_type": "token", "client_type": "2",
        "client_secret": SECRET,
        "client_id": "100067"
    }
    try:
        async with aiohttp.ClientSession() as session:
            async with session.post(url, headers=headers, data=data) as response:
                if response.status != 200:
                    return None, None, None
                response_data = await response.json()
                open_id = response_data.get("open_id")
                access_token = response_data.get("access_token")
                platform = response_data.get("platform")
                if open_id and access_token:
                    return open_id, access_token, platform
                return None, None, None
    except Exception:
        return None, None, None

async def SendRequestJoinClan(base_url, jwt, clan_id, region):
    url = f"{base_url}/RequestJoinClan"
    proto_body = await CrEaTe_ProTo({1: int(clan_id)})
    payload = await encrypted_proto(proto_body)
    headers = {
        "User-Agent": "UnityPlayer/2018.4.12f1 (UnityWebRequest/1.0, libcurl/8.5.0-DEV)",
        "Accept": "*/*",
        "Accept-Encoding": "deflate, gzip",
        "X-Ga-Sv": "1789534056",
        "Authorization": f"Bearer {jwt}",
        "X-Ga": "v1 1",
        "ReleaseVersion": _OB_VERSION,
        "Content-Type": "application/x-www-form-urlencoded",
        "X-Unity-Version": "2018.4.12f1",
        "Connection": "Keep-Alive",
        "Expect": "100-continue",
        "X-Region": region,
    }
    ssl_context = ssl.create_default_context()
    ssl_context.check_hostname = False
    ssl_context.verify_mode = ssl.CERT_NONE
    async with aiohttp.ClientSession() as session:
        async with session.post(url, data=payload, headers=headers, ssl=ssl_context) as response:
            resp = await response.read()
            return response.status, resp

async def join_clan_for_account(account, clan_id):
    uid = str(account.get("uid") or "").strip()
    password = account.get("pass") or account.get("password")
    if not uid or not password:
        return False, "Missing uid or password"

    account_region = (account.get("region") or REGION).upper()

    try:
        open_id, access_token, platform = await GeNeRaTeAccEss(uid, password)
    except Exception as e:
        return False, f"Token grant failed: {e}"
    if not open_id or not access_token:
        return False, "Failed to get token"

    platform = int(platform or 4)
    cfg_local = build_region_cfg(account_region)

    try:
        login = await asyncio.to_thread(
            major_login, "[clan]", open_id, access_token,
            cfg_local, platform, account_region
        )
    except Exception as e:
        return False, f"MajorLogin failed: {e}"

    jwt = login.get("jwt")
    base_url = login.get("game_url") or cfg_local["server_url"]

    payload = decode_jwt_payload(jwt) if jwt else {}
    region_from_jwt = (payload.get("lock_region") or account_region).upper()

    try:
        status, resp = await SendRequestJoinClan(base_url, jwt, clan_id, region_from_jwt)
    except Exception as e:
        return False, f"JoinClan failed: {e}"

    if status == 200:
        track_account_clan(uid, clan_id, account.get("name", ""), account.get("ingame_id", ""))
        return True, "Successfully sent join request"
    return False, f"HTTP {status}"

async def join_clan_interactive():
    print(f"\n  Enter Guild Uid => ", end="")
    try:
        clan_id = input().strip()
    except (EOFError, KeyboardInterrupt):
        return
    if not clan_id or not clan_id.isdigit():
        print(f"  X Guild Uid must be numeric")
        return

    accounts = load_accounts()
    if not accounts:
        print(f"  X No accounts found.")
        return

    tracker = load_clan_tracker()
    accounts_in_clans = tracker.get("accounts", {})
    available = [a for a in accounts if a.get("uid") not in accounts_in_clans]

    if not available:
        print(f"  ! All accounts already in clans.")
        return

    print()
    for acc in available:
        ok_flag, msg = await join_clan_for_account(acc, clan_id)
        if ok_flag:
            print(f"  Joined => {acc.get('name', '?')}")
        else:
            print(f"  X {acc.get('name', '?')} => {msg}")
        await asyncio.sleep(1.0)

def _to_bytes(v):
    if isinstance(v, bytes):
        return v
    if isinstance(v, str):
        try:
            return bytes.fromhex(v)
        except ValueError:
            return v.encode()
    if v is None:
        raise ValueError("cannot convert None")
    return bytes(v)

AUTH_AES_KEY = bytes([0x19, 0x47, 0xB9, 0x74, 0xD9, 0x73, 0xF3, 0x7F,
                      0x42, 0x06, 0x01, 0x38, 0x42, 0x00, 0x10, 0x30])
AUTH_AES_IV = bytes([0x28, 0x7F, 0xCA, 0x7A, 0xF9, 0x67, 0xF3, 0x7A,
                     0x65, 0x02, 0x01, 0x10, 0x40, 0x40, 0x00, 0x30])
AUTH_CMD = 0x65

def _auth_region_byte(region):
    reg = str(region or "IND").upper()
    if reg == "IND":
        return 0x14
    if reg == "BD":
        return 0x19
    if reg == "ME":
        return 0x15
    return 0x15

async def build_auth_datagram(token, account_id, region=REGION):
    payload = token.encode("utf-8") if isinstance(token, str) else token
    p = 16 - (len(payload) % 16)
    data = AES.new(AUTH_AES_KEY, AES.MODE_CBC, AUTH_AES_IV).encrypt(
        payload + bytes([p]) * p)
    out = bytearray()
    out.append(AUTH_CMD & 0xFF)
    out.append(_auth_region_byte(region) & 0xFF)
    out += struct.pack(">Q", int(account_id) & 0xFFFFFFFFFFFFFFFF)
    out += struct.pack(">I", int(time.time()) & 0xFFFFFFFF)
    out += struct.pack(">i", len(data))
    out += data
    return bytes(out)

async def build_auth_packet(account_id, token, server_time, key, iv, region=REGION, typ="OnLine"):
    uid_hex = f"{int(account_id):016x}"
    ts_hex = f"{int(server_time):08x}"
    enc = AES.new(key, AES.MODE_CBC, iv).encrypt(pad(token.encode(), 16)).hex()
    enc_len = f"{len(enc) // 2:08x}"
    reg = str(region).upper()
    if reg == "BD":
        pre_on, pre_chat = "7219", "8119"
    elif reg == "IND":
        pre_on, pre_chat = "7214", "8114"
    else:
        pre_on, pre_chat = "7215", "8115"
    if typ == "OnLine":
        return bytes.fromhex(pre_on + uid_hex + ts_hex + "00000000" + enc_len + enc)
    return bytes.fromhex(pre_chat + uid_hex + ts_hex + enc_len + enc)

async def send_keep_alive(region=REGION):
    reg = str(region).upper()
    return bytes.fromhex("0214" if reg == "IND" else ("0219" if reg == "BD" else "0215"))

def _rbyte(region):
    reg = str(region or "IND").upper()
    return 0x14 if reg == "IND" else (0x19 if reg == "BD" else 0x15)

def _idc_entries(region):
    reg = str(region or REGION).upper()
    return [{1: "IDC1", 2: 75, 3: reg}, {1: "IDC2", 2: 123, 3: reg}]

def _vi(n):
    out = bytearray()
    while True:
        b = n & 0x7F
        n >>= 7
        if n:
            out.append(b | 0x80)
        else:
            out.append(b)
            break
    return bytes(out)

def _one(field, v):
    if isinstance(v, dict):
        body = _pb(v)
        return _vi((field << 3) | 2) + _vi(len(body)) + body
    if isinstance(v, int):
        return _vi(field << 3) + _vi(v)
    if isinstance(v, (str, bytes)):
        b = v.encode() if isinstance(v, str) else v
        return _vi((field << 3) | 2) + _vi(len(b)) + b
    raise TypeError(type(v))

def _pb(fields):
    out = bytearray()
    for f, v in fields.items():
        if isinstance(v, list):
            for it in v:
                out += _one(f, it)
        else:
            out += _one(f, v)
    return bytes(out)

def _br_rbyte(region):
    r = str(region or "BD").upper()
    return 0x19 if r == "BD" else (0x14 if r == "IND" else 0x15)

def _br_frame(ptype, region, proto, key, iv):
    enc = AES.new(key, AES.MODE_CBC, iv).encrypt(pad(proto, 16))
    return bytes([ptype, _br_rbyte(region)]) + len(enc).to_bytes(4, "big") + enc

def _br_idc(reg, pings=(75, 123)):
    return [{1: "IDC1", 2: pings[0], 3: reg},
            {1: "IDC2", 2: pings[1], 3: reg}]

_C_S1 = "0200044B122D3B02010000000000000000000000000000E3172CED00"
_C_14_1 = b"\x32" + bytes([len(_C_S1)]) + _C_S1.encode() + b"\x30\x30" * 3
_C_14_3 = bytes.fromhex(
    "7e585c521207074f5d030c5c545104570455070f0a555a085201095701025b560601545606010f07100802487d5c4043481e07"
    "1f081a1709034c0757787500566b45627e7a6548407565577a700e7708627a047e7e041005447b5d655070547e437c607f7656"
    "5675704e5877525b5a5b515662410a105f5c5a4c1e637f1c7147430b4f6c557778605b67416b50635850500056575e005a7606"
    "057005067e0c15060045455e56447a665a6672694b5046524b057b79427c715560577b575f0a120e4b470e631b536262186b0f"
    "73406359475343795c481d7918564b47790c13054d1d714b5d75451740515f7e586d414e40595a03000e654e0741507a091b08"
    "4c6668777b1c4c676517505d6e7a4c4e7d7c791f5269057f42440207041005004d7e5c5977037d4a631f560255026b7a647e6b"
    "0007015503746353500e1a0048701a0153626506774f18065e0558610457421856007313771b60010b140745554d7f50477d68"
    "770662600646696876026242541c4a49037f74750a1204074f487402135059457f517b415266604a434506064e79004c5a7b4f"
    "700d14044a58454a5a7c5e5f5b764354425e1267735041537d6041180a6d694305"
)
_C_14_7 = bytes.fromhex("1d02474b420204030506171d677c716374687d5f557051565753")
_C_14_11 = b"\x03" + (
    "bbSQ69i8H3F5AdV2KyoVlWj2cgPtsEL3Pi8QcWkc/NJiGxtxXsmeZDDwFPKPbvd56sULGeaD3qha9S6hKIkIb3oXVAAFErlI76uU2p2AqNdJyaucxz1ba5ecHPCBohQR6E5Y1UzpsgpxutURpI8pbqY0tCpeL1bOT+F5UaysgFmTeoIalHxxEYPQx7OVJHElCV5el0vpIs98JSA3nB8FWin6ckz5Fd0sG4n2g0B7OUOvcreqilCT737xI24wPxLdidSr1AJ2MK0/m3ugV1iqzPXhttKyvfmMNVY8DoXBBUcYt3vpK7mgbnietrOqJIbJC3O4ygX6IWl/hkp+ngsjfeOZSornpzFnxM/kkqZgZjVOweXe61FRU6JsGSeTeY63kqA/mbCPfdwodSYJE2hXfVJofxRG1644gFPYRkCPUjJazd2l9WAh9kd86kYbjphbxwz55ciWvZ3sDJR11W96ezyxJPhJPD8FQoQVmno6BP4e7QI1xe+h35bkS1epZq6K6xUP5YtHFvqbhARMNQKUYYzXQWRFMNL1JgAeMJNO0+eCPL57+RXzRKtlgM/rVsIWhNw8Oo9SdP+7wsGrMK+HIOJaF1apAXNRQ9mCqxI="
).encode()

# Original NGGL BR squad-create encoding (fixed 0515 opcode, as in NGGL).





def cs_create_squad_pkt(region, client_version, key, iv):
    reg = str(region or "IND").upper()
    f = {
        1: 1,
        2: {
            2: b"\x01", 3: CS_MODE_ID, 4: SQUAD_PLAYERS - 1, 5: "en",
            8: _br_idc(reg), 9: 6,  # Ranked value observed in official squad capture.
            10: bytes.fromhex("01090a0b12191a202729"),
            11: 1, 13: 1,
            14: {1: _C_14_1, 2: 40, 3: _C_14_3, 4: "w\\Z]", 6: 12, 7: _C_14_7,
                 8: client_version or "2.133.21", 9: 6, 10: 2, 11: _C_14_11},
            19: 329, 21: bytes.fromhex("374f521955"),
            24: [{1: 3, 2: 360}, {1: 4, 2: 391}, {1: 5, 2: 156},
                 {1: 29, 2: 204}, {1: 22, 2: 118}, {1: 14, 2: 139}, {1: 21}],
            30: ("https://dl-ind-production.freefiremobile.com/"
                 "2832022628717E276054_7104117490_107_1767713981_0"),
        },
    }
    return _br_frame(0x05, reg, _pb(f), key, iv)

def br_join_team_pkt(code, region, client_version, key, iv):
    reg = str(region or "IND").upper()
    field9 = {1: _C_14_1, 2: 40, 3: _C_14_3, 4: "w\\Z]", 6: 12, 7: _C_14_7,
              8: client_version or "2.133.21", 9: 6, 10: 2, 11: _C_14_11}
    f = {1: 4, 2: {
        4: bytes.fromhex("01090a0b121619201d2729"),
        5: str(code), 6: 6, 8: 1,
        9: field9,
        11: _br_idc(reg, (99, 136)),
        13: "en", 16: bytes.fromhex("374f521955"),
        20: [{1: 3, 2: 360}, {1: 4, 2: 391}, {1: 5, 2: 156},
             {1: 29, 2: 204}, {1: 22, 2: 118}, {1: 14, 2: 139}, {1: 21}],
        27: {1: 2, 2: 4}}}
    return _br_frame(0x05, reg, _pb(f), key, iv)

def br_start_squad_pkt(uid, region, key, iv):
    reg = str(region or "IND").upper()
    return _br_frame(0x05, reg,
                     _pb({1: 9, 2: {1: int(uid), 7: _br_idc(reg)}}),
                     key, iv)

async def send_op31(group_id, region, key, iv):
    fields = {1: 31, 2: {1: int(group_id)}}
    pkt = f"05{_rbyte(region):02x}"
    return await GeneRaTePk((await CrEaTe_ProTo(fields)).hex(), pkt, key, iv)

async def GeneRaTePk(Pk, N, K, V):
    PkEnc = await EnC_PacKeT(Pk, K, V)
    _ = await DecodE_HeX(int(len(PkEnc) // 2))
    if len(_) == 2:
        HeadEr = N + "000000"
    elif len(_) == 3:
        HeadEr = N + "00000"
    elif len(_) == 4:
        HeadEr = N + "0000"
    elif len(_) == 5:
        HeadEr = N + "000"
    else:
        HeadEr = N + "0000"
    return bytes.fromhex(HeadEr + _ + PkEnc)

async def EnC_PacKeT(HeX, K, V):
    return AES.new(K, AES.MODE_CBC, V).encrypt(pad(bytes.fromhex(HeX), 16)).hex()

async def DecodE_HeX(H):
    R = hex(H)
    F = str(R)[2:]
    if len(F) == 1:
        F = "0" + F
        return F
    else:
        return F

def _decode_frame_payload(payload):
    if not HAS_PARSER:
        return None
    try:
        parsed = Parser().parse(payload.hex())
        decoded = {}
        for r in parsed:
            wt = r.wire_type
            if wt == "length_delimited":
                try:
                    sub = r.data.results
                    nested = {}
                    for sr in sub:
                        if sr.wire_type == "length_delimited":
                            try:
                                inner = sr.data.results
                                nested_inner = {}
                                for ir in inner:
                                    if ir.wire_type == "length_delimited":
                                        nested_inner[str(ir.field)] = {"data": "nested"}
                                    else:
                                        nested_inner[str(ir.field)] = {"data": ir.data}
                                nested[str(sr.field)] = nested_inner
                            except Exception:
                                nested[str(sr.field)] = {"data": str(sr.data)}
                        else:
                            nested[str(sr.field)] = {"data": sr.data}
                    decoded[str(r.field)] = nested
                except Exception:
                    decoded[str(r.field)] = {"data": str(r.data)}
            else:
                decoded[str(r.field)] = {"data": r.data}
        return decoded
    except Exception:
        return None

def _unwrapped_proto_field(container, key):
    if not isinstance(container, dict):
        return None
    value = container.get(str(key), container.get(key))
    while isinstance(value, dict) and "data" in value:
        value = value["data"]
    return value

def _friend_request_target(decoded, own_id=None):
    """Read the incoming UID from the legacy NGGL field-5 social envelope."""
    request = _unwrapped_proto_field(decoded, 5)
    if not isinstance(request, dict):
        return None
    try:
        own = str(int(own_id)) if own_id is not None else ""
    except (TypeError, ValueError, OverflowError):
        own = ""
    for field in (1, 2, 3, 4, 6):
        value = _unwrapped_proto_field(request, field)
        if isinstance(value, bool):
            continue
        if isinstance(value, int):
            value = str(value)
        elif isinstance(value, str):
            value = value.strip()
        else:
            continue
        if value.isdigit() and 6 <= len(value) <= 15 and value != own:
            return value
    return None

async def _confirm_friend_request(target, acct, tag):
    try:
        from friend_request_api import confirm_friend_request
        account_data = {
            "token": acct.get("jwt"),
            "server_url": acct.get("server_url"),
            "release_version": acct.get("release_version"),
            "account_id": acct.get("ingame_id"),
        }
        ok = await confirm_friend_request(target, account_data, tag=tag)
        if ok:
            _log(f"{tag} Friend-request confirmation response received.")
        else:
            _log(f"{tag} Friend-request confirmation was not verified.")
        return bool(ok)
    except asyncio.CancelledError:
        raise
    except Exception as exc:
        _log(f"{tag} Friend-request handler failed: {type(exc).__name__}")
        return False

def _schedule_friend_request_acceptance(ptype, decoded, acct, tag, seen_targets):
    if not AUTO_ACCEPT_FRIEND_REQUESTS or ptype != 0x06:
        return None
    target = _friend_request_target(decoded, acct.get("ingame_id"))
    if not target or target in seen_targets:
        return None
    seen_targets.add(target)
    _log(f"{tag} Incoming friend-request notification; attempting confirmation.")
    task = asyncio.create_task(_confirm_friend_request(target, acct, tag))
    _PENDING_FRIEND_ACCEPT_TASKS.add(task)
    task.add_done_callback(_PENDING_FRIEND_ACCEPT_TASKS.discard)
    return task

def _extract_team_code(decoded, master_id):
    if not isinstance(decoded, dict):
        return None
    candidates = []
    r5 = decoded.get("5")
    if isinstance(r5, dict):
        for k in ("1", "2", "3", "4", "5", "6", "11"):
            v = r5.get(k)
            if isinstance(v, dict):
                v = v.get("data")
            if isinstance(v, (str, int)):
                candidates.append(str(v))
    for k in ("1", "2", "3"):
        v = decoded.get(k)
        if isinstance(v, dict):
            v = v.get("data")
        if isinstance(v, (str, int)):
            candidates.append(str(v))
    for c in candidates:
        if not c or c == str(master_id):
            continue
        if c.isdigit() and len(c) >= 12 and c != str(master_id):
            continue
        return c
    for c in candidates:
        if c and c != str(master_id):
            return c
    return None

def _match_info_from_frame(ptype, cmd, decoded, payload=None):
    is_matchmaking = (ptype == 0x03 and cmd == 5)
    is_reconnect = (ptype == 0x11 and cmd == 3)
    if not (is_matchmaking or is_reconnect):
        return None

    def _extract(d):
        if not isinstance(d, dict):
            return None
        r5 = d.get("5") or d.get(5) or {}
        if not isinstance(r5, dict):
            return None
        ip_port = r5.get("2") or r5.get(2)
        udp_key = r5.get("3") or r5.get(3)
        token = r5.get("4") or r5.get(4)
        mcode = r5.get("42") or r5.get(42)
        if isinstance(ip_port, dict):
            ip_port = ip_port.get("data")
        if isinstance(udp_key, dict):
            udp_key = udp_key.get("data")
        if isinstance(token, dict):
            token = token.get("data")
        if isinstance(mcode, dict):
            mcode = mcode.get("data")
        if (isinstance(ip_port, str) and ":" in ip_port
                and isinstance(udp_key, str)
                and isinstance(token, str)):
            r5_clean = dict(r5)
            r5_clean["2"] = ip_port
            r5_clean["3"] = udp_key
            r5_clean["4"] = token
            # The live OB55 match-found (0300) frame carries only match_id/server/
            # udp_key/JWT as field5 subfields; it does NOT expose the UDP header
            # mask as field 42. Fall back to the reference default mask "03421"
            # so the assignment is usable instead of being discarded.
            r5_clean["42"] = str(mcode) if mcode is not None else "03421"
            return r5_clean
        return None

    result = _extract(decoded)
    if result:
        return result

    if payload is not None:
        try:
            alt = parse_proto(payload)
            alt_norm = {}
            for k, vals in alt.items():
                for kind, v in vals:
                    if kind == "bytes":
                        try:
                            nested = parse_proto(bytes.fromhex(v))
                            alt_norm[str(k)] = {
                                str(nk): [{"data": nv} for _, nv in nv_list]
                                for nk, nv_list in nested.items()
                            }
                            break
                        except Exception:
                            pass
                    else:
                        alt_norm.setdefault(str(k), []).append({"data": v})
            return _extract(alt_norm)
        except Exception:
            pass
    return None

TCP_READY_TIMEOUT = 90.0
TCP_CONNECT_TIMEOUT = 10.0
TCP_STABLE_SECONDS = 1.0

class TcpSquadBarrier:
    def __init__(self, expected_ids):
        self.expected = {int(uid) for uid in expected_ids}
        self.connections = {}
        self.changed = asyncio.Event()
        self.generation = 0

    def register(self, uid, reader, writer):
        self.connections[int(uid)] = (reader, writer)
        self.generation += 1
        self.changed.set()

    def unregister(self, uid, writer):
        item = self.connections.get(int(uid))
        if item and item[1] is writer:
            del self.connections[int(uid)]
            self.generation += 1
            self.changed.set()

    def ready(self):
        for uid in self.expected:
            item = self.connections.get(uid)
            if (item is None or item[1].is_closing() or item[0].at_eof()
                    or getattr(item[0], "_eof", False)):
                return False
        return True

    async def wait_ready(self, timeout=TCP_READY_TIMEOUT, stable=TCP_STABLE_SECONDS):
        loop = asyncio.get_running_loop()
        deadline = loop.time() + timeout
        ready_since = None
        last_generation = self.generation
        while True:
            now = loop.time()
            if last_generation != self.generation:
                ready_since = None
                last_generation = self.generation
            if self.ready():
                if ready_since is None:
                    ready_since = now
                if now - ready_since >= stable:
                    return True
            else:
                ready_since = None
            remaining = deadline - now
            if remaining <= 0:
                return False
            self.changed.clear()
            try:
                await asyncio.wait_for(self.changed.wait(), min(0.25, remaining))
            except asyncio.TimeoutError:
                pass


# NGGL timing helpers. These are timing variations, not proven ban prevention.
SAFE_PLAY_MODE = True
BYPASS_TIMING_JITTER = True
BYPASS_PACKET_JITTER = True
BYPASS_HELLO_DELAY = True
BYPASS_KA_JITTER = True


def bypass_jitter(base, spread=0.35):
    if not (SAFE_PLAY_MODE and BYPASS_TIMING_JITTER): return base
    return max(0.05, base + random.uniform(-spread, spread))


def bypass_packet_jitter(base, spread_ratio=0.35):
    if not (SAFE_PLAY_MODE and BYPASS_PACKET_JITTER): return base
    return max(0.1, base + random.uniform(-base * spread_ratio, base * spread_ratio))


def bypass_hello_delay():
    if not (SAFE_PLAY_MODE and BYPASS_HELLO_DELAY): return 0.0
    return random.uniform(0.05, 0.45)


def bypass_ka_jitter(base=5.0):
    if not (SAFE_PLAY_MODE and BYPASS_KA_JITTER): return base
    return max(3.0, base + random.uniform(-0.8, 1.2))


def bypass_human_reconnect_delay(attempt):
    if not (SAFE_PLAY_MODE and BYPASS_TIMING_JITTER): return min(attempt * 0.5, 2.0)
    return max(0.05, min(attempt * 0.5, 2.0) + random.uniform(-0.4, 0.7))


async def _open_account_tcp(ip, port, auth_online, ka_bytes):
    reader, writer = await asyncio.wait_for(
        asyncio.open_connection(ip, int(port)), timeout=TCP_CONNECT_TIMEOUT)
    try:
        raw_sock = writer.get_extra_info("socket")
        if raw_sock:
            try:
                raw_sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
                raw_sock.setsockopt(socket.SOL_SOCKET, socket.SO_KEEPALIVE, 1)
                raw_sock.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, 131072)
                raw_sock.setsockopt(socket.SOL_SOCKET, socket.SO_SNDBUF, 131072)
            except OSError:
                pass
        # NGGL waits briefly before its TCP auth, then sends keepalive.
        await asyncio.sleep(bypass_hello_delay())
        writer.write(auth_online)
        await asyncio.wait_for(writer.drain(), timeout=TCP_CONNECT_TIMEOUT)
        writer.write(ka_bytes)
        await asyncio.wait_for(writer.drain(), timeout=TCP_CONNECT_TIMEOUT)
        if writer.is_closing() or reader.at_eof() or getattr(reader, "_eof", False):
            raise ConnectionError("TCP closed during startup")
        return reader, writer
    except BaseException:
        writer.close()
        try:
            await writer.wait_closed()
        except Exception:
            pass
        raise


async def _account_tcp_keepalive(writer, ka_bytes):
    try:
        while True:
            await asyncio.sleep(bypass_ka_jitter(5.0))
            writer.write(ka_bytes)
            await writer.drain()
    except asyncio.CancelledError:
        raise
    except Exception:
        writer.close()


async def slave_loop(acct, holder, match_infos, stop_evt):
    tag = acct["tag"]
    region = acct.get("region", REGION)
    ip, port = acct["game_server"].split(":")
    key, iv = acct["key"], acct["iv"]
    ingame_id = int(acct["ingame_id"])
    auth_online = await build_auth_packet(ingame_id, acct["jwt"], acct["ts"], key, iv, region, "OnLine")
    ka_bytes = await send_keep_alive(region)
    remote_version = _PLAY_VERSION
    barrier = holder["tcp_barrier"]
    friend_request_targets = set()
    reconnect_attempts = 0
    while not stop_evt.is_set():
        writer = None
        ka_task = None
        try:
            reader, writer = await _open_account_tcp(ip, port, auth_online, ka_bytes)
            barrier.register(ingame_id, reader, writer)
            reconnect_attempts = 0
            _log(f"Tcp Connected => {acct.get('name', tag)}")
            ka_task = asyncio.create_task(_account_tcp_keepalive(writer, ka_bytes))
            # Keep waiting while this transport is alive; do not let an early
            # member time out while another account is still connecting.
            while not holder["team_code_ready"].is_set() and not stop_evt.is_set():
                if (writer.is_closing() or reader.at_eof()
                        or getattr(reader, "_eof", False) or ka_task.done()):
                    raise ConnectionError("TCP closed before team code")
                try:
                    await asyncio.wait_for(holder["team_code_ready"].wait(), timeout=0.5)
                except asyncio.TimeoutError:
                    pass
            if stop_evt.is_set():
                break
            team_code = holder["team_code"]
            writer.write(br_join_team_pkt(team_code, region, remote_version, key, iv))
            await writer.drain()
            joined = False
            buf = bytearray()
            while not stop_evt.is_set():
                try:
                    chunk = await asyncio.wait_for(reader.read(65536), timeout=1.0)
                except asyncio.TimeoutError:
                    continue
                except Exception:
                    break
                if not chunk:
                    break
                buf.extend(chunk)
                while len(buf) >= 5:
                    ptype = buf[0]
                    plen = int.from_bytes(buf[1:5], "big")
                    if plen > 100_000 or len(buf) < 5 + plen:
                        break
                    payload = bytes(buf[5:5 + plen])
                    del buf[:5 + plen]
                    decoded = _decode_frame_payload(payload)
                    _schedule_friend_request_acceptance(
                        ptype, decoded, acct, tag, friend_request_targets)
                    cmd = None
                    if isinstance(decoded, dict):
                        v = decoded.get("4")
                        if isinstance(v, dict):
                            v = v.get("data")
                        if isinstance(v, int):
                            cmd = v
                    if ptype == 0x05 and plen >= 200 and not joined:
                        joined = True
                        holder["slave_joined"].add(ingame_id)
                        print(f"  Team response observed => {acct.get('name', tag)} (membership inferred)")
                    minfo = _match_info_from_frame(ptype, cmd, decoded, payload)
                    if minfo is not None and tag not in match_infos:
                        match_infos[tag] = minfo
        except asyncio.CancelledError:
            raise
        except Exception as exc:
            if not stop_evt.is_set() and not holder["released"].is_set():
                print(f"  {tag} TCP reconnect: {type(exc).__name__}")
        finally:
            holder["slave_joined"].discard(ingame_id)
            if writer is not None:
                barrier.unregister(ingame_id, writer)
            if ka_task is not None:
                ka_task.cancel()
                await asyncio.gather(ka_task, return_exceptions=True)
            if writer is not None:
                writer.close()
                try:
                    await writer.wait_closed()
                except Exception:
                    pass
        if stop_evt.is_set():
            break
        if holder["released"].is_set():
            # Released: a newer attempt owns this id now. Never reconnect —
            # the handover kick ends this connection for good.
            break
        reconnect_attempts += 1
        await asyncio.sleep(bypass_human_reconnect_delay(reconnect_attempts))

async def master_loop(acct, slave_ids, holder, match_infos, match_mode='CS'):
    match_mode = normalize_match_mode(match_mode)
    tag = acct['tag']
    region = acct.get('region', REGION)
    ip, port = acct['game_server'].split(':')
    key, iv = (acct['key'], acct['iv'])
    jwt = acct['jwt']
    ingame_id = int(acct['ingame_id'])
    ts = acct['ts']
    slave_set = {int(x) for x in slave_ids}
    remote_version = _PLAY_VERSION
    auth_online = await build_auth_packet(ingame_id, jwt, ts, key, iv, region, 'OnLine')
    ka_bytes = await send_keep_alive(region)
    barrier = holder['tcp_barrier']
    writer = None
    ka_task = None
    start_task = None
    deadline = asyncio.get_running_loop().time() + TCP_READY_TIMEOUT
    reconnect_attempts = 0
    while writer is None and asyncio.get_running_loop().time() < deadline:
        try:
            reader, writer = await _open_account_tcp(ip, port, auth_online, ka_bytes)
        except asyncio.CancelledError:
            raise
        except Exception as exc:
            print(f'  {tag} TCP reconnect: {type(exc).__name__}')
            reconnect_attempts += 1
            await asyncio.sleep(bypass_human_reconnect_delay(reconnect_attempts))
    if writer is None:
        print('  Leader TCP connection failed; team not created.')
        return
    barrier.register(ingame_id, reader, writer)
    _log(f"Tcp Connected => {acct.get('name', tag)}")
    ka_task = asyncio.create_task(_account_tcp_keepalive(writer, ka_bytes))
    try:
        remaining = max(0.0, deadline - asyncio.get_running_loop().time())
        print(f'  Waiting for all {len(barrier.expected)} TCP connections...')
        if not await barrier.wait_ready(timeout=remaining):
            print('  TCP connection barrier timed out; team not created.')
            raise TimeoutError('TCP barrier timeout')
        if not barrier.ready():
            print('  A TCP connection dropped; team not created.')
            raise ConnectionError('TCP barrier lost')
        mode_label = 'CS RANK'
        print(f'  All TCP connections ready; creating {mode_label} team.')
        c = cs_create_squad_pkt(region, remote_version, key, iv)
        writer.write(c)
        await writer.drain()
        print('  Team create packet sent')
    except BaseException:
        barrier.unregister(ingame_id, writer)
        ka_task.cancel()
        await asyncio.gather(ka_task, return_exceptions=True)
        writer.close()
        try:
            await writer.wait_closed()
        except Exception:
            pass
        raise
    else:
        if not barrier.ready():
            print('  A TCP connection dropped during team creation; stopping.')
            barrier.unregister(ingame_id, writer)
            ka_task.cancel()
            await asyncio.gather(ka_task, return_exceptions=True)
            writer.close()
            try:
                await writer.wait_closed()
            except Exception:
                pass
            return
    created = False
    op31_sent = False
    buf = bytearray()
    friend_request_targets = set()

    async def start_watcher():
        try:
            await asyncio.wait_for(holder['team_code_ready'].wait(), 25)
        except asyncio.TimeoutError:
            print('  Team code not received; retrying team creation in 5 seconds.')
            holder['team_failed'].set()
            return
        t0 = time.time()
        while time.time() - t0 < 25:
            if holder['slave_joined'] >= slave_set:
                break
            await asyncio.sleep(0.4)
        if not holder['slave_joined'] >= slave_set:
            print('  Team responses incomplete; not starting a match. Retrying team creation in 5 seconds.')
            holder['team_failed'].set()
            return
        await asyncio.sleep(SETTLE_AFTER_ALL_JOIN)
        if not barrier.ready() or not holder['slave_joined'] >= slave_set:
            print('  TCP or team response lost; retrying team creation in 5 seconds.')
            holder['team_failed'].set()
            return
        print(f'  Starting Match...')
        holder['search_started_at'] = time.monotonic()
        s = br_start_squad_pkt(ingame_id, region, key, iv)
        try:
            writer.write(s)
            await writer.drain()
        except Exception:
            return
    start_task = asyncio.create_task(start_watcher())
    try:
        while True:
            try:
                chunk = await asyncio.wait_for(reader.read(65536), timeout=30)
            except asyncio.TimeoutError:
                continue
            except Exception:
                break
            if not chunk:
                break
            buf.extend(chunk)
            while len(buf) >= 5:
                ptype = buf[0]
                plen = int.from_bytes(buf[1:5], 'big')
                if plen > 100000 or len(buf) < 5 + plen:
                    break
                payload = bytes(buf[5:5 + plen])
                del buf[:5 + plen]
                decoded = _decode_frame_payload(payload)
                _schedule_friend_request_acceptance(ptype, decoded, acct, tag, friend_request_targets)
                cmd = None
                if isinstance(decoded, dict):
                    v = decoded.get('4')
                    if isinstance(v, dict):
                        v = v.get('data')
                    if isinstance(v, int):
                        cmd = v
                if ptype == 5 and isinstance(decoded, dict):
                    data = decoded.get('5', {})
                    if cmd == 1 and (not created) and (plen >= 100):
                        gid = None
                        if isinstance(data, dict):
                            g = data.get('1')
                            if isinstance(g, dict):
                                g = g.get('data')
                            if isinstance(g, int):
                                gid = g
                        if gid is None:
                            gid = ingame_id
                        created = True
                        holder['group_id'] = gid
                    elif cmd == 32 and (not holder['team_code']):
                        tc_val = _extract_team_code(decoded, ingame_id)
                        if tc_val:
                            holder['team_code'] = tc_val
                            holder['team_code_ready'].set()
                            print(f'  Teamcode => {tc_val}')
                    if created and (not op31_sent) and holder['group_id']:
                        op31_sent = True
                        try:
                            p31 = await send_op31(holder['group_id'], region, key, iv)
                            writer.write(p31)
                            await writer.drain()
                        except Exception:
                            pass
                    if cmd == 10:
                        print(f'  Match Started')
                minfo = _match_info_from_frame(ptype, cmd, decoded, payload)
                if minfo is not None and tag not in match_infos:
                    match_infos[tag] = minfo
    finally:
        start_task.cancel()
        try:
            await start_task
        except asyncio.CancelledError:
            pass
        barrier.unregister(ingame_id, writer)
        ka_task.cancel()
        await asyncio.gather(ka_task, return_exceptions=True)
        writer.close()
        try:
            await writer.wait_closed()
        except Exception:
            pass

async def _try_login_with_region(rec, account_region, tag):
    uid = rec.get("uid")
    password = rec.get("pass") or rec.get("password")
    open_id = rec.get("open_id")
    access_token = rec.get("access_token")
    platform = rec.get("platform")

    if not open_id or not access_token:
        open_id, access_token, platform = await get_guest_token(uid, password)
        rec["open_id"] = open_id
        rec["access_token"] = access_token
        rec["platform"] = platform
    platform = int(platform or 4)

    cfg_local = build_region_cfg(account_region)

    login = None
    last_err = None
    for attempt in range(1, 5):
        try:
            login = await asyncio.to_thread(major_login, tag, open_id,
                                            access_token, cfg_local, platform, account_region)
            break
        except Exception as e:
            last_err = e
            await asyncio.sleep(min(2.0 * attempt, 10.0))
    if login is None:
        raise RuntimeError(f"{tag} major_login gave up: {last_err}")

    payload = decode_jwt_payload(login["jwt"]) if login.get("jwt") else {}
    lock_reg = (payload.get("lock_region") or "").upper()

    if lock_reg and lock_reg != account_region:
        account_region = lock_reg
        cfg_local = build_region_cfg(lock_reg)
        login = await asyncio.to_thread(major_login, tag, open_id,
                                        access_token, cfg_local, platform, lock_reg)

    ld = await asyncio.to_thread(get_login_data, tag, open_id, access_token,
                                 cfg_local, platform, login["jwt"])
    return {
        "tag": tag, "uid": uid, "ingame_id": login["account_id"],
        "open_id": open_id, "access_token": access_token, "jwt": login["jwt"],
        "key": _to_bytes(login.get("aes_key") or b""),
        "iv": _to_bytes(login.get("aes_iv") or b""),
        "ts": login.get("server_time", 0),
        "game_server": ld["game_server"], "chat_server": ld["chat_server"],
        "server_url": login.get("game_url"), "name": rec.get("name", "?"),
        "cfg": cfg_local,
        "region": account_region,
    }

async def login_account(rec, cfg, tag):
    account_region = (rec.get("region") or REGION).upper()
    attempts = [account_region]
    for fallback in ("IND", "BD", "ME", "SG", "ID", "TH", "VN", "PK"):
        if fallback not in attempts:
            attempts.append(fallback)
    last_err = None
    for reg in attempts:
        try:
            acct = await _try_login_with_region(rec, reg, tag)
            if reg != account_region:
                rec["region"] = reg
            return acct
        except Exception as e:
            last_err = e
            if "implausible result" in str(e) or "HTTP" in str(e):
                rec["open_id"] = None
                rec["access_token"] = None
                rec["platform"] = None
                continue
            raise
    raise RuntimeError(f"{tag} login failed for all regions: {last_err}")

async def get_guest_token(uid, password, max_retries=6):
    url = "https://100067.connect.garena.com/oauth/guest/token/grant"
    versions = ['4.0.18P6', '4.0.19P7', '4.0.20P1', '4.1.0P3', '4.1.5P2', '4.2.1P8',
                '4.2.3P1', '5.0.1B2', '5.0.2P4', '5.1.0P1', '5.2.0B1', '5.2.5P3',
                '5.3.0B1', '5.3.2P2', '5.4.0P1', '5.4.3B2', '5.5.0P1', '5.5.2P3']
    models = ['SM-A125F', 'SM-A225F', 'SM-A325M', 'SM-A515F', 'SM-A725F', 'SM-M215F', 'SM-M325FV',
              'Redmi 9A', 'Redmi 9C', 'POCO M3', 'POCO M4 Pro', 'RMX2185', 'RMX3085',
              'moto g(9) play', 'CPH2239', 'V2027', 'OnePlus Nord', 'ASUS_Z01QD']
    android_versions = ['9', '10', '11', '12', '13', '14']
    languages = ['en-US', 'es-MX', 'pt-BR', 'id-ID', 'ru-RU', 'hi-IN']
    countries = ['USA', 'MEX', 'BRA', 'IDN', 'RUS', 'IND']
    ua = (f"GarenaMSDK/{random.choice(versions)}({random.choice(models)};"
          f"Android {random.choice(android_versions)};"
          f"{random.choice(languages)};{random.choice(countries)};)")
    headers = {
        "Host": "100067.connect.garena.com",
        "User-Agent": ua,
        "Content-Type": "application/x-www-form-urlencoded",
        "Accept-Encoding": "gzip, deflate, br",
        "Connection": "close",
    }
    data = {
        "uid": _normalize_uid(uid), "password": password,
        "response_type": "token", "client_type": "2",
        "client_secret": SECRET, "client_id": "100067",
    }
    last_err = None
    for attempt in range(1, max_retries + 1):
        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(url, headers=headers, data=data) as r:
                    if r.status != 200:
                        last_err = f"HTTP {r.status}"
                        await asyncio.sleep(min(2.0 * attempt, 10.0))
                        continue
                    j = await r.json()
                    oid = j.get("open_id")
                    tok = j.get("access_token")
                    plat = j.get("platform", 4)
                    if oid and tok:
                        return oid, tok, int(plat or 4)
                    last_err = f"missing fields: {j}"
        except Exception as e:
            last_err = str(e)
        await asyncio.sleep(min(2.0 * attempt, 10.0))
    raise RuntimeError(f"guest token grant failed: {last_err}")

# Wait for every local CS worker and TCP cleanup before returning.
MATCH_ASSIGNMENT_TIMEOUT = 180.0
# Restart the match find when a full assignment does not arrive this long
# after the search request was sent.
NO_ASSIGNMENT_RESTART_SECONDS = 5.0
MATCH_RETRY_DELAY = 5.0
REQUEUE_MIN_DELAY = 1.0  # Existing CS delay range.
REQUEUE_MAX_DELAY = 15.0

def next_requeue_delay(rng=random, match_mode="CS"):
    normalize_match_mode(match_mode)
    return rng.uniform(REQUEUE_MIN_DELAY, REQUEUE_MAX_DELAY)

def squad_completion_result(expected_tags, reasons, evidence):
    expected = set(expected_tags)
    if not expected or set(reasons) != expected:
        return "unconfirmed"
    if all(reasons[t] == "match_end_103" for t in expected):
        return "confirmed_103"
    allowed = {"match_end_103", "nggl_death_or_end_107", "udp_disconnect", "udp_inactive",
               "superseded"}
    if any(reasons[t] not in allowed for t in expected):
        return "unconfirmed"
    # Distinguish a locally observed match from a failed startup. Either way
    # a failed attempt may be retried, but it must not count as a played round.
    if not all(evidence.get(t, {}).get("seen_match_state") for t in expected
               if reasons[t] not in ("match_end_103", "nggl_death_or_end_107", "superseded")):
        return "unconfirmed"
    return "local_sessions_ended_unconfirmed"


# Exactly one live Homer child per account: the child that joined the CURRENT
# CS match. Older children (previous matches) are terminated on re-spawn so
# Homer sends can only ever flow into a CS match that this account just joined.
_active_cs_homer_procs = {}
# Children retired early by the registry (superseded by a newer CS match);
# their attempts count as played rounds, not failures.
_superseded_homer_procs = set()


async def run_homeruse_cs_session(account, assignment, done):
    """Run each original homeruse session in its own isolated child process."""
    def field(key, default=None):
        value = assignment.get(str(key), assignment.get(key, default))
        return value.get('data', default) if isinstance(value, dict) else value
    payload = {
        'tag': account['tag'], 'account_id': account['ingame_id'],
        'server_ip_port': field(2), 'udp_key': field(3), 'join_token': field(4),
        'match_code': str(field(42)), 'match_id': field(1, 0) or 0,
        'game_mode': assignment_mode(field(7), CS_MODE_ID),
        'map_id': field(6, 1) or 1, 'match_mode': field(8, 6) or 6,
        'sleep_ms': field(5, 0) or 0, 'region': account['region'],
        'client_version': _PLAY_VERSION,
        'release_version': account.get('release_version', ''),
        'server_url': account.get('server_url', ''),
        'access_token': account.get('access_token', ''),
    }
    aid = int(account['ingame_id'])
    stale = _active_cs_homer_procs.pop(aid, None)
    if stale is not None and stale.returncode is None:
        # Homer may only flow from the child that joined the CURRENT CS match:
        # retire any older homer child gracefully (SIGINT first) so its session
        # closes cleanly and the server keeps matchmaking at full pace.
        _superseded_homer_procs.add(stale)
        try:
            stale.send_signal(signal.SIGINT)
        except ProcessLookupError:
            pass
        def _escalate(proc=stale):
            if proc.returncode is None:
                try:
                    proc.terminate()
                except ProcessLookupError:
                    pass
        asyncio.get_running_loop().call_later(3.0, _escalate)
    from pathlib import Path
    worker = Path(__file__).resolve().parent / 'homer_player' / 'homer_worker.py'
    if not worker.exists():
        # homer_worker.py not present — log and mark session as unconfirmed gracefully
        print(f"  [HOMERUSE] {account.get('tag','?')} homer_worker.py not found; skipping Homer UDP session")
        done.setdefault('reasons', {})[account.get('tag', '?')] = 'reference_session_unconfirmed'
        done.setdefault('end_evidence', {})[account.get('tag', '?')] = {'seen_match_state': False}
        return
    proc = await asyncio.create_subprocess_exec(sys.executable, '-u', str(worker),
              cwd=str(worker.parent), stdin=asyncio.subprocess.PIPE)
    _active_cs_homer_procs[aid] = proc
    try:
        proc.stdin.write((json.dumps(payload) + '\n').encode())
        await proc.stdin.drain()
        proc.stdin.close()
        await proc.stdin.wait_closed()
        try:
            code = await asyncio.wait_for(proc.wait(), timeout=3000.0)
        except asyncio.TimeoutError:
            code = None
            print(f"  [HOMERUSE] {account['tag']} safety timeout; match end unconfirmed")
        if proc in _superseded_homer_procs:
            _superseded_homer_procs.discard(proc)
            reason = 'superseded'
        else:
            reason = 'match_end_103' if code == 0 else 'reference_session_unconfirmed'
        done.setdefault('reasons', {})[account['tag']] = reason
        done.setdefault('end_evidence', {})[account['tag']] = {'seen_match_state': code == 0}
    finally:
        if proc.returncode is None:
            try: proc.terminate()
            except ProcessLookupError: pass
            try: await asyncio.wait_for(proc.wait(), 5)
            except asyncio.TimeoutError:
                try: proc.kill()
                except ProcessLookupError: pass
                await proc.wait()
        if _active_cs_homer_procs.get(aid) is proc:
            del _active_cs_homer_procs[aid]
        _superseded_homer_procs.discard(proc)


def _retrieve_exception(task):
    if not task.cancelled():
        task.exception()


_online_holders = set()


def _hold_online(tasks):
    """Keep released connections alive as online holders until kicked or dropped."""
    for task in tasks:
        if not task.done():
            _online_holders.add(task)
            task.add_done_callback(_online_holders.discard)
            task.add_done_callback(_retrieve_exception)


async def drop_online_holders():
    """Close every lingering holder connection: all bots go offline."""
    tasks = [t for t in _online_holders if not t.done()]
    _online_holders.clear()
    for task in tasks:
        task.cancel()
    if tasks:
        await asyncio.gather(*tasks, return_exceptions=True)


async def run_one_squad(batch, region_hint=None, match_mode='CS', *,
                        preauthenticated=False, on_started=None):
    # Only the stdin-bridged worker supplies True: its login adapter just copies
    # records that the frontend already authenticated. Direct engine callers
    # retain the old 1.5-second spacing between actual login attempts.
    if type(preauthenticated) is not bool:
        raise TypeError('preauthenticated must be a boolean')
    if not batch:
        return
    try:
        match_mode = normalize_match_mode(match_mode)
    except ValueError as exc:
        print(f'  Invalid match mode: {exc}')
        return False
    expected_game_mode = CS_MODE_ID
    expected_map_id = CS_MAP_ID
    if region_hint:
        cfg = build_region_cfg(region_hint)
    else:
        cfg = build_region_cfg(batch[0].get('region', REGION))
    logged_in = []
    for i, rec in enumerate(batch):
        tag = '[M]' if i == 0 else f'[S{i}]'
        try:
            acct = await login_account(rec, cfg, tag)
            acct['tag'] = tag
            logged_in.append(acct)
        except Exception as exc:
            print(f'  {tag} login failed: {type(exc).__name__}')
        if not preauthenticated:
            await asyncio.sleep(1.5)
    if len(logged_in) != len(batch) or len(logged_in) < 2:
        print('  Not all squad accounts logged in; stopping.')
        return False
    master = logged_in[0]
    slaves = logged_in[1:]
    slave_ids = [int(s['ingame_id']) for s in slaves]
    squad_ids = [int(a['ingame_id']) for a in logged_in]
    print(f"  Team Leader => {master.get('name', '?')}")
    holder = {'group_id': None, 'team_code': None, 'team_code_ready': asyncio.Event(), 'team_failed': asyncio.Event(), 'released': asyncio.Event(), 'slave_joined': set(), 'master_id': None, 'tcp_barrier': TcpSquadBarrier(squad_ids)}
    match_infos = {}
    slave_stop = asyncio.Event()
    slave_tasks = [asyncio.create_task(slave_loop(s, holder, match_infos, slave_stop)) for s in slaves]
    master_task = asyncio.create_task(master_loop(master, slave_ids, holder, match_infos, match_mode=match_mode))
    expected_tags = [a['tag'] for a in logged_in]
    deadline = time.monotonic() + MATCH_ASSIGNMENT_TIMEOUT
    try:
        while time.monotonic() < deadline:
            if holder['team_failed'].is_set():
                break
            if all((t in match_infos for t in expected_tags)):
                break
            search_started = holder.get('search_started_at')
            if (search_started is not None
                    and time.monotonic() - search_started >= NO_ASSIGNMENT_RESTART_SECONDS):
                print(f'  No match assignment within {NO_ASSIGNMENT_RESTART_SECONDS:g}s of match find; restarting the match find.')
                break
            if master_task.done():
                try:
                    master_task.result()
                except asyncio.CancelledError:
                    pass
                except Exception as exc:
                    print(f'  Leader connection/team error: {type(exc).__name__}: {exc}')
                break
            await asyncio.sleep(0.5)
    except asyncio.CancelledError:
        slave_stop.set()
        for task in slave_tasks + [master_task]:
            task.cancel()
        await asyncio.gather(*slave_tasks + [master_task], return_exceptions=True)
        raise
    missing = [t for t in expected_tags if t not in match_infos]
    if missing:
        # Keep these connections alive as online placeholders: the next
        # attempt's login takes over by kicking them, so ids never go offline
        # and released loops never reconnect into the new attempt.
        holder['released'].set()
        _hold_online(slave_tasks + [master_task])
        print(f"  Missing match assignments for: {', '.join(missing)}; stopping.")
        return False
    squad_done = {'event': asyncio.Event(), 'count': 0, 'total': len(logged_in), 'started_at': time.time()}
    udp_tasks = []
    tcp_tasks = slave_tasks + [master_task]
    # Every attempt registers its connections as potential online holders; a
    # released attempt keeps them alive until kicked or batch-end drop.
    _hold_online(tcp_tasks)
    result = False
    try:

        def _u(v):
            return v.get('data') if isinstance(v, dict) else v
        assignments = [match_infos[a['tag']] for a in logged_in]
        endpoints = {_u(r['2']) for r in assignments}
        ids = {str(_u(r.get('1'))) for r in assignments if _u(r.get('1')) not in (None, '', 0)}
        if len(endpoints) != 1 or len(ids) > 1:
            print('  Squad assignments disagree; stopping without joining.')
            holder['released'].set()
            return False
        modes = [_u(r.get('7')) for r in assignments]
        resolved_modes = [assignment_mode(value, expected_game_mode) for value in modes]
        if any((value != expected_game_mode for value in resolved_modes)):
            print(f'  Assignment does not match selected {match_mode}; refusing UDP join.')
            return False
        if any((value in (None, '', 0, '0') for value in modes)):
            print(f'  Assignment mode missing; defaulting to {match_mode} mode {expected_game_mode}.')
        differing = [a['tag'] for a, r in zip(logged_in, assignments) if str(_u(r.get('8')) or '') not in ('6', '')]
        if differing:
            print(f'  Ranked type field differs from 6 for {differing}; forcing CS RANK join (ranked type 6).')
        for a, r5 in zip(logged_in, assignments):
            server_ip_port = _u(r5['2'])
            udp_key = _u(r5['3'])
            join_token = _u(r5['4'])
            match_code = str(_u(r5['42']))
            real_match_id = _u(r5.get('1')) or 0
            real_map_id = _u(r5.get('6')) or expected_map_id
            real_game_mode = assignment_mode(_u(r5.get('7')), expected_game_mode)
            real_match_mode = _u(r5.get('8')) or 1
            real_sleep_ms = _u(r5.get('5')) or 0
            print(f"  {a['tag']} assignment: mode={real_game_mode} match_mode={real_match_mode} map={real_map_id}")
            udp_tasks.append(asyncio.create_task(run_homeruse_cs_session(a, r5, squad_done)))
        print('  Match Post')
        if on_started is not None:
            # Keep ids online forever: hold every TCP connection (keepalives
            # and team membership stay alive) instead of closing it. The next
            # attempt's login takes over by kicking these; released loops never
            # reconnect, so the handover cannot fight the new match's
            # connections. Movement/Homer UDP sessions are untouched.
            holder['released'].set()
            on_started()
        # Shield the sessions from an enclosing cancellation. The cleanup below
        # cancels only sessions that are not already closing.
        session_results = await asyncio.shield(
            asyncio.gather(*udp_tasks, return_exceptions=True))
        reasons = squad_done.get('reasons', {})
        if any((isinstance(x, BaseException) for x in session_results)):
            print(f'  One or more UDP sessions failed; retry required: {reasons}')
            return False
        outcome = squad_completion_result(expected_tags, reasons, squad_done.get('end_evidence', {}))
        result = outcome != 'unconfirmed'
        if outcome == 'local_sessions_ended_unconfirmed':
            print('  All local sessions ended. Server match end is NOT confirmed; next round is allowed by the selected retry policy.')
        elif not result:
            print(f'  Match start/end unconfirmed: {reasons}; attempt will not count as a completed round.')
        else:
            print('  Match end indicated by cmd 103 for every account.')
        return result
    except asyncio.CancelledError:
        raise
    except Exception as exc:
        print(f'  Squad run error: {type(exc).__name__}: {exc}')
        return False
    finally:
        for task in udp_tasks:
            if not task.done():
                task.cancel()
        await asyncio.gather(*udp_tasks, return_exceptions=True)
        if not holder['released'].is_set():
            slave_stop.set()
            for task in tcp_tasks:
                task.cancel()
            await asyncio.gather(*tcp_tasks, return_exceptions=True)
        # Released connections linger as online holders until the next
        # attempt's login kicks them or the process exits.

async def run_squad_game(accounts, region_hint=None, retry_failures=False, match_mode='CS'):
    match_mode = normalize_match_mode(match_mode)
    try:
        with open(UDP_LOG_FILE, 'w', encoding='utf-8') as f:
            f.write(f'# {datetime.now().isoformat()}\n')
    except Exception:
        pass
    if not accounts:
        return False
    batches = [accounts[i:i + SQUAD_PLAYERS] for i in range(0, len(accounts), SQUAD_PLAYERS)]
    if any((len(batch) < 2 for batch in batches)):
        print('  Each squad needs at least two accounts; cannot start a one-account batch.')
        return False
    for batch_index, batch in enumerate(batches):
        if batch_index:
            delay = next_requeue_delay(match_mode=match_mode)
            print(f'  Waiting {delay:.1f} seconds after the previous squad sessions closed.')
            await asyncio.sleep(delay)
        attempt = 0
        while True:
            attempt += 1
            try:
                if await run_one_squad(batch, region_hint=region_hint, match_mode=match_mode):
                    break
            except asyncio.CancelledError:
                raise
            except Exception as exc:
                print(f'  Squad attempt failed: {type(exc).__name__}')
            if not retry_failures:
                return False
            print(f'  Match attempt {attempt} failed or was unconfirmed; retrying the same squad in {MATCH_RETRY_DELAY:g} seconds. Server-side match state may be unknown.')
            await asyncio.sleep(MATCH_RETRY_DELAY)
    return True

async def start_match_interactive():
    match_mode = 'CS'
    accounts = load_accounts()
    if len(accounts) < 2:
        print(f'  X Need at least 2 accounts (found {len(accounts)})')
        return
    while True:
        try:
            raw = input('  How many matches to run? (1-10000): ').strip()
            match_limit = int(raw)
            if 1 <= match_limit <= 10000:
                break
            print('  ! Enter a number between 1 and 10000')
        except ValueError:
            print('  ! Enter a valid whole number')
        except (EOFError, KeyboardInterrupt):
            print('  Match automation cancelled')
            return
    print(f'  Auto Match enabled: {match_limit} rounds. Press Ctrl+C to stop.')
    print('  WARNING: disconnects/retries do not prove server match completion; IDs may overlap or go offline.')
    for round_no in range(1, match_limit + 1):
        print(f'\n  ===== Match {round_no}/{match_limit} =====')
        try:
            completed = await run_squad_game(accounts, retry_failures=True, match_mode=match_mode)
        except asyncio.CancelledError:
            raise
        except Exception as exc:
            print(f'  ! Match {round_no} error: {exc}')
            completed = False
        if not completed:
            print('  Automatic matches stopped: the squad could not be run.')
            return
        if round_no < match_limit:
            delay = next_requeue_delay()
            print(f'  Next match starting {delay:.1f} seconds after local sessions closed...')
            await asyncio.sleep(delay)
    print(f'  Auto Match finished: {match_limit} rounds attempted.')

def main_menu():
    while True:
        print()
        print("                Anurag Glory")
        print()
        print("  1. Gen Accounts")
        print("  2. Join Guild")
        print("  3. Start Match")
        print()
        try:
            choice = input("  > ").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if choice == "1":
            try:
                generate_accounts_interactive()
            except Exception as e:
                print(f"  X {e}")
        elif choice == "2":
            try:
                asyncio.run(join_clan_interactive())
            except Exception as e:
                print(f"  X {e}")
        elif choice == "3":
            try:
                asyncio.run(start_match_interactive())
            except Exception as e:
                print(f"  X {e}")
        else:
            print(f"  ! Invalid choice")
        print()
        try:
            input("  Press Enter to continue...")
        except (EOFError, KeyboardInterrupt):
            break

if __name__ == "__main__":
    try:
        main_menu()
    except KeyboardInterrupt:
        print("\n  interrupted")