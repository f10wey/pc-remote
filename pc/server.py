#!/usr/bin/env python3
"""
PC Remote — управление компьютером с телефона через браузер.

Запуск:  python server.py
Потом открой на телефоне адрес, который появится в консоли (или отсканируй QR).
Телефон и ПК должны быть в одной Wi-Fi/локальной сети.

Настройки хранятся в config.json рядом со скриптом (PIN, порт, имя ПК).
Параметры запуска:
  --console   работать в консоли без значка в трее
"""
import asyncio
import io
import json
import os
import secrets
import socket
import subprocess
import sys
import threading
import time
import uuid
import webbrowser
from pathlib import Path

FROZEN = getattr(sys, "frozen", False)  # собран в PCRemote.exe (PyInstaller)
# HERE — папка программы (рядом с exe или server.py): настройки, лог, cloudflared
# RES  — встроенные файлы (index.html, app.js, …)
HERE = Path(sys.executable).resolve().parent if FROZEN else Path(__file__).resolve().parent
RES = Path(getattr(sys, "_MEIPASS", HERE))
if FROZEN and not os.access(HERE, os.W_OK):  # папка только для чтения (например, Program Files)
    HERE = Path(os.environ.get("APPDATA", str(Path.home()))) / "PC Remote"
    HERE.mkdir(parents=True, exist_ok=True)

# Под pythonw.exe / exe без консоли stdout отсутствует — пишем лог в файл.
if sys.stdout is None or sys.stderr is None:
    _log = open(HERE / "pcremote.log", "a", encoding="utf-8", buffering=1)
    sys.stdout = sys.stderr = _log
else:
    # русские буквы не должны ронять программу при выводе в файл/консоль с другой кодировкой
    for _s in (sys.stdout, sys.stderr):
        try:
            _s.reconfigure(errors="replace")
        except Exception:
            pass

# На Windows включаем DPI-awareness до всего остального, чтобы координаты
# мыши и скриншота совпадали при масштабировании 125%/150% и т.д.
if sys.platform == "win32":
    import ctypes
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(2)
    except Exception:
        try:
            ctypes.windll.user32.SetProcessDPIAware()
        except Exception:
            pass

from aiohttp import web, WSMsgType

import features
import tunnel as tunnel_mod
from pynput.keyboard import Controller as KeyboardController, Key, KeyCode
from pynput.mouse import Controller as MouseController, Button

try:
    import mss
    from PIL import Image, ImageDraw
    HAVE_SCREEN = True
except ImportError:
    HAVE_SCREEN = False

try:
    import pyperclip
except ImportError:
    pyperclip = None

try:
    import pystray
    HAVE_TRAY = HAVE_SCREEN  # трею нужен Pillow
except ImportError:
    HAVE_TRAY = False

DISCOVERY_PORT = 8766
CONFIG_PATH = HERE / "config.json"


def load_config():
    cfg = {}
    try:
        cfg = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        pass
    changed = False
    defaults = {
        "pin": f"{secrets.randbelow(10000):04d}",
        "port": 8765,
        "name": socket.gethostname(),
        "id": uuid.uuid4().hex,
        "remote_key": secrets.token_urlsafe(24),
        "remote_topic": "pcr-" + secrets.token_hex(12),
    }
    for k, v in defaults.items():
        if not cfg.get(k):
            cfg[k] = v
            changed = True
    if changed:
        CONFIG_PATH.write_text(json.dumps(cfg, ensure_ascii=False, indent=2), encoding="utf-8")
    return cfg


CFG = load_config()


def get_config():
    return CFG


def save_config(cfg):
    CONFIG_PATH.write_text(json.dumps(cfg, ensure_ascii=False, indent=2), encoding="utf-8")

UPDATE_REPO = "f10wey/pc-remote"   # откуда брать обновления (GitHub Releases)
try:
    VERSION = int((RES / "version.txt").read_text().strip())
except (OSError, ValueError):
    VERSION = 0


def mac_address():
    node = uuid.getnode()
    if (node >> 40) & 1:  # случайный адрес — настоящий MAC не найден
        return ""
    return ":".join(f"{(node >> s) & 0xff:02x}" for s in range(40, -1, -8))


MAC = mac_address()
PORT = int(os.environ.get("PCREMOTE_PORT") or CFG["port"])
PIN = str(os.environ.get("PCREMOTE_PIN") or CFG["pin"])
NAME = CFG["name"]

# защита от перебора PIN: после 5 ошибок с одного IP — пауза 60 секунд
_fails = {}

mouse = MouseController()
kb = KeyboardController()

BUTTONS = {"left": Button.left, "right": Button.right, "middle": Button.middle}

KEY_NAMES = [
    "alt", "alt_gr", "backspace", "caps_lock", "cmd", "ctrl", "delete", "down",
    "end", "enter", "esc", "home", "insert", "left", "menu", "page_down",
    "page_up", "print_screen", "right", "shift", "space", "tab", "up",
    "media_play_pause", "media_volume_mute", "media_volume_down",
    "media_volume_up", "media_previous", "media_next",
] + [f"f{i}" for i in range(1, 13)]
SPECIAL = {n: getattr(Key, n) for n in KEY_NAMES if hasattr(Key, n)}
SPECIAL.update({"win": Key.cmd, "del": Key.delete, "escape": Key.esc, "return": Key.enter})

# Чтобы Ctrl+C работал и при украинской/русской раскладке на телефоне
CYR2LAT = dict(zip(
    "йцукенгшщзхъфывапролджэячсмитьбюіїєё",
    "qwertyuiop[]asdfghjkl;'zxcvbnm,.s]'`",
))


def resolve_key(name, for_combo=False):
    name = str(name)
    low = name.lower()
    if low in SPECIAL:
        return SPECIAL[low]
    if len(name) != 1:
        return None
    if not for_combo:
        return KeyCode.from_char(name)
    c = CYR2LAT.get(low, low)
    # Для сочетаний на Windows жмём физическую клавишу (VK-код),
    # иначе Ctrl+C не сработает при не-латинской раскладке.
    if sys.platform == "win32" and (c.isascii() and c.isalnum()):
        return KeyCode.from_vk(ord(c.upper()))
    return KeyCode.from_char(c)


def tap(key, n=1):
    for _ in range(max(1, min(int(n), 50))):
        kb.press(key)
        kb.release(key)


def combo(names):
    keys = [resolve_key(n, for_combo=True) for n in names]
    if not keys or any(k is None for k in keys):
        return
    for k in keys:
        kb.press(k)
    for k in reversed(keys):
        kb.release(k)


def type_text(s):
    parts = str(s)[:5000].split("\n")
    for i, part in enumerate(parts):
        if part:
            kb.type(part)
        if i < len(parts) - 1:
            tap(Key.enter)


# ---------- экран ----------
_tl = threading.local()
MON = {"left": 0, "top": 0, "width": 1920, "height": 1080}


def _sct():
    s = getattr(_tl, "sct", None)
    if s is None:
        s = _tl.sct = getattr(mss, "MSS", None)() if hasattr(mss, "MSS") else mss.mss()
    return s


def refresh_monitor():
    global MON
    if HAVE_SCREEN:
        MON = dict(_sct().monitors[1])  # основной монитор


def grab_jpeg(max_w=1280, quality=60):
    s = _sct()
    mon = s.monitors[1]
    MON.update(mon)
    shot = s.grab(mon)
    im = Image.frombytes("RGB", shot.size, shot.bgra, "raw", "BGRX")
    scale = 1.0
    if im.width > max_w:
        scale = max_w / im.width
        im = im.resize((max_w, int(im.height * scale)), Image.BILINEAR, reducing_gap=2.0)
    # рисуем курсор, его на скриншоте нет
    try:
        mx, my = mouse.position
        x, y = (mx - mon["left"]) * scale, (my - mon["top"]) * scale
        r = max(4, int(8 * scale + 2))
        d = ImageDraw.Draw(im)
        d.ellipse((x - r, y - r, x + r, y + r), outline=(255, 255, 255), width=3)
        d.ellipse((x - r + 2, y - r + 2, x + r - 2, y + r - 2), outline=(255, 40, 40), width=2)
    except Exception:
        pass
    buf = io.BytesIO()
    im.save(buf, "JPEG", quality=quality)
    return buf.getvalue()


# ---------- питание ----------
if sys.platform == "win32":
    POWER = {
        "lock": ["rundll32.exe", "user32.dll,LockWorkStation"],
        "sleep": ["rundll32.exe", "powrprof.dll,SetSuspendState", "0,1,0"],
        "shutdown": ["shutdown", "/s", "/t", "5"],
        "restart": ["shutdown", "/r", "/t", "5"],
        "cancel": ["shutdown", "/a"],
    }
elif sys.platform == "darwin":
    POWER = {
        "lock": ["pmset", "displaysleepnow"],
        "sleep": ["pmset", "sleepnow"],
        "shutdown": ["osascript", "-e", 'tell app "System Events" to shut down'],
        "restart": ["osascript", "-e", 'tell app "System Events" to restart'],
    }
else:
    POWER = {
        "lock": ["loginctl", "lock-session"],
        "sleep": ["systemctl", "suspend"],
        "shutdown": ["systemctl", "poweroff"],
        "restart": ["systemctl", "reboot"],
    }


# ---------- обработка команд ----------
class Conn:
    def __init__(self):
        self.rx = self.ry = 0.0
        self.held = set()
        self.audio = None
        self.gamepad = None

    def release_all(self):
        if self.audio:
            self.audio.stop()
            self.audio = None
        if self.gamepad:
            self.gamepad.release()
            self.gamepad = None
        for b in list(self.held):
            try:
                mouse.release(BUTTONS[b])
            except Exception:
                pass
        self.held.clear()


def handle(c: Conn, m: dict):
    t = m.get("t")
    if t == "move":
        c.rx += float(m.get("dx", 0))
        c.ry += float(m.get("dy", 0))
        ix, iy = int(c.rx), int(c.ry)
        c.rx -= ix
        c.ry -= iy
        if ix or iy:
            mouse.move(ix, iy)
    elif t == "click":
        b = m.get("b", "left")
        if b in BUTTONS:
            mouse.click(BUTTONS[b], max(1, min(int(m.get("n", 1)), 3)))
    elif t == "down":
        b = m.get("b", "left")
        if b in BUTTONS and b not in c.held:
            mouse.press(BUTTONS[b])
            c.held.add(b)
    elif t == "up":
        b = m.get("b", "left")
        if b in BUTTONS:
            mouse.release(BUTTONS[b])
            c.held.discard(b)
    elif t == "scroll":
        mouse.scroll(int(m.get("dx", 0)), int(m.get("dy", 0)))
    elif t == "abs":
        x = min(max(float(m.get("x", 0)), 0.0), 1.0)
        y = min(max(float(m.get("y", 0)), 0.0), 1.0)
        mouse.position = (
            int(MON["left"] + x * (MON["width"] - 1)),
            int(MON["top"] + y * (MON["height"] - 1)),
        )
    elif t == "key":
        k = resolve_key(m.get("k", ""))
        if k is not None:
            tap(k, m.get("n", 1))
    elif t == "combo":
        combo(m.get("k", []))
    elif t == "type":
        type_text(m.get("s", ""))
    elif t == "power":
        cmd = POWER.get(m.get("a"))
        if cmd:
            print(f"[power] {m.get('a')}")
            subprocess.Popen(cmd)
    elif t == "clip_set":
        if pyperclip:
            pyperclip.copy(str(m.get("s", ""))[:100000])
    elif t == "url":
        u = str(m.get("u", "")).strip()
        if u and "://" not in u:
            u = "https://" + u
        if u.startswith(("http://", "https://")):
            webbrowser.open(u)


async def live_loop(ws, fps, w, q):
    loop = asyncio.get_running_loop()
    period = 1.0 / fps
    try:
        while not ws.closed:
            t0 = loop.time()
            data = await asyncio.to_thread(grab_jpeg, w, q)
            await ws.send_bytes(b"\x01" + data)
            await asyncio.sleep(max(0.0, period - (loop.time() - t0)))
    except asyncio.CancelledError:
        raise
    except Exception as e:
        print("screen error:", e)


CLIENTS = set()


def is_remote(request):
    """Запрос пришёл из интернета через туннель Cloudflare."""
    return request.remote in ("127.0.0.1", "::1") and "Cf-Connecting-Ip" in request.headers


def client_ip(request):
    return request.headers.get("Cf-Connecting-Ip", request.remote) if is_remote(request) else request.remote


def check_pin(request):
    """'ok' | 'bad' | 'locked'. После 5 ошибок с одного IP — пауза 60 секунд.
    Из интернета пускаем только по длинному ключу remote_key, PIN там не работает."""
    peer = client_ip(request)
    n, until = _fails.get(peer, (0, 0.0))
    if until > time.time():
        return "locked"
    secret = CFG["remote_key"] if is_remote(request) else PIN
    if is_remote(request) and not CFG.get("remote"):
        return "bad"
    if not secrets.compare_digest(request.query.get("pin", ""), secret):
        n += 1
        _fails[peer] = (0, time.time() + 60) if n >= 5 else (n, 0.0)
        print(f"[!] неверный PIN от {peer}")
        return "bad"
    _fails.pop(peer, None)
    return "ok"


async def ws_handler(request):
    ws = web.WebSocketResponse(heartbeat=15, max_msg_size=1 << 20)
    await ws.prepare(request)
    sock = request.transport.get_extra_info("socket") if request.transport else None
    if sock is not None:
        try:
            sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        except OSError:
            pass
    peer = request.remote
    auth = check_pin(request)
    if auth != "ok":
        await ws.close(code=4029 if auth == "locked" else 4003, message=auth.encode())
        return ws
    CLIENTS.add(ws)

    print(f"[+] подключился {peer}")
    conn = Conn()
    live_task = None
    await ws.send_json({
        "t": "hello", "screen": HAVE_SCREEN, "os": sys.platform,
        "host": NAME, "id": CFG["id"], "version": VERSION, "via": "internet" if is_remote(request) else "lan",
        "remote": TUNNEL.info() if TUNNEL else None,
    })
    try:
        async for msg in ws:
            if msg.type != WSMsgType.TEXT:
                continue
            try:
                m = json.loads(msg.data)
            except ValueError:
                continue
            if m.get("t") == "live":
                if live_task:
                    live_task.cancel()
                    live_task = None
                if m.get("on") and HAVE_SCREEN:
                    fps = min(max(float(m.get("fps", 5)), 0.5), 20)
                    w = min(max(int(m.get("w", 1280)), 320), 2560)
                    q = min(max(int(m.get("q", 60)), 20), 90)
                    live_task = asyncio.create_task(live_loop(ws, fps, w, q))
                continue
            if m.get("t") in features.HANDLED:
                try:
                    reply = await features.handle(m["t"], m, ws, conn)
                    if reply:
                        await ws.send_json(reply)
                except Exception as e:
                    print("feature error:", m.get("t"), e)
                    await ws.send_json({"t": "error", "s": str(e)[:200]})
                continue
            if m.get("t") in ("remote_set", "remote_get"):
                if m.get("t") == "remote_set":
                    set_remote(bool(m.get("on")))
                await ws.send_json({"t": "remote", **TUNNEL.info()})
                continue
            if m.get("t") == "ping":
                await ws.send_json({"t": "pong", "ts": m.get("ts")})
                continue
            if m.get("t") == "clip_get":
                text = ""
                if pyperclip:
                    try:
                        text = await asyncio.to_thread(pyperclip.paste)
                    except Exception as e:
                        print("clipboard:", e)
                await ws.send_json({"t": "clip", "s": text[:100000]})
                continue
            try:
                handle(conn, m)
            except Exception as e:
                print("error:", e)
    finally:
        CLIENTS.discard(ws)
        if live_task:
            live_task.cancel()
        conn.release_all()
        print(f"[-] отключился {peer}")
    return ws


async def index(request):
    return web.FileResponse(RES / "index.html", headers={"Cache-Control": "no-cache"})


STATIC_EXT = {".js": "application/javascript", ".css": "text/css", ".png": "image/png", ".svg": "image/svg+xml"}


async def static(request):
    name = os.path.basename(request.match_info["name"])
    path = RES / name
    if path.suffix not in STATIC_EXT or not path.is_file():
        raise web.HTTPNotFound()
    return web.FileResponse(path, headers={"Cache-Control": "no-cache", "Content-Type": STATIC_EXT[path.suffix]})


def _require_pin(request):
    auth = check_pin(request)
    if auth == "locked":
        raise web.HTTPTooManyRequests(text="too many attempts")
    if auth != "ok":
        raise web.HTTPForbidden(text="bad pin")


async def upload(request):
    """Файл с телефона: POST /upload?pin=..&name=.. , тело — содержимое файла."""
    _require_pin(request)
    name = features.safe_name(request.query.get("name", "file"))
    dest = features.unique_path(features.UPLOAD_DIR, name)
    size = 0
    with open(dest, "wb") as f:
        async for chunk in request.content.iter_chunked(1 << 16):
            f.write(chunk)
            size += len(chunk)
    print(f"[file] принят {dest.name} ({size} байт)")
    return web.json_response({"ok": True, "name": dest.name, "path": str(dest), "size": size},
                             headers={"Access-Control-Allow-Origin": "*"})


async def download(request):
    _require_pin(request)
    path = Path(request.query.get("path", ""))
    if not path.is_file():
        raise web.HTTPNotFound(text="file not found")
    from urllib.parse import quote
    return web.FileResponse(path, headers={
        "Content-Disposition": f"attachment; filename*=UTF-8''{quote(path.name)}"})


async def api_cmd(request):
    """Простые команды для виджета: /api/cmd?pin=..&t=key&k=media_play_pause"""
    _require_pin(request)
    m = dict(request.query)
    m.pop("pin", None)
    if m.get("t") in ("key", "combo", "power", "click", "type"):
        if m.get("t") == "combo":
            m["k"] = m.get("k", "").split("+")
        handle(Conn(), m)
        return web.json_response({"ok": True})
    raise web.HTTPBadRequest(text="unsupported")


async def api_notify(request):
    """Уведомление на телефон: POST /api/notify?pin=..  {"title": "...", "text": "..."}"""
    _require_pin(request)
    try:
        data = await request.json()
    except Exception:
        data = {"text": await request.text()}
    msg = {"t": "notify", "title": str(data.get("title", NAME))[:100], "text": str(data.get("text", ""))[:500]}
    for c in list(CLIENTS):
        try:
            await c.send_json(msg)
        except Exception:
            pass
    return web.json_response({"ok": True, "delivered": len(CLIENTS)})


async def info(request):
    return web.json_response(
        {"app": "pcremote", "id": CFG["id"], "name": NAME, "port": PORT, "mac": MAC, "version": VERSION},
        headers={"Access-Control-Allow-Origin": "*"},
    )


class Discovery(asyncio.DatagramProtocol):
    """Отвечает телефону, который ищет компьютеры в сети."""

    def connection_made(self, transport):
        self.transport = transport

    def datagram_received(self, data, addr):
        if data.strip() == b"PCREMOTE_DISCOVER":
            reply = json.dumps({"app": "pcremote", "id": CFG["id"], "name": NAME, "port": PORT, "mac": MAC})
            self.transport.sendto(reply.encode(), addr)


# ---------- автообновление ----------
_update_lock = threading.Lock()
update_state = {"latest": 0, "status": ""}


def _http_json(url):
    import urllib.request
    req = urllib.request.Request(url, headers={"User-Agent": "pcremote", "Accept": "application/vnd.github+json"})
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.loads(r.read().decode())


def check_update(apply=True):
    """Проверяет GitHub Releases. Если есть новая версия — скачивает и перезапускается."""
    if not _update_lock.acquire(blocking=False):
        return
    try:
        rel = _http_json(f"https://api.github.com/repos/{UPDATE_REPO}/releases/latest")
        latest = int(str(rel.get("tag_name", "0")).rsplit(".", 1)[-1].lstrip("v") or 0)
        update_state["latest"] = latest
        if latest <= VERSION:
            update_state["status"] = "Последняя версия"
            return
        want = "PCRemote-Windows.zip" if FROZEN else "pc-remote.zip"
        asset = next((a for a in rel.get("assets", []) if a["name"] == want), None)
        if not asset:
            return
        update_state["status"] = f"Найдена версия {latest}"
        print(f"[update] {VERSION} -> {latest}")
        if apply:
            apply_update(asset["browser_download_url"])
    except Exception as e:
        update_state["status"] = "Не удалось проверить"
        print("[update] ошибка:", e)
    finally:
        _update_lock.release()


def apply_update_frozen(url):
    """Обновление exe-версии: качаем архив, распаковываем во временную папку,
    после выхода программы bat-файл копирует файлы на место и запускает её снова."""
    import tempfile
    import urllib.request
    import zipfile
    tmp = Path(tempfile.mkdtemp(prefix="pcremote_"))
    zpath = tmp / "u.zip"
    urllib.request.urlretrieve(url, zpath)
    with zipfile.ZipFile(zpath) as z:
        z.extractall(tmp / "x")
    src = tmp / "x"
    inner = [d for d in src.iterdir() if d.is_dir() and (d / "PCRemote.exe").exists()]
    if inner:
        src = inner[0]
    if not (src / "PCRemote.exe").exists():
        raise RuntimeError("в архиве нет PCRemote.exe")
    bat = tmp / "update.bat"
    bat.write_text(
        "@echo off\r\n"
        f"ping 127.0.0.1 -n 3 >nul\r\n"
        f'robocopy "{src}" "{HERE}" /E /R:5 /W:1 /NFL /NDL /NJH /NJS /NP >nul\r\n'
        f'start "" "{HERE / "PCRemote.exe"}" --wait-port\r\n'
        f'rmdir /s /q "{tmp}"\r\n', encoding="oem", errors="replace")
    subprocess.Popen(["cmd", "/c", str(bat)], creationflags=0x08000000 | 0x00000008)
    print("[update] установка после выхода")
    os._exit(0)


def apply_update(url):
    if FROZEN:
        return apply_update_frozen(url)
    import shutil
    import tempfile
    import urllib.request
    import zipfile
    tmp = Path(tempfile.mkdtemp(prefix="pcremote_"))
    zpath = tmp / "u.zip"
    urllib.request.urlretrieve(url, zpath)
    with zipfile.ZipFile(zpath) as z:
        z.extractall(tmp / "x")
    src = tmp / "x"
    if (src / "pc").is_dir():
        src = src / "pc"
    if not (src / "server.py").exists():
        raise RuntimeError("в архиве нет server.py")
    old_req = (HERE / "requirements.txt").read_bytes() if (HERE / "requirements.txt").exists() else b""
    for f in src.iterdir():
        if f.name in ("config.json",):
            continue
        if f.is_dir():
            shutil.copytree(f, HERE / f.name, dirs_exist_ok=True)
        else:
            shutil.copy2(f, HERE / f.name)
    if (HERE / "requirements.txt").read_bytes() != old_req:
        subprocess.run([sys.executable, "-m", "pip", "install", "-q", "-r", str(HERE / "requirements.txt")],
                       creationflags=0x08000000 if sys.platform == "win32" else 0)  # без окна
    shutil.rmtree(tmp, ignore_errors=True)
    print("[update] установлено, перезапуск")
    restart()


def restart():
    args = [a for a in sys.argv[1:] if a != "--wait-port"] + ["--wait-port"]
    cmd = [sys.executable] if FROZEN else [sys.executable, str(HERE / "server.py")]
    subprocess.Popen(cmd + args, cwd=HERE,
                     creationflags=0x00000008 if sys.platform == "win32" else 0)
    os._exit(0)


def update_loop(apply=True):
    time.sleep(20)
    while True:
        check_update(apply)
        time.sleep(6 * 3600)


def local_ip():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("10.255.255.255", 1))
        return s.getsockname()[0]
    except Exception:
        return "127.0.0.1"
    finally:
        s.close()


def phone_url():
    return f"http://{local_ip()}:{PORT}/?pin={PIN}"


async def serve(stop_event: asyncio.Event):
    app = web.Application(client_max_size=1 << 20)
    app.router.add_get("/", index)
    app.router.add_get("/ws", ws_handler)
    app.router.add_get("/info", info)
    app.router.add_get("/static/{name}", static)
    app.router.add_post("/upload", upload)
    app.router.add_get("/download", download)
    app.router.add_get("/api/cmd", api_cmd)
    app.router.add_post("/api/notify", api_notify)
    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, "0.0.0.0", PORT)
    await site.start()
    loop = asyncio.get_running_loop()
    transport = None
    try:
        transport, _ = await loop.create_datagram_endpoint(
            Discovery, local_addr=("0.0.0.0", DISCOVERY_PORT), allow_broadcast=True)
    except OSError as e:
        print("Поиск в сети недоступен:", e)
    try:
        await stop_event.wait()
    finally:
        if transport:
            transport.close()
        await runner.cleanup()


TUNNEL = None
TRAY_ICON = None

RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"


def autostart_cmd():
    if FROZEN:
        return f'"{sys.executable}"'
    pyw = Path(sys.executable).with_name("pythonw.exe")
    return f'"{pyw if pyw.exists() else sys.executable}" "{HERE / "server.py"}"'


def autostart_enabled():
    if sys.platform != "win32":
        return False
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY) as k:
            winreg.QueryValueEx(k, "PCRemote")
            return True
    except OSError:
        return False


def set_autostart(on):
    import winreg
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, RUN_KEY) as k:
        if on:
            winreg.SetValueEx(k, "PCRemote", 0, winreg.REG_SZ, autostart_cmd())
        else:
            try:
                winreg.DeleteValue(k, "PCRemote")
            except OSError:
                pass
    if TRAY_ICON:
        TRAY_ICON.update_menu()


def on_tunnel_change(loop):
    if TRAY_ICON:
        try:
            TRAY_ICON.update_menu()
        except Exception:
            pass
    if loop.is_running():
        asyncio.run_coroutine_threadsafe(broadcast_remote(), loop)


def set_remote(on):
    CFG["remote"] = on
    save_config(CFG)
    if on:
        TUNNEL.start()
    else:
        TUNNEL.stop()


async def broadcast_remote():
    for c in list(CLIENTS):
        try:
            await c.send_json({"t": "remote", **TUNNEL.info()})
        except Exception:
            pass


def port_busy():
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        return s.connect_ex(("127.0.0.1", PORT)) == 0


def show_qr():
    """Открывает картинку с QR-кодом для подключения."""
    try:
        import qrcode
        path = HERE / "qr.png"
        img = qrcode.make(phone_url())
        img.save(path)
        if sys.platform == "win32":
            os.startfile(path)
        else:
            webbrowser.open(path.as_uri())
    except Exception as e:
        print("QR error:", e)


def make_icon():
    im = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((4, 8, 60, 46), 6, fill=(79, 140, 255))
    d.rectangle((10, 14, 54, 40), fill=(15, 17, 21))
    d.rectangle((26, 46, 38, 54), fill=(79, 140, 255))
    d.rounded_rectangle((16, 52, 48, 58), 3, fill=(79, 140, 255))
    d.polygon([(28, 20), (28, 36), (32, 32), (36, 38), (38, 37), (35, 31), (40, 31)], fill=(255, 255, 255))
    return im


def run_tray(stop):
    def on_quit(icon, item):
        stop()
        icon.stop()

    def open_folder(icon, item):
        if sys.platform == "win32":
            os.startfile(HERE)

    menu = pystray.Menu(
        pystray.MenuItem(f"{NAME} · PIN {PIN}", lambda i, it: None, enabled=False),
        pystray.MenuItem(f"{local_ip()}:{PORT}", lambda i, it: None, enabled=False),
        pystray.Menu.SEPARATOR,
        pystray.MenuItem("Показать QR-код", lambda i, it: show_qr(), default=True),
        pystray.MenuItem("Доступ из интернета", lambda i, it: set_remote(not CFG.get("remote")),
                         checked=lambda it: bool(CFG.get("remote"))),
        pystray.MenuItem(lambda it: f"   Интернет: {TUNNEL.status if TUNNEL else '—'}", lambda i, it: None,
                         enabled=False, visible=lambda it: bool(CFG.get("remote"))),
        pystray.MenuItem("Запускать вместе с Windows", lambda i, it: set_autostart(not autostart_enabled()),
                         checked=lambda it: autostart_enabled(), visible=sys.platform == "win32"),
        pystray.MenuItem("Открыть папку (config.json)", open_folder),
        pystray.MenuItem(f"Проверить обновления (v{VERSION})",
                         lambda i, it: threading.Thread(target=check_update, daemon=True).start()),
        pystray.MenuItem("Выход", on_quit),
    )
    global TRAY_ICON
    TRAY_ICON = pystray.Icon("pcremote", make_icon(), f"PC Remote - PIN {PIN}", menu)
    TRAY_ICON.run()


def message_box(text):
    if sys.platform == "win32":
        try:
            import ctypes
            ctypes.windll.user32.MessageBoxW(None, text, "PC Remote", 0x40)
            return
        except Exception:
            pass
    print(text)


def cli_notify(args):
    """PCRemote.exe --notify "Заголовок" "Текст" — уведомление на телефон."""
    import urllib.request
    args = args or ["Привет с ПК!"]
    title, text = (args[0], " ".join(args[1:])) if len(args) > 1 else (NAME, args[0])
    req = urllib.request.Request(f"http://127.0.0.1:{PORT}/api/notify?pin={PIN}",
                                 data=json.dumps({"title": title, "text": text}).encode(),
                                 headers={"Content-Type": "application/json"})
    urllib.request.urlopen(req, timeout=5).read()


def main():
    if "--notify" in sys.argv:
        try:
            cli_notify(sys.argv[sys.argv.index("--notify") + 1:])
        except Exception as e:
            print("notify:", e)
        return
    features.setup(res=RES, frozen=FROZEN, get_config=get_config, save_config=save_config, combo=combo, type_text=type_text,
                   resolve_key=resolve_key, kb=kb, mouse=mouse, Button=Button)
    console = "--console" in sys.argv or not HAVE_TRAY
    if "--wait-port" in sys.argv:  # после обновления ждём, пока старый процесс освободит порт
        for _ in range(30):
            if not port_busy():
                break
            time.sleep(0.5)
    if port_busy():
        msg = f"PC Remote уже запущен (порт {PORT} занят). Значок — в трее у часов."
        message_box(msg) if FROZEN else print(msg)
        return

    refresh_monitor()
    url = phone_url()
    print("=" * 52)
    print(f"  PC Remote v{VERSION} запущен ({time.strftime('%Y-%m-%d %H:%M')})")
    print(f"  Имя ПК: {NAME}")
    print(f"  Адрес:  {url}")
    print(f"  PIN:    {PIN}   (поменять можно в config.json)")
    if not HAVE_SCREEN:
        print("  (трансляция экрана выключена: pip install mss Pillow)")
    print("=" * 52)
    if console:
        try:
            import qrcode
            qr = qrcode.QRCode(border=1)
            qr.add_data(url)
            qr.print_ascii(invert=True)
        except Exception:
            pass
        print("Ctrl+C — остановить\n")

    if "--no-update" not in sys.argv:
        threading.Thread(target=update_loop, args=(not console,), daemon=True).start()

    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)

    global TUNNEL
    TUNNEL = tunnel_mod.Tunnel(HERE, PORT, CFG, on_change=lambda: on_tunnel_change(loop))
    if CFG.get("remote"):
        TUNNEL.start()
    stop_event = asyncio.Event()

    if console:
        try:
            loop.run_until_complete(serve(stop_event))
        except KeyboardInterrupt:
            pass
        return

    # сервер в фоне, значок в трее в главном потоке
    t = threading.Thread(target=lambda: loop.run_until_complete(serve(stop_event)), daemon=True)
    t.start()
    try:
        run_tray(lambda: loop.call_soon_threadsafe(stop_event.set))
        t.join(timeout=3)
    except Exception as e:
        print("Трей недоступен, работаю без значка:", e)
        t.join()


if __name__ == "__main__":
    main()
