# RG RIFAT — Free Fire Item Library
# Run: pip install -r requirements.txt && python main.py
import os, json, secrets, hashlib, hmac, time
from functools import wraps
from flask import Flask, request, redirect, url_for, session, jsonify, render_template_string, abort, flash

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_FILE = os.path.join(BASE_DIR, 'freefire_items.json')
SETTINGS_FILE = os.path.join(BASE_DIR, 'settings.json')
DEFAULT_SETTINGS = {'cols': 5, 'ob_first': 26, 'ob_last': 55}
COL_CHOICES = [4, 5, 6, 8, 10, 12]

def load_settings():
    st = dict(DEFAULT_SETTINGS)
    try:
        with open(SETTINGS_FILE, 'r', encoding='utf-8') as f: raw = json.load(f)
        for k in st:
            if isinstance(raw.get(k), int): st[k] = raw[k]
    except Exception:
        pass
    st['ob_first'] = min(max(st['ob_first'], 1), 99)
    st['ob_last'] = min(max(st['ob_last'], st['ob_first']), 99)
    if st['cols'] not in COL_CHOICES: st['cols'] = 5
    return st

def save_settings(st):
    tmp = SETTINGS_FILE + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f: json.dump(st, f, indent=2)
    os.replace(tmp, SETTINGS_FILE)

# ---- Admin password: stored ONLY as a salted hash (no plain text anywhere, never sent to the browser/HTML) ----
# To use a different password: set env var ADMIN_PASSWORD, or run:  python main.py --hash "new-password"
_PW_SALT = bytes.fromhex('3804a933f541a17313d4a301c5bce286')
_PW_HASH = '1c1332e7df67235b649fddc281ae13a61caf3de814d22da1b888e4dc2afde1b5'

def check_password(pw):
    env = os.environ.get('ADMIN_PASSWORD')
    if env:
        return hmac.compare_digest(pw.encode(), env.encode())
    h = hashlib.pbkdf2_hmac('sha256', pw.encode(), _PW_SALT, 200000).hex()
    return hmac.compare_digest(h, _PW_HASH)

def get_secret_key():
    k = os.environ.get('SECRET_KEY')
    if k: return k
    p = os.path.join(BASE_DIR, '.secret_key')
    try:
        if os.path.exists(p):
            return open(p).read().strip()
        k = secrets.token_hex(32)
        with open(p, 'w') as f: f.write(k)
        return k
    except OSError:
        return secrets.token_hex(32)

app = Flask(__name__)
app.secret_key = get_secret_key()
app.config.update(SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE='Strict', SESSION_COOKIE_SECURE=os.environ.get('HTTPS') == '1', PERMANENT_SESSION_LIFETIME=3600, MAX_CONTENT_LENGTH=64*1024*1024)

PAGE = r'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover"><meta name="theme-color" content="#ffb800"><title>Free Fire Items Library • RG RIFAT 07</title><link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin><link href="https://fonts.googleapis.com/css2?family=IM+Fell+English:ital@0;1&display=swap" rel="stylesheet">
<style>
:root{--g:#ffb800;--bg:#000;--line:#3a3a3a;--mut:#8b8b8b;--cols:5;--serif:"IM Fell English","Cormorant Garamond",Georgia,"Times New Roman",serif}
*{box-sizing:border-box;-webkit-tap-highlight-color:transparent}
body{margin:0;background:var(--bg);color:#f2f2f2;font-family:system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;min-height:100vh}
body:before{content:"";position:fixed;inset:0;pointer-events:none;background:radial-gradient(ellipse at 50% -10%,#ffb80026,transparent 45%)}
.wrap{position:relative;max-width:1280px;margin:auto;padding:16px 10px 110px}
h1{margin:6px 0 14px;text-align:center;font-size:clamp(18px,4.4vw,30px);font-style:italic;font-weight:900;letter-spacing:2px;text-transform:uppercase;text-shadow:0 0 22px #ffb80055}
h1 b{color:var(--g)}
.search{position:relative;max-width:520px;margin:0 auto 10px}
.search input{width:100%;height:44px;border-radius:14px;border:1px solid var(--line);background:#0c0c0c;color:#fff;padding:0 44px 0 14px;font-size:14px;outline:none;transition:.2s}
.search input:focus{border-color:var(--g);box-shadow:0 0 0 3px #ffb80022}
.search svg{position:absolute;right:13px;top:12px;width:20px;height:20px;stroke:#bbb;fill:none;stroke-width:2}
.filters{display:grid;grid-template-columns:repeat(3,1fr);gap:8px;max-width:520px;margin:0 auto}
select{width:100%;height:40px;border-radius:12px;border:1px solid var(--line);background:#0c0c0c;color:#eee;padding:0 8px;font-size:12px;outline:none;text-overflow:ellipsis}
select:focus{border-color:var(--g)}
.meta{display:flex;justify-content:space-between;align-items:center;max-width:520px;margin:10px auto 12px;font-size:11px;color:var(--mut)}
.meta button{background:none;border:0;color:var(--g);font-weight:700;font-size:11px;cursor:pointer}
.grid{display:grid;grid-template-columns:repeat(var(--cols),minmax(0,1fr));gap:8px}
.t{position:relative;aspect-ratio:1;border-radius:12px;border:1px solid #4a4a4a;padding:0;cursor:pointer;overflow:hidden;color:#fff;
 background:repeating-linear-gradient(115deg,transparent 0 9px,#ffffff0c 9px 12px),radial-gradient(circle at 50% 35%,var(--a),var(--b) 82%);transition:transform .08s ease-out,border-color .08s;content-visibility:auto;contain-intrinsic-size:70px}
.t:active{transform:scale(.94);border-color:var(--bar)}
.t:after{content:"";position:absolute;left:0;right:0;bottom:0;height:4px;background:var(--bar)}
.t img{position:absolute;inset:0;width:100%;height:100%;object-fit:contain;padding:2px 2px 5px;image-rendering:auto;image-rendering:crisp-edges;image-rendering:-webkit-optimize-contrast;transform:translateZ(0);backface-visibility:hidden;will-change:transform}
.t i{position:absolute;inset:0;display:grid;place-items:center;font-style:normal;font-size:clamp(14px,4vw,26px);opacity:.35}
.sk{background:#141414;border-color:#222}
.sk:after,.sk i{display:none}
@keyframes sh{to{background-position:-100% 0}}@keyframes in{from{opacity:0;transform:scale(.92)}}
.r-WHITE{--a:#0d4753;--b:#03131a;--bar:#1fd4e8}.r-GREEN{--a:#0d5a26;--b:#02150a;--bar:#2fe05c}.r-BLUE{--a:#0d3a85;--b:#020b20;--bar:#2d8cff}
.r-PURPLE{--a:#560b82;--b:#13011f;--bar:#d41cff}.r-PURPLE_PLUS{--a:#7a0d9e;--b:#200230;--bar:#ff2bd6}
.r-ORANGE{--a:#5a4505;--b:#130e00;--bar:#ffb000}.r-ORANGE_PLUS{--a:#7d5600;--b:#1c1100;--bar:#ffd21a}
.r-RED{--a:#7a0c18;--b:#1c0105;--bar:#ff2b3d}.r-NONE{--a:#2a2a2a;--b:#0a0a0a;--bar:#888}
.empty{grid-column:1/-1;text-align:center;padding:50px 10px;color:var(--mut);border:1px dashed var(--line);border-radius:16px;font-size:13px}
.pager{position:relative;display:flex;align-items:center;gap:2px;max-width:560px;margin:24px auto 0;padding:8px 10px;border:1px solid #4a4a4a;border-radius:30px;background:#050505;overflow-x:auto;scrollbar-width:none;-webkit-overflow-scrolling:touch}
.pager::-webkit-scrollbar{display:none}
.pager:empty{display:none}
.pager button{flex:none;min-width:48px;height:50px;padding:0 6px;border:0;border-radius:12px;background:none;color:#e6e6e6;font:italic 23px var(--serif);cursor:pointer;transition:background .15s}
.pager button:active{background:#222}
.pager button.on{background:#fff;color:#000;font-weight:700}
.foot{text-align:center;color:#555;font-size:10px;letter-spacing:1.5px;margin-top:28px}
.gear{position:fixed;right:14px;bottom:14px;width:42px;height:42px;border-radius:50%;border:1px solid var(--line);background:#111;color:#ddd;display:grid;place-items:center;cursor:pointer;z-index:5}
.gear svg{width:22px;height:22px;stroke:currentColor;fill:none;stroke-width:1.8}
.ov{position:fixed;inset:0;z-index:20;background:#000e;display:none;align-items:center;justify-content:center;padding:18px}.ov.show{display:flex}
.m{width:min(310px,92%);max-height:92vh;overflow:auto;border:1px solid #333;border-radius:24px;background:#101010;box-shadow:0 30px 90px #000;}
.m .pic{margin:14px auto 0;width:min(170px,56%);aspect-ratio:1;border-radius:16px;position:relative;border:1px solid #444;overflow:hidden;background:repeating-linear-gradient(115deg,transparent 0 9px,#ffffff0c 9px 12px),radial-gradient(circle at 50% 35%,var(--a),var(--b) 82%)}
.m .pic:after{content:"";position:absolute;left:0;right:0;bottom:0;height:5px;background:var(--bar)}
.m .pic img{width:100%;height:100%;object-fit:contain;padding:4px;image-rendering:auto;image-rendering:-webkit-optimize-contrast;transform:translateZ(0)}
.m .pic{display:grid;place-items:center}.m .pic canvas{display:block}
.m h2{margin:12px 16px 8px;text-align:center;font-size:15px;font-style:italic}
.m .rows{margin:0 16px;border-top:1px solid #2a2a2a;padding-top:6px}
.row{display:flex;gap:8px;align-items:flex-start;justify-content:space-between;padding:5px 0;font-size:11.5px;line-height:1.4}
.row b{color:#ff4d5e;font-weight:700;white-space:nowrap}.row span{color:#38e87c;text-align:right;overflow-wrap:anywhere}
.cp{border:1px solid var(--line);background:#181818;color:#ddd;border-radius:8px;width:28px;height:24px;font-size:12px;cursor:pointer;flex:none}
.acts{display:flex;gap:8px;margin:10px 16px 14px}
.btn{flex:1;height:34px;border-radius:17px;border:1px solid var(--line);background:#141414;color:#eee;font-size:12px;cursor:pointer}
.btn.p{background:linear-gradient(110deg,#ffb800,#ffd84d);color:#1a1200;border:0;font-weight:800}
.ov.bs{align-items:flex-end;padding:0}
.sheet{width:min(520px,100%);max-height:86vh;overflow:auto;padding:10px 18px 16px;border:1px solid #2a2a2a;border-bottom:0;border-radius:24px 24px 0 0;background:#111;animation:up .3s cubic-bezier(.2,.8,.2,1);font-family:var(--serif)}
@keyframes up{from{transform:translateY(60%);opacity:0}}
.grab{width:70px;height:4px;border-radius:4px;background:#3a3a3a;margin:2px auto 14px}
.sh-h{display:flex;justify-content:space-between;align-items:center;margin-bottom:8px}
.sh-h h3{margin:0;font:italic 700 22px var(--serif);letter-spacing:.4px}
.x{width:36px;height:36px;border-radius:50%;border:1px solid #3a3a3a;background:#1a1a1a;color:#ddd;font-size:15px;cursor:pointer}
.srow{display:flex;align-items:center;gap:12px;width:100%;padding:10px 0;background:none;border:0;color:inherit;text-align:left;font-family:inherit;cursor:pointer}
.ic{flex:none;width:40px;height:40px;border-radius:12px;border:1px solid #333;background:#1a1a1a;display:grid;place-items:center;color:#cfcfcf}
.ic svg{width:19px;height:19px;stroke:currentColor;fill:none;stroke-width:2;stroke-linecap:round;stroke-linejoin:round}
.tx{flex:1;min-width:0}.tx b{display:block;font:italic 700 17px var(--serif);color:#f2f2f2}.tx small{display:block;margin-top:3px;font:italic 13px var(--serif);letter-spacing:1px;color:#777}
.chev{color:#777;font-size:20px}
.sw{position:relative;flex:none;width:52px;height:30px}.sw input{position:absolute;inset:0;opacity:0;margin:0;width:100%;height:100%;cursor:pointer;z-index:2}
.sw i{position:absolute;inset:0;border-radius:15px;background:#3a3a3a;transition:.2s}.sw i:before{content:"";position:absolute;left:3px;top:3px;width:24px;height:24px;border-radius:50%;background:#fff;transition:.2s}
.sw input:checked+i{background:#ffb800}.sw input:checked+i:before{transform:translateX(22px);background:#1a1200}
.conn{margin:10px -18px 0;padding:16px 18px 0;border-top:1px solid #2a2a2a;text-align:center}
.conn h4{margin:0 0 12px;font:italic 13px var(--serif);letter-spacing:3px;color:#666;font-weight:400;text-transform:uppercase}
.soc{display:flex;justify-content:center;gap:10px;flex-wrap:wrap}
.soc a{display:grid;justify-items:center;gap:6px;min-width:84px;padding:11px 14px;border:1px solid #2f2f2f;border-radius:16px;background:#171717;color:#eee;text-decoration:none;font:italic 15px var(--serif);letter-spacing:.4px}
.soc a:active{background:#222}.soc svg{width:30px;height:30px}
.dev{margin:12px 0 0;font:italic 14px var(--serif);color:#999}.dev b{color:var(--g);font-weight:400}
.copy{margin:8px 0 0;font:italic 14px var(--serif);color:#aaa;letter-spacing:.4px}
/* compact picker (OB / category / rarity) */
select{cursor:pointer}
.pk{align-items:flex-end;padding:0}
.pkb{width:min(420px,100%);max-height:62vh;overflow:auto;border-radius:20px 20px 0 0;background:#f8f8fd;color:#1b1b1f;animation:up .22s ease;overscroll-behavior:contain}
.pkb button{display:flex;align-items:center;justify-content:space-between;width:100%;height:48px;padding:0 18px;border:0;border-bottom:1px solid #e2e2e8;background:none;color:inherit;font:15px system-ui,sans-serif;cursor:pointer;text-align:left}
.pkb button:active{background:#ececf4}
.pkb button:after{content:"";flex:none;width:18px;height:18px;border-radius:50%;border:2px solid #4a4d57}
.pkb button.on:after{border-color:#3f5ea8;background:radial-gradient(#3f5ea8 0 45%,transparent 50%)}
.pkb hr{border:0;border-top:1px solid #cfcfd8;margin:0}
.toast{position:fixed;left:50%;bottom:70px;transform:translate(-50%,20px);background:#fff;color:#000;font-weight:800;font-size:12px;padding:10px 16px;border-radius:12px;opacity:0;pointer-events:none;transition:.25s;z-index:60}.toast.show{opacity:1;transform:translate(-50%,0)}
.btn,.x,.gear,.cp,.srow,.pager button,.soc a,.meta button{transition:transform .08s ease-out,background .08s}
.btn:active,.x:active,.gear:active,.cp:active,.srow:active,.pager button:active,.soc a:active,.meta button:active{transform:scale(.94)}
.ov.show{animation:fade .12s ease-out}
.ov.show .m{animation:pop .14s ease-out}
@keyframes fade{from{opacity:0}}
@keyframes pop{from{opacity:.4;transform:scale(.94)}}
@media(min-width:700px){.wrap{padding:26px 22px 80px}.grid{gap:11px}}
</style></head><body><svg width="0" height="0" style="position:absolute" aria-hidden="true"><filter id="sharp" color-interpolation-filters="sRGB"><feConvolveMatrix order="3" kernelMatrix="0 -0.6 0 -0.6 3.4 -0.6 0 -0.6 0" preserveAlpha="true"/></filter></svg><main class="wrap">
<h1>Free Fire <b>Items</b> Library</h1>
<div class="search"><input id="q" type="search" placeholder="Search by item Name, icon &amp; item ID" autocomplete="off"><svg viewBox="0 0 24 24"><circle cx="11" cy="11" r="7"/><path d="M20 20l-4-4"/></svg></div>
<div class="filters"><select id="o" aria-label="OB version"></select><select id="t" aria-label="Category"></select><select id="r" aria-label="Rarity"></select></div>
<div class="meta"><span id="cnt">Loading…</span><button id="reset">Reset filters</button></div>
<section class="grid" id="grid"></section><nav class="pager" id="pager"></nav>
<div class="foot">RG RIFAT 07 · FREE FIRE ITEM LIBRARY</div></main>
<button class="gear" id="gear" aria-label="Settings"><svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.7 1.7 0 0 0 .3 1.8l.1.1a2 2 0 1 1-2.8 2.8l-.1-.1a1.7 1.7 0 0 0-1.8-.3 1.7 1.7 0 0 0-1 1.5V21a2 2 0 1 1-4 0v-.1a1.7 1.7 0 0 0-1.1-1.5 1.7 1.7 0 0 0-1.8.3l-.1.1a2 2 0 1 1-2.8-2.8l.1-.1a1.7 1.7 0 0 0 .3-1.8 1.7 1.7 0 0 0-1.5-1H3a2 2 0 1 1 0-4h.1a1.7 1.7 0 0 0 1.5-1.1 1.7 1.7 0 0 0-.3-1.8l-.1-.1a2 2 0 1 1 2.8-2.8l.1.1a1.7 1.7 0 0 0 1.8.3H9a1.7 1.7 0 0 0 1-1.5V3a2 2 0 1 1 4 0v.1a1.7 1.7 0 0 0 1 1.5 1.7 1.7 0 0 0 1.8-.3l.1-.1a2 2 0 1 1 2.8 2.8l-.1.1a1.7 1.7 0 0 0-.3 1.8V9a1.7 1.7 0 0 0 1.5 1H21a2 2 0 1 1 0 4h-.1a1.7 1.7 0 0 0-1.5 1z"/></svg></button>
<div class="ov" id="ov"><div class="m" id="m"></div></div>
<div class="ov bs" id="sov"><div class="sheet" id="sheet"><div class="grab"></div>
<div class="sh-h"><h3>Settings</h3><button class="x" id="sclose" aria-label="Close">✕</button></div>
<div class="srow"><div class="ic"><svg viewBox="0 0 24 24"><path d="M8 7l-5 5 5 5M16 7l5 5-5 5"/></svg></div><div class="tx"><b>Developer Mode</b><small>Tap cards to copy IDs</small></div><label class="sw"><input type="checkbox" id="dev" aria-label="Developer mode"><i></i></label></div>
<button class="srow" id="share"><div class="ic"><svg viewBox="0 0 24 24"><circle cx="18" cy="5" r="3"/><circle cx="6" cy="12" r="3"/><circle cx="18" cy="19" r="3"/><path d="M8.6 13.5l6.8 4M15.4 6.5l-6.8 4"/></svg></div><div class="tx"><b>Share Page</b><small>Copy URL with current filters</small></div><span class="chev">›</span></button>
<div class="conn"><h4>Connect with RG RIFAT 07</h4><div class="soc"><a href="https://youtube.com/@rg_rifat_07_official?si=kY2uq6h6Gw786tRh" target="_blank" rel="noopener"><svg viewBox="0 0 48 48"><rect x="2" y="8" width="44" height="32" rx="9" fill="#f00"/><path d="M19 16.5v15l13-7.5z" fill="#fff"/></svg>YouTube</a><a href="https://t.me/RG_RIFAT_07" target="_blank" rel="noopener"><svg viewBox="0 0 48 48"><circle cx="24" cy="24" r="22" fill="#2aabee"/><path d="M10.5 23.6l24.6-9.5c1.1-.4 2.1.3 1.7 1.9l-4.2 19.7c-.3 1.4-1.1 1.7-2.3 1.1l-6.4-4.7-3.1 3c-.3.3-.6.6-1.3.6l.5-6.5 11.8-10.7c.5-.5-.1-.7-.8-.3L17.7 28.7l-6.3-2c-1.4-.4-1.4-1.4.3-2.1z" fill="#fff"/></svg>Telegram</a></div>
<p class="dev">Developer: <b>RG RIFAT 07</b></p><p class="copy">© RG RIFAT 07 2026</p></div></div></div>
<div class="ov pk" id="pk"><div class="pkb" id="pkb"></div></div>
<div class="toast" id="toast"></div>
<script>(function(){document.addEventListener('contextmenu',e=>e.preventDefault());document.addEventListener('keydown',e=>{const k=(e.key||'').toLowerCase();if(e.key==='F12'||(e.ctrlKey&&['u','s','p'].includes(k))||(e.ctrlKey&&e.shiftKey&&['i','j','c'].includes(k)))e.preventDefault()});document.addEventListener('dragstart',e=>e.preventDefault())})();</script>
<script>
const META=__META__;
const RAR={WHITE:['COMMON','⬜'],GREEN:['UNCOMMON','🟩'],BLUE:['RARE','🟦'],PURPLE:['EPIC','🟪'],PURPLE_PLUS:['EPIC++','🟣'],ORANGE:['MYTHIC','🟧'],ORANGE_PLUS:['MYTHIC++','🟠'],RED:['ARTIFACT','🟥']};
const GROUPS=[['Bundles','Top','Bottom','Shoe','Head','Mask','Facepaint'],['Weapon Skins','Gloo Walls','Fist Skins','Grenade Skin','Final Shot','Finishing Move','Posture','Weapon Crates'],['Emote','Super Emote','Arrival Animation','Look Changer','Vehicle Skins','Loot Box','Bag Skins','Parachute','Skyboard','Skywings','Hyper Book'],['Banners','Avatars','Profile Pin','Battle Card','Skill Skins','Music','Voice Packs','Photo Frame','Avatar Frame','Photo Pose','Sticker','Titles'],['Pyro Pet','Characters','Pets','Pet Skill','Pet Skin','Pet Emote'],['Bundle Create','Exchange Tokens','Loot Crates','Choice Crates','Vouchers']];
const CDN='https://cdn.jsdelivr.net/gh/ShahGCreator/icon@main/PNG/';
const $=id=>document.getElementById(id),esc=v=>String(v??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const S={q:'',o:'',t:'',r:'',p:1};let ctl,tm,cur=[];
const P=new URLSearchParams(location.search);
S.q=P.get('q')||'';S.o=(P.get('o')||'').toUpperCase();S.t=P.get('t')||'';S.r=P.get('r')||'';S.p=+P.get('p')||1;
function fill(){
 $('o').innerHTML='<option value="">All Tags</option>'+META.obs.map(o=>`<option value="${o}">${o}</option>`).join('');
 let seen=new Set(),h='<option value="">All Categories</option>';
 GROUPS.forEach((g,i)=>{if(i)h+='<option disabled>──────────</option>';g.forEach(n=>{if(META.types[n]){seen.add(n);h+=`<option value="${esc(n)}">${n==='Sticker'?'Stickers':n}</option>`}})});
 let rest=Object.keys(META.types).filter(n=>n&&!seen.has(n));
 if(rest.length||META.types['']){h+='<option disabled>──────────</option>';rest.forEach(n=>h+=`<option value="${esc(n)}">${esc(n)}</option>`);if(META.types[''])h+='<option value="__none">Others</option>'}
 $('t').innerHTML=h;
 $('r').innerHTML='<option value="">All Rare</option>'+Object.entries(RAR).map(([k,v])=>`<option value="${k}">${v[1]} ${v[0]}</option>`).join('');
 $('q').value=S.q;$('o').value=S.o;$('t').value=S.t;$('r').value=S.r}
function url(){const u=new URLSearchParams();for(const k of['q','o','t','r'])if(S[k])u.set(k,k==='o'?S.o.toLowerCase():S[k]);if(S.p>1)u.set('p',S.p);return u}
function sync(){const u=url(),i=new URLSearchParams(location.search).get('i');if(i)u.set('i',i);history.replaceState(null,'',u.toString()?'?'+u:location.pathname)}
function skel(){$('grid').innerHTML=Array(+getComputedStyle(document.documentElement).getPropertyValue('--cols')*6||30).fill('<div class="t sk"></div>').join('')}
async function load(){
 sync();ctl&&ctl.abort();ctl=new AbortController();skel();
 try{const u=url();u.set('p',S.p);const r=await fetch('/api/items?'+u,{signal:ctl.signal,headers:{'X-App':'rg07'}});const d=await r.json();
  S.p=d.page;cur=d.items;$('cnt').textContent=d.total.toLocaleString()+' items · page '+d.page+' / '+d.pages;
  $('grid').innerHTML=d.items.length?d.items.map((x,n)=>`<button class="t r-${x.rare}" data-n="${n}" title="${esc(x.name)}"><i>◆</i><img decoding="async" loading="lazy" referrerpolicy="no-referrer" src="${CDN}${x.id}.png" alt="${esc(x.name)}" onload="enhance(this)" onerror="this.remove()"></button>`).join(''):'<div class="empty">No items found.<br>Try another search or filter.</div>';
  pager(d.page,d.pages)}catch(e){if(e.name!=='AbortError')$('grid').innerHTML='<div class="empty">Could not load items. Check your connection.</div>'}}
function pager(p,n){
 const el=$('pager');if(n<2){el.innerHTML='';return}
 let h='';for(let i=1;i<=n;i++)h+=`<button data-p="${i}" class="${i===p?'on':''}">${i}</button>`;
 el.innerHTML=h;const on=el.querySelector('.on');if(on)el.scrollLeft=on.offsetLeft-el.clientWidth/2+on.offsetWidth/2}
function enhance(img){
 try{
  if(img.dataset.enhanced||!img.naturalWidth||!img.naturalHeight)return;
  img.dataset.enhanced='1';
  const box=img.parentElement;
  if(!box)return;
  /* 4K HD: use full device pixel ratio, capped at 4 for performance */
  const dpr=Math.min(window.devicePixelRatio||1,4);
  const bw=box.clientWidth||img.clientWidth||128;
  const bh=box.clientHeight||img.clientHeight||128;
  const pad=img.closest('.pic')?8:10;
  const W=Math.round((bw-pad)*dpr);
  const H=Math.round((bh-pad)*dpr);
  const nw=img.naturalWidth,nh=img.naturalHeight;
  if(!nw||!nh)return;
  /* Scale to fit while keeping aspect ratio */
  const sc=Math.min(W/nw,H/nh);
  const w=Math.max(1,Math.round(nw*sc));
  const h=Math.max(1,Math.round(nh*sc));
  /* Progressive 2× upscale steps for smooth magnification */
  let src=img,cw=nw,ch=nh;
  while(w>cw*1.5&&cw<4096){
   const t=document.createElement('canvas');
   t.width=Math.min(cw*2,4096);t.height=Math.min(ch*2,4096);
   const g=t.getContext('2d');
   g.imageSmoothingEnabled=true;g.imageSmoothingQuality='high';
   g.drawImage(src,0,0,t.width,t.height);
   src=t;cw=t.width;ch=t.height;
  }
  /* Final render */
  const c=document.createElement('canvas');c.width=w;c.height=h;
  const x=c.getContext('2d');
  x.imageSmoothingEnabled=true;x.imageSmoothingQuality='high';
  x.drawImage(src,0,0,w,h);
  /* Unsharp mask — stronger sharpening (amount=1.1) for crisp 4K look */
  const d=x.getImageData(0,0,w,h),a=d.data,o=new Uint8ClampedArray(a);
  const amt=1.1,gain=1+4*amt;
  for(let y=1;y<h-1;y++){
   for(let i=1;i<w-1;i++){
    const p=(y*w+i)*4;
    if(o[p+3]<12)continue; /* skip near-transparent pixels */
    for(let k=0;k<3;k++){
     const q=p+k;
     let v=gain*o[q]-amt*(o[q-4]+o[q+4]+o[q-w*4]+o[q+w*4]);
     a[q]=v<0?0:v>255?255:v;
    }
   }
  }
  x.putImageData(d,0,0);
  /* Set CSS display size back to logical pixels */
  c.style.cssText=`position:absolute;inset:0;width:${w/dpr}px;height:${h/dpr}px;margin:auto;top:0;left:0;right:0;bottom:0;object-fit:contain`;
  img.replaceWith(c);
 }catch(e){}
}
function open(x){
 history.replaceState(null,'','?'+(()=>{const u=url();u.set('i',x.id);return u})());
 $('m').style.cssText='';$('m').className='m r-'+x.rare;
 $('m').innerHTML=`<div class="pic"><img crossorigin="anonymous" referrerpolicy="no-referrer" src="${CDN}${x.id}.png" alt="" onload="enhance(this)" onerror="if(this.dataset.f){this.remove()}else{this.dataset.f=1;this.removeAttribute('crossorigin');this.src=this.src}"></div><h2>${esc(x.name||'Unnamed item')}</h2><div class="rows">
 <div class="row"><b>Item id :</b><span>${x.id}</span><button class="cp" id="cp" aria-label="Copy item ID">⧉</button></div>
 <div class="row"><b>Icon id :</b><span>${esc(x.icon)}</span></div>
 ${x.tag?`<div class="row"><b>Tag :</b><span>${esc(x.tag)}</span></div>`:''}
 <div class="row"><b>Type :</b><span>${esc(x.type||'Others')} · ${(RAR[x.rare]||['—'])[0]}</span></div>
 <div class="row"><b>Description :</b><span>${esc(x.desc||'—')}</span></div></div>
 <div class="acts"><button class="btn" id="sh">↗ Share</button><button class="btn p" id="cl">Close</button></div>`;
 $('ov').classList.add('show');$('cp').onclick=()=>copy(String(x.id));$('cl').onclick=close;
 $('sh').onclick=()=>{const l=location.origin+'/?i='+x.id,t=`${x.name}\nItem ID: ${x.id}\nIcon ID: ${x.icon}`;navigator.share?navigator.share({title:x.name,text:t,url:l}).catch(()=>{}):copy(t+'\n'+l)}}
function close(){$('ov').classList.remove('show');$('sov').classList.remove('show');sync()}
function copy(t){const f=()=>{const e=document.createElement('textarea');e.value=t;document.body.append(e);e.select();document.execCommand('copy');e.remove();toast('Copied')};navigator.clipboard?navigator.clipboard.writeText(t).then(()=>toast('Copied'),f):f()}
function toast(t){const e=$('toast');e.textContent=t;e.classList.add('show');setTimeout(()=>e.classList.remove('show'),1500)}
function cols(){document.documentElement.style.setProperty('--cols',META.cols||5)}
$('q').oninput=e=>{clearTimeout(tm);tm=setTimeout(()=>{S.q=e.target.value.trim();S.p=1;load()},280)};
for(const k of['o','t','r'])$(k).onchange=e=>{S[k]=e.target.value;S.p=1;load()};
$('reset').onclick=()=>{Object.assign(S,{q:'',o:'',t:'',r:'',p:1});fill();load()};
$('pager').onclick=e=>{const b=e.target.closest('[data-p]');if(b&&!b.disabled){S.p=+b.dataset.p;load();scrollTo({top:0,behavior:'smooth'})}};
$('grid').onclick=e=>{const b=e.target.closest('.t[data-n]');if(!b)return;const x=cur[b.dataset.n];if($('dev').checked){copy(String(x.id));return}open(x)};
try{$('dev').checked=localStorage.getItem('dev')==='1'}catch(_){}
$('dev').onchange=e=>{try{localStorage.setItem('dev',e.target.checked?'1':'0')}catch(_){}toast(e.target.checked?'Developer Mode ON':'Developer Mode OFF')};
$('share').onclick=()=>{const u=url(),l=location.origin+location.pathname+(u.toString()?'?'+u:'');copy(l)};
$('ov').onclick=e=>{if(e.target.id==='ov')close()};$('sov').onclick=e=>{if(e.target.id==='sov')close()};
$('gear').onclick=()=>$('sov').classList.add('show');$('sclose').onclick=close;
function pick(sel){
 let h='';[...sel.options].forEach((op,i)=>{if(op.disabled){h+='<hr>';return}h+=`<button data-i="${i}" class="${i===sel.selectedIndex?'on':''}">${esc(op.textContent)}</button>`});
 $('pkb').innerHTML=h;$('pk').classList.add('show');$('pk').dataset.s=sel.id;
 const on=$('pkb').querySelector('.on');if(on)$('pkb').scrollTop=on.offsetTop-$('pkb').clientHeight/2}
for(const k of['o','t','r'])$(k).addEventListener('mousedown',e=>{e.preventDefault();pick(e.target)}),$(k).addEventListener('keydown',e=>{if(e.key==='Enter'||e.key===' '){e.preventDefault();pick(e.target)}});
$('pkb').onclick=e=>{const b=e.target.closest('[data-i]');if(!b)return;const sel=$($('pk').dataset.s);sel.selectedIndex=+b.dataset.i;$('pk').classList.remove('show');sel.dispatchEvent(new Event('change'))};
$('pk').onclick=e=>{if(e.target.id==='pk')$('pk').classList.remove('show')};
document.addEventListener('click',e=>{if(e.target.closest('.t,button,.soc a,.sw')){try{navigator.vibrate&&navigator.vibrate(10)}catch(_){}}},true);
addEventListener('keydown',e=>{if(e.key==='Escape'){close();$('pk').classList.remove('show')}});
try{cols()}catch(_){document.documentElement.style.setProperty('--cols',5)}fill();
(async()=>{await load();const i=P.get('i');if(i){let x=cur.find(z=>String(z.id)===i);if(!x){const r=await fetch('/api/items?q='+encodeURIComponent(i),{headers:{'X-App':'rg07'}});x=(await r.json()).items.find(z=>String(z.id)===i)}if(x)open(x)}})();
</script></body></html>
'''

LOGIN = r'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="theme-color" content="#000"><title>Admin Login • RG RIFAT 07</title><style>
*{box-sizing:border-box}body{margin:0;min-height:100vh;display:grid;place-items:center;padding:18px;background:radial-gradient(ellipse at 50% 0,#3a2a05,transparent 48%),#000;color:#eff8f5;font-family:system-ui,sans-serif}.box{width:min(440px,100%);border:1px solid #4a3a10;border-radius:25px;background:linear-gradient(145deg,#141c1e,#0d1214);padding:26px;box-shadow:0 25px 80px #0008}.logo{width:54px;height:54px;border-radius:17px;display:grid;place-items:center;background:linear-gradient(135deg,#ffb800,#ffd84d);color:#06130d;font-weight:1000;font-size:23px;box-shadow:0 0 25px #ffb80033}.eyebrow{color:#ffb800;font-size:10px;letter-spacing:2px;font-weight:900;margin-top:20px}.box h1{font-size:27px;margin:7px 0}.box p{color:#92a39f;font-size:12px;line-height:1.7}.field{width:100%;padding:14px;border:1px solid #293638;border-radius:13px;background:#0b1012;color:#eff8f5;outline:none;margin:8px 0 13px}.field:focus{border-color:#ffb800}.btn{width:100%;padding:14px;border:0;border-radius:13px;background:linear-gradient(110deg,#ffb800,#ffd84d);color:#06130d;font-weight:900;cursor:pointer}.back{display:block;text-align:center;color:#a4b2ae;font-size:12px;margin-top:17px;text-decoration:none}.err{padding:10px;border:1px solid #653a40;background:#301a20;color:#ffa1ad;border-radius:10px;font-size:12px;margin:12px 0}.secure{border-top:1px solid #273033;margin-top:20px;padding-top:14px;font-size:10px;color:#7d8d89;line-height:1.6}
</style></head><body><form class="box" method="post"><div class="logo">FF</div><div class="eyebrow">RG RIFAT 07 · CONTROL CENTER</div><h1>Admin Login</h1><p>Sign in to manage your Free Fire item database, edit records and export updates.</p>{% if error %}<div class="err">{{ error }}</div>{% endif %}<label for="password" style="font-size:11px;color:#a4b2ae">ADMIN PASSWORD</label><input class="field" id="password" name="password" type="password" placeholder="Enter admin password" required autofocus><button class="btn" type="submit">UNLOCK ADMIN PANEL →</button><a class="back" href="/">← Back to Item Library</a><div class="secure">Admin access is session-based. For deployment, set a strong SECRET_KEY environment variable and use HTTPS.</div></form></body></html>'''

ADMIN = r'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="theme-color" content="#000"><title>Admin Dashboard • RG RIFAT</title><style>
:root{--bg:#000;--panel:#111719;--line:#293437;--text:#eff8f5;--muted:#8da09b;--mint:#ffb800;--lime:#ffd84d;--red:#ff6477}*{box-sizing:border-box}body{margin:0;background:radial-gradient(ellipse at 50% -5%,#3a2a05,transparent 38%),var(--bg);color:var(--text);font-family:system-ui,sans-serif}.wrap{max-width:1180px;margin:auto;padding:18px}.top{display:flex;justify-content:space-between;align-items:center;gap:12px;margin-bottom:20px}.brand{display:flex;align-items:center;gap:12px}.logo{height:43px;width:43px;border-radius:14px;display:grid;place-items:center;background:linear-gradient(135deg,var(--mint),var(--lime));color:#06130d;font-weight:1000}.brand h1{font-size:17px;margin:0}.brand p{font-size:10px;color:var(--muted);margin:4px 0}.btn{display:inline-block;text-decoration:none;text-align:center;border:1px solid var(--line);background:#171e20;color:var(--text);border-radius:11px;padding:10px 13px;font-size:11px;font-weight:800;cursor:pointer}.primary{background:linear-gradient(110deg,var(--mint),var(--lime));color:#06130d;border:0}.danger{color:#ff8e9b;border-color:#5b3037}.hero{padding:22px;border:1px solid #4a3a10;border-radius:21px;background:linear-gradient(120deg,#241a06,#111719);margin-bottom:16px}.hero h2{font-size:27px;margin:0 0 7px}.hero p{color:#a2b4ae;font-size:12px;margin:0}.stats{display:grid;grid-template-columns:repeat(4,1fr);gap:10px;margin:17px 0}.stat,.panel{border:1px solid var(--line);background:#111719;border-radius:16px;padding:16px}.stat b{display:block;color:var(--mint);font-size:24px}.stat span{font-size:9px;color:var(--muted);letter-spacing:1px;text-transform:uppercase}.layout{display:grid;grid-template-columns: minmax(280px,360px) minmax(0,1fr);gap:14px}.panel h3{font-size:13px;letter-spacing:1px;margin:0 0 15px}.form{display:grid;gap:10px}.form label{display:grid;gap:6px;color:var(--muted);font-size:10px}.field{width:100%;border:1px solid #2a3739;background:#0b1112;color:var(--text);border-radius:10px;padding:11px;outline:none}.field:focus{border-color:var(--mint)}textarea.field{min-height:85px;resize:vertical}.form-actions{display:flex;gap:8px;flex-wrap:wrap}.form-actions button{flex:1}.tabletools{display:flex;gap:8px;margin-bottom:12px}.tabletools .field{flex:1}.tablewrap{overflow:auto;border:1px solid #273235;border-radius:12px}table{width:100%;border-collapse:collapse;min-width:550px}th,td{text-align:left;padding:11px;border-bottom:1px solid #242e30;font-size:11px}th{font-size:9px;color:var(--muted);letter-spacing:.7px;background:#151c1e}td .sub{display:block;color:var(--muted);font-size:9px;margin-top:3px}.tiny{padding:6px 8px;font-size:10px}.pagination{display:flex;justify-content:space-between;align-items:center;margin-top:12px}.notice{font-size:10px;color:var(--muted);line-height:1.7;margin-top:13px}.flash{margin:0 0 13px;border:1px solid #6a5210;background:#241a06;color:#ffe9a8;padding:11px;border-radius:10px;font-size:12px}.flash.error{border-color:#653a40;background:#301a20;color:#ffa1ad}.mobilehide{display:inline}@media(max-width:800px){.layout{grid-template-columns:1fr}.stats{grid-template-columns:repeat(2,1fr)}.hero h2{font-size:23px}}@media(max-width:480px){.wrap{padding:12px}.brand h1{font-size:14px}.top .btn{padding:9px}.panel{padding:13px}.mobilehide{display:none}}
</style></head><body><main class="wrap"><header class="top"><div class="brand"><div class="logo">FF</div><div><h1>RG RIFAT 07 ADMIN PANEL</h1><p>DATABASE MANAGEMENT · CONTROL CENTER</p></div></div><div style="display:flex;gap:7px"><a class="btn" href="/">VIEW APP ↗</a><a class="btn danger" href="/admin/logout">LOG OUT</a></div></header>
<section class="hero"><h2>Welcome to Control Center<span style="color:var(--mint)">.</span></h2><p>Manage items, edit details, remove records, and export or import your JSON database.</p></section>
{% with messages=get_flashed_messages(with_categories=true) %}{% for cat,msg in messages %}<div class="flash {{ 'error' if cat=='error' else '' }}">{{ msg }}</div>{% endfor %}{% endwith %}
<section class="stats"><div class="stat"><b>{{ total }}</b><span>Total Items</span></div><div class="stat"><b>{{ categories }}</b><span>Categories</span></div><div class="stat"><b>{{ rare }}</b><span>Rarity Types</span></div><div class="stat"><b>ONLINE</b><span>Panel Status</span></div></section>
<div class="layout"><section class="panel"><h3 id="formTitle">＋ ADD NEW ITEM</h3><form class="form" method="post" action="/admin/save" id="itemForm"><input type="hidden" name="csrf" value="{{ csrf }}"><input type="hidden" name="original_id" id="original_id"><label>Item ID<input class="field" name="itemID" id="itemID" required placeholder="e.g. 710035066"></label><label>Item Name<input class="field" name="name" id="name" required placeholder="Item name"></label><label>Icon ID / Icon Name<input class="field" name="icon" id="icon" placeholder="Icon_avatar_cos..."></label><label>Category / Type<input class="field" name="type" id="type" placeholder="Characters, Emotes, Bundles..."></label><label>OB Version (tag)<select class="field" name="tag" id="tag"><option value="">None</option>{% for n in range(99,0,-1) %}<option value="OB{{ '%02d'|format(n) }}">OB{{ '%02d'|format(n) }}</option>{% endfor %}</select></label><label>Rarity<select class="field" name="Rare" id="Rare">{% for r in rarity_options %}<option>{{ r }}</option>{% endfor %}</select></label><label>Description<textarea class="field" name="description" id="description" placeholder="Item description"></textarea></label><div class="form-actions"><button class="btn primary" type="submit">SAVE ITEM</button><button class="btn" type="button" onclick="resetForm()">CLEAR FORM</button></div></form><div class="notice">Changes are saved to <b>freefire_items.json</b> on the server. Back up the JSON before major edits. Keep admin password private.</div><hr style="border:0;border-top:1px solid #293437;margin:16px 0"><h3>SITE SETTINGS</h3><form class="form" method="post" action="/admin/settings"><input type="hidden" name="csrf" value="{{ csrf }}"><label>Items per row (public grid)<select class="field" name="cols">{% for c in col_choices %}<option value="{{ c }}" {{ 'selected' if c==st.cols else '' }}>{{ c }}</option>{% endfor %}</select></label><label>First OB (bottom of list)<input class="field" type="number" name="ob_first" min="1" max="99" value="{{ st.ob_first }}"></label><label>Latest OB (top of list)<input class="field" type="number" name="ob_last" min="1" max="99" value="{{ st.ob_last }}"></label><div class="form-actions"><button class="btn primary" type="submit">SAVE SETTINGS</button></div></form><div class="notice">New OB came out? Just raise <b>Latest OB</b> — it appears at the top of the OB filter instantly.</div><hr style="border:0;border-top:1px solid #293437;margin:16px 0"><h3>DATABASE TOOLS</h3><div class="form-actions"><a class="btn" href="/admin/export">↓ EXPORT JSON</a><button class="btn" type="button" onclick="document.getElementById('importFile').click()">↑ IMPORT JSON</button><a class="btn" href="/admin/logout">LOCK PANEL</a></div><form method="post" action="/admin/import" enctype="multipart/form-data" id="importForm" style="display:none"><input type="hidden" name="csrf" value="{{ csrf }}"><input id="importFile" type="file" name="json_file" accept=".json,application/json" onchange="document.getElementById('importForm').submit()"></form></section>
<section class="panel"><h3>▦ ITEM DATABASE</h3><form class="tabletools" method="get" action="/admin/dashboard"><input class="field" id="filter" name="q" value="{{ q|e }}" placeholder="Search name, ID or icon (whole database)..."><button class="btn primary" type="submit">SEARCH</button></form><div class="notice" style="margin:0 0 10px">{{ matched }} matching records</div><div class="tablewrap"><table><thead><tr><th>ITEM</th><th>ITEM ID</th><th>CATEGORY</th><th>RARITY</th><th>OB TAG</th><th>ACTIONS</th></tr></thead><tbody id="tbody">{% for x in rows %}<tr data-name="{{ x.name|lower|e }}" data-id="{{ x.itemID|e }}"><td><b>{{ x.name|e }}</b><span class="sub">{{ x.icon|e }}</span></td><td>{{ x.itemID|e }}</td><td>{{ x.type|e }}</td><td>{{ x.Rare|e }}</td><td>{{ x.tag|default('-', true)|e }}</td><td><button class="btn tiny" type="button" onclick='editItem({{ x|tojson }})'>EDIT</button> <form method="post" action="/admin/delete" style="display:inline" onsubmit="return confirm('Delete {{ x.name|e }}?')"><input type="hidden" name="csrf" value="{{ csrf }}"><input type="hidden" name="itemID" value="{{ x.itemID|e }}"><button class="btn tiny danger" type="submit">DEL</button></form></td></tr>{% endfor %}</tbody></table></div><div class="pagination">{% if page>1 %}<a class="btn" href="/admin/dashboard?page={{ page-1 }}&q={{ q|e }}">← PREV</a>{% else %}<span></span>{% endif %}<span class="muted" id="shown">Page {{ page }}</span><a class="btn" href="/admin/dashboard?page={{ page+1 }}&q={{ q|e }}">NEXT →</a></div><div class="notice">This dashboard lists 100 records per page for performance. Search covers the whole database.</div></section></div><footer style="text-align:center;color:#647572;font-size:10px;letter-spacing:1px;margin:28px 0 5px">RG RIFAT 07 · ADMIN CONTROL CENTER</footer></main>
<script>function editItem(x){for(const k of ['itemID','name','icon','type','Rare','tag','description'])document.getElementById(k).value=x[k]??'';document.getElementById('original_id').value=x.itemID;document.getElementById('itemID').readOnly=true;document.getElementById('formTitle').textContent='✎ EDIT ITEM';window.scrollTo({top:0,behavior:'smooth'})}function resetForm(){document.getElementById('itemForm').reset();document.getElementById('original_id').value='';document.getElementById('itemID').readOnly=false;document.getElementById('formTitle').textContent='＋ ADD NEW ITEM'}document.getElementById('filter').addEventListener('input',function(){let q=this.value.toLowerCase();let n=0;document.querySelectorAll('#tbody tr').forEach(r=>{let ok=(r.dataset.name+' '+r.dataset.id).includes(q);r.style.display=ok?'':'none';if(ok)n++});document.getElementById('shown').textContent='Visible rows: '+n})</script></body></html>'''


def load_items():
    if not os.path.exists(DATA_FILE):
        with open(DATA_FILE, 'w', encoding='utf-8') as f: json.dump([], f)
    with open(DATA_FILE, 'r', encoding='utf-8') as f: data = json.load(f)
    if isinstance(data, dict): data = data.get('items', [])
    if not isinstance(data, list): raise ValueError('freefire_items.json must contain a JSON list')
    return data

def save_items(data):
    tmp = DATA_FILE + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f: json.dump(data, f, ensure_ascii=False, indent=2)
    os.replace(tmp, DATA_FILE)

def admin_required(fn):
    @wraps(fn)
    def wrapped(*args, **kwargs):
        if not session.get('admin_ok'): return redirect(url_for('admin_login'))
        return fn(*args, **kwargs)
    return wrapped

@app.after_request
def security_headers(response):
    response.headers.setdefault('X-Content-Type-Options', 'nosniff')
    response.headers['X-Frame-Options'] = 'DENY'
    response.headers['Permissions-Policy'] = 'camera=(), microphone=(), geolocation=(), payment=()'
    response.headers['Cross-Origin-Opener-Policy'] = 'same-origin'
    response.headers['Content-Security-Policy'] = ("default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; "
        "font-src https://fonts.gstatic.com; img-src 'self' data: https://cdn.jsdelivr.net; connect-src 'self'; object-src 'none'; base-uri 'none'; form-action 'self'; frame-ancestors 'none'")
    if request.path.startswith('/admin'):
        response.headers['X-Robots-Tag'] = 'noindex, nofollow'
        response.headers['Cache-Control'] = 'no-store'
    if request.path.startswith('/api/'):
        response.headers['Cache-Control'] = 'no-store'
    response.headers.setdefault('Referrer-Policy', 'strict-origin-when-cross-origin')
    return response

_fails = {}
_hits = {}
_BAD_UA = ('curl', 'wget', 'python', 'scrapy', 'httpclient', 'java/', 'libwww', 'go-http', 'aiohttp', 'httpx', 'postman', 'insomnia', 'selenium', 'headless', 'phantom', 'bot', 'spider', 'crawl')

def _client_ip():
    return (request.headers.get('X-Forwarded-For', '').split(',')[0].strip() or request.remote_addr or '?')

@app.before_request
def guard():
    p = request.path
    if p == '/api/items' or p == '/':
        ua = request.headers.get('User-Agent', '').lower()
        if not ua or any(b in ua for b in _BAD_UA): abort(403)
    if p == '/api/items':
        if request.headers.get('X-App') != 'rg07': abort(403)
        sfs = request.headers.get('Sec-Fetch-Site')
        if sfs and sfs not in ('same-origin', 'none'): abort(403)
        now = time.time(); ip = _client_ip()
        arr = [t for t in _hits.get(ip, []) if now - t < 60]
        if len(arr) >= 90: abort(429)
        arr.append(now); _hits[ip] = arr
        if len(_hits) > 5000: _hits.clear()

@app.before_request
def csrf_guard():
    if request.method == 'POST' and request.path.startswith('/admin/'):
        tok = session.get('csrf')
        if not tok or not hmac.compare_digest(tok, request.form.get('csrf', '')):
            abort(400)

RAR_ORDER = ['NONE','WHITE','GREEN','BLUE','PURPLE','PURPLE_PLUS','ORANGE','ORANGE_PLUS','RED']
_cache = {'m': None, 'rows': [], 'meta': {}}

def indexed():
    m = os.path.getmtime(DATA_FILE) if os.path.exists(DATA_FILE) else 0
    if _cache['m'] != m:
        data = [x for x in load_items() if isinstance(x, dict)]
        rows = [(f"{x.get('name','')} {x.get('itemID','')} {x.get('icon','')}".lower(), x) for x in data]
        types = {}
        for x in data:
            t = str(x.get('type') or ''); types[t] = types.get(t, 0) + 1
        tagc = {}
        for x in data:
            tg = str(x.get('tag') or '').strip().upper()
            if tg: tagc[tg] = tagc.get(tg, 0) + 1
        pass
        _cache.update(m=m, rows=rows, meta={'types': types, 'total': len(data)})
    return _cache

@app.route('/')
def home():
    st = load_settings()
    meta = dict(indexed()['meta'])
    meta['obs'] = [f'OB{n:02d}' for n in range(st['ob_last'], st['ob_first'] - 1, -1)]
    meta['cols'] = st['cols']
    resp = app.make_response(PAGE.replace('__META__', json.dumps(meta).replace('</', '<\\/')))
    resp.headers['Cache-Control'] = 'no-store'
    return resp

@app.route('/api/items')
def api_items():
    c = indexed(); q = request.args.get('q', '').strip().lower()
    o = request.args.get('o', '').strip().upper(); t = request.args.get('t', ''); r = request.args.get('r', '').strip().upper()
    per = min(max(request.args.get('per', 60, type=int), 1), 60)
    out = []
    for blob, x in c['rows']:
        if o and str(x.get('tag') or '').upper() != o: continue
        if t and (str(x.get('type') or '') != ('' if t == '__none' else t)): continue
        if r and str(x.get('Rare') or 'NONE').upper() != r: continue
        if q and q not in blob: continue
        out.append(x)
    total = len(out); pages = max(1, -(-total // per)); page = min(max(request.args.get('p', 1, type=int), 1), pages)
    items = [{'id': x.get('itemID'), 'name': x.get('name') or '', 'icon': x.get('icon') or '', 'tag': x.get('tag') or '',
              'type': x.get('type') or '', 'rare': str(x.get('Rare') or 'NONE').upper(), 'desc': x.get('description') or ''}
             for x in out[(page-1)*per:page*per]]
    return jsonify(total=total, page=page, pages=pages, items=items)

@app.route('/health')
def health(): return jsonify(status='ok')

@app.route('/admin', methods=['GET', 'POST'])
def admin_login():
    if session.get('admin_ok') and session.get('csrf'): return redirect(url_for('admin_dashboard'))
    error = None
    if request.method == 'POST':
        ip = request.headers.get('X-Forwarded-For', request.remote_addr or '?').split(',')[0].strip()
        n, t0 = _fails.get(ip, (0, 0))
        if n >= 5 and time.time() - t0 < 300:
            error = 'Too many attempts. Try again in 5 minutes.'
        elif check_password(request.form.get('password', '')):
            _fails.pop(ip, None)
            session.clear(); session['admin_ok'] = True; session['csrf'] = secrets.token_hex(16)
            return redirect(url_for('admin_dashboard'))
        else:
            _fails[ip] = (n + 1 if time.time() - t0 < 300 else 1, t0 if n and time.time() - t0 < 300 else time.time())
            error = 'Incorrect password. Please try again.'
    return render_template_string(LOGIN, error=error)

@app.route('/admin/dashboard')
@admin_required
def admin_dashboard():
    data = load_items(); page = max(1, request.args.get('page', 1, type=int)); per = 100; q = request.args.get('q','').strip().lower()
    flt = [x for x in data if q in f"{x.get('name','')} {x.get('itemID','')} {x.get('icon','')}".lower()] if q else data
    start = (page - 1) * per; rows = flt[start:start+per]
    categories = len({str(x.get('type') or 'Other') for x in data if isinstance(x, dict)})
    rare = len({str(x.get('Rare') or 'NONE') for x in data if isinstance(x, dict)})
    opts = sorted(set(RAR_ORDER) | {str(x.get('Rare') or 'NONE').upper() for x in rows})
    return render_template_string(ADMIN, total=f'{len(data):,}', categories=categories, rare=rare, rows=rows, page=page, q=q, matched=len(flt), rarity_options=opts, csrf=session.get('csrf', ''), st=load_settings(), col_choices=COL_CHOICES)

@app.route('/admin/save', methods=['POST'])
@admin_required
def admin_save():
    data = load_items(); original = request.form.get('original_id', '').strip(); item_id = request.form.get('itemID', '').strip()
    if not item_id or not request.form.get('name', '').strip():
        flash('Item ID and Name are required.', 'error'); return redirect(url_for('admin_dashboard'))
    obj = {'itemID': int(item_id) if item_id.isdigit() else item_id, 'name': request.form.get('name','').strip(), 'icon': request.form.get('icon','').strip(), 'tag': request.form.get('tag','').strip().upper(), 'type': request.form.get('type','Other').strip() or 'Other', 'Rare': request.form.get('Rare','NONE').strip() or 'NONE', 'description': request.form.get('description','').strip()}
    if original:
        found = False
        for i, old in enumerate(data):
            if str(old.get('itemID')) == original:
                data[i] = obj; found = True; break
        if not found: flash('Item to edit was not found.', 'error'); return redirect(url_for('admin_dashboard'))
        flash('Item updated successfully.')
    else:
        if any(str(x.get('itemID')) == item_id for x in data):
            flash('That Item ID already exists.', 'error'); return redirect(url_for('admin_dashboard'))
        data.append(obj); flash('New item added successfully.')
    save_items(data); return redirect(url_for('admin_dashboard'))

@app.route('/admin/delete', methods=['POST'])
@admin_required
def admin_delete():
    item_id = request.form.get('itemID', '')
    data = load_items(); new = [x for x in data if str(x.get('itemID')) != item_id]
    if len(new) == len(data): flash('Item not found.', 'error')
    else: save_items(new); flash('Item deleted successfully.')
    return redirect(url_for('admin_dashboard'))

@app.route('/admin/export')
@admin_required
def admin_export():
    from flask import send_file
    return send_file(DATA_FILE, as_attachment=True, download_name='freefire_items.json', mimetype='application/json')

@app.route('/admin/import', methods=['POST'])
@admin_required
def admin_import():
    upload = request.files.get('json_file')
    if not upload or not upload.filename.lower().endswith('.json'):
        flash('Choose a valid .json file.', 'error'); return redirect(url_for('admin_dashboard'))
    try:
        data = json.loads(upload.read().decode('utf-8'))
        if isinstance(data, dict): data = data.get('items', [])
        if not isinstance(data, list) or any(not isinstance(x, dict) for x in data): raise ValueError('Expected a list of item objects')
        save_items(data); flash(f'JSON imported successfully: {len(data):,} items.')
    except Exception as e: flash(f'Import failed: {e}', 'error')
    return redirect(url_for('admin_dashboard'))

@app.route('/admin/logout')
def admin_logout():
    session.clear(); return redirect(url_for('admin_login'))

@app.route('/admin/settings', methods=['POST'])
@admin_required
def admin_settings():
    try:
        st = {'cols': int(request.form.get('cols', 5)), 'ob_first': int(request.form.get('ob_first', 26)), 'ob_last': int(request.form.get('ob_last', 55))}
        if st['cols'] not in COL_CHOICES: raise ValueError('Invalid items-per-row value')
        if not (1 <= st['ob_first'] <= st['ob_last'] <= 99): raise ValueError('OB range must be 1-99 and First <= Latest')
        save_settings(st); flash('Settings saved.')
    except Exception as e:
        flash(f'Settings not saved: {e}', 'error')
    return redirect(url_for('admin_dashboard'))


@app.errorhandler(403)
@app.errorhandler(404)
@app.errorhandler(429)
@app.errorhandler(400)
def _err(e):
    return ('Not available', getattr(e, 'code', 400), {'Content-Type': 'text/plain; charset=utf-8'})

if __name__ == '__main__':
    import sys
    if len(sys.argv) > 2 and sys.argv[1] == '--hash':
        salt = secrets.token_bytes(16)
        print("Replace _PW_SALT and _PW_HASH in main.py with:\n_PW_SALT = bytes.fromhex('%s')\n_PW_HASH = '%s'" % (salt.hex(), hashlib.pbkdf2_hmac('sha256', sys.argv[2].encode(), salt, 200000).hex()))
        sys.exit()
    port = int(os.environ.get('PORT', '5000'))
    debug = os.environ.get('FLASK_DEBUG', '0') == '1'
    app.run(host='0.0.0.0', port=port, debug=debug)
