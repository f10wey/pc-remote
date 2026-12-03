"""
Дополнительные функции PC Remote: система, процессы, громкость, яркость,
таймер выключения, свои кнопки, файлы, звук с ПК, геймпад.

Каждая функция необязательна: если нужной библиотеки нет, клиент получит
понятное сообщение, а остальное продолжит работать.
"""
import asyncio
import json
import os
import shutil
import string
import subprocess
import sys
import threading
import time
from pathlib import Path

WIN = sys.platform == "win32"
NO_WINDOW = 0x08000000 if WIN else 0

try:
    import psutil
except ImportError:
    psutil = None

# заполняется из server.py через setup()
CTX = {}


def setup(**kw):
    CTX.update(kw)


def isolated(fn, *args):
    """Выполняет fn в отдельном новом потоке.
    soundcard, pycaw и WMI (яркость) по-разному инициализируют COM в потоке и мешают друг другу,
    поэтому каждый вызов получает «чистый» поток."""
    box = {}

    def run():
        try:
            box["r"] = fn(*args)
        except BaseException as e:  # noqa: BLE001
            box["e"] = e

    t = threading.Thread(target=run, daemon=True)
    t.start()
    t.join(30)
    if "e" in box:
        raise box["e"]
    return box.get("r")


def _com():
    """COM нужно инициализировать в каждом потоке, где работаем с pycaw."""
    if WIN:
        try:
            import comtypes
            comtypes.CoInitialize()
        except Exception:
            pass


# ---------------------------------------------------------------- система
_net_prev = {"t": 0.0, "sent": 0, "recv": 0}
_gpu_cache = {"t": 0.0, "data": None}


def _gpu():
    if time.time() - _gpu_cache["t"] < 3:
        return _gpu_cache["data"]
    data = None
    exe = shutil.which("nvidia-smi")
    if exe:
        try:
            out = subprocess.run(
                [exe, "--query-gpu=name,utilization.gpu,temperature.gpu,memory.used,memory.total",
                 "--format=csv,noheader,nounits"],
                capture_output=True, text=True, timeout=3, creationflags=NO_WINDOW).stdout.strip()
            name, util, temp, mu, mt = [x.strip() for x in out.splitlines()[0].split(",")]
            data = {"name": name, "util": float(util), "temp": float(temp),
                    "mem_used": float(mu), "mem_total": float(mt)}
        except Exception:
            data = None
    _gpu_cache.update(t=time.time(), data=data)
    return data


def sys_stats():
    if not psutil:
        return {"error": "Нужна библиотека psutil"}
    vm = psutil.virtual_memory()
    sysdrive = (os.environ.get("SystemDrive", "C:") + "\\") if WIN else "/"
    du = psutil.disk_usage(sysdrive)
    now = time.time()
    io = psutil.net_io_counters()
    dt = now - _net_prev["t"] if _net_prev["t"] else 0
    up = (io.bytes_sent - _net_prev["sent"]) / dt if dt else 0
    down = (io.bytes_recv - _net_prev["recv"]) / dt if dt else 0
    _net_prev.update(t=now, sent=io.bytes_sent, recv=io.bytes_recv)
    res = {
        "cpu": psutil.cpu_percent(interval=None),
        "cores": psutil.cpu_percent(interval=None, percpu=True),
        "freq": (psutil.cpu_freq().current if psutil.cpu_freq() else 0),
        "ram_used": vm.used, "ram_total": vm.total, "ram": vm.percent,
        "disk_used": du.used, "disk_total": du.total, "disk": du.percent,
        "net_up": up, "net_down": down,
        "uptime": now - psutil.boot_time(),
        "gpu": _gpu(),
    }
    try:
        b = psutil.sensors_battery()
        if b:
            res["battery"] = {"percent": b.percent, "plugged": b.power_plugged}
    except Exception:
        pass
    return res


# ---------------------------------------------------------------- процессы
PROTECTED = {"system", "system idle process", "registry", "smss.exe", "csrss.exe", "wininit.exe",
             "services.exe", "lsass.exe", "winlogon.exe", "svchost.exe", "dwm.exe", "fontdrvhost.exe",
             "memory compression", "secure system", "lsaiso.exe"}


def procs():
    if not psutil:
        return {"error": "Нужна библиотека psutil"}
    me = os.getpid()
    groups = {}
    for p in psutil.process_iter(["pid", "name", "memory_info"]):
        try:
            name = p.info["name"] or "?"
            if p.info["pid"] in (0, me) or name.lower() in PROTECTED:
                continue
            g = groups.setdefault(name, {"name": name, "count": 0, "mem": 0})
            g["count"] += 1
            g["mem"] += p.info["memory_info"].rss if p.info["memory_info"] else 0
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            pass
    items = sorted(groups.values(), key=lambda g: -g["mem"])[:60]
    return {"items": items}


def kill(name):
    if not psutil:
        return {"error": "Нужна библиотека psutil"}
    if not name or name.lower() in PROTECTED:
        return {"error": "Этот процесс закрывать нельзя"}
    n = 0
    for p in psutil.process_iter(["name"]):
        if p.info["name"] == name and p.pid != os.getpid():
            try:
                p.kill()
                n += 1
            except Exception:
                pass
    return {"ok": True, "killed": n}


# ---------------------------------------------------------------- громкость
def _endpoint():
    from pycaw.pycaw import AudioUtilities, IAudioEndpointVolume
    dev = AudioUtilities.GetSpeakers()
    ev = getattr(dev, "EndpointVolume", None)  # новые версии pycaw
    if ev is not None:
        return ev
    from ctypes import POINTER, cast
    from comtypes import CLSCTX_ALL
    iface = dev.Activate(IAudioEndpointVolume._iid_, CLSCTX_ALL, None)
    return cast(iface, POINTER(IAudioEndpointVolume))


def vol_list():
    if not WIN:
        return {"error": "Только для Windows"}
    try:
        _com()
        from pycaw.pycaw import AudioUtilities
    except ImportError:
        return {"error": "Нужна библиотека pycaw"}
    ep = _endpoint()
    res = {"master": round(ep.GetMasterVolumeLevelScalar() * 100), "mute": bool(ep.GetMute()), "apps": []}
    seen = {}
    for s in AudioUtilities.GetAllSessions():
        try:
            name = s.Process.name() if s.Process else "Системные звуки"
            v = s.SimpleAudioVolume
            if name in seen:
                continue
            seen[name] = True
            res["apps"].append({"name": name, "vol": round(v.GetMasterVolume() * 100), "mute": bool(v.GetMute())})
        except Exception:
            pass
    res["apps"].sort(key=lambda a: a["name"].lower())
    return res


def vol_set(m):
    if not WIN:
        return {"error": "Только для Windows"}
    _com()
    from pycaw.pycaw import AudioUtilities
    app = m.get("app")
    vol = m.get("vol")
    mute = m.get("mute")
    if not app:
        ep = _endpoint()
        if vol is not None:
            ep.SetMasterVolumeLevelScalar(max(0.0, min(1.0, float(vol) / 100)), None)
        if mute is not None:
            ep.SetMute(1 if mute else 0, None)
        return None
    for s in AudioUtilities.GetAllSessions():
        try:
            name = s.Process.name() if s.Process else "Системные звуки"
            if name != app:
                continue
            v = s.SimpleAudioVolume
            if vol is not None:
                v.SetMasterVolume(max(0.0, min(1.0, float(vol) / 100)), None)
            if mute is not None:
                v.SetMute(1 if mute else 0, None)
        except Exception:
            pass
    return None


# ---------------------------------------------------------------- яркость
def brightness_get():
    try:
        import screen_brightness_control as sbc
        vals = sbc.get_brightness()
        return {"value": int(vals[0]) if vals else None}
    except ImportError:
        return {"error": "Нужна библиотека screen-brightness-control"}
    except Exception:
        return {"error": "Монитор не поддерживает управление яркостью"}


def brightness_set(v):
    try:
        import screen_brightness_control as sbc
        sbc.set_brightness(max(0, min(100, int(v))))
    except Exception as e:
        print("brightness:", e)


# ---------------------------------------------------------------- таймер выключения
_timer = {"end": 0.0, "action": ""}


def timer_set(minutes, action="shutdown"):
    secs = max(10, int(float(minutes) * 60))
    if WIN:
        subprocess.run(["shutdown", "/a"], creationflags=NO_WINDOW, capture_output=True)
        flag = "/r" if action == "restart" else "/s"
        subprocess.run(["shutdown", flag, "/t", str(secs)], creationflags=NO_WINDOW, capture_output=True)
    else:
        subprocess.run(["shutdown", "-c"], capture_output=True)
        subprocess.run(["shutdown", "-r" if action == "restart" else "-h", f"+{max(1, secs // 60)}"],
                       capture_output=True)
    _timer.update(end=time.time() + secs, action=action)
    return timer_status()


def timer_cancel():
    if WIN:
        subprocess.run(["shutdown", "/a"], creationflags=NO_WINDOW, capture_output=True)
    else:
        subprocess.run(["shutdown", "-c"], capture_output=True)
    _timer.update(end=0.0, action="")
    return timer_status()


def timer_status():
    left = _timer["end"] - time.time()
    return {"left": max(0, int(left)) if _timer["end"] else 0, "action": _timer["action"]}


# ---------------------------------------------------------------- свои кнопки
DEFAULT_BUTTONS = [
    {"name": "Steam", "type": "url", "value": "steam://open/main", "color": "#1b2838"},
    {"name": "Браузер", "type": "url", "value": "https://google.com", "color": "#1a73e8"},
    {"name": "Discord: микрофон", "type": "combo", "value": "ctrl+shift+m", "color": "#5865f2"},
    {"name": "Проводник", "type": "combo", "value": "win+e", "color": "#d4a72c"},
    {"name": "Параметры", "type": "combo", "value": "win+i", "color": "#555c6e"},
    {"name": "Блокнот", "type": "run", "value": "notepad.exe", "color": "#3b8f5e"},
]


def buttons_get():
    cfg = CTX["get_config"]()
    if "buttons" not in cfg:
        cfg["buttons"] = DEFAULT_BUTTONS
        CTX["save_config"](cfg)
    return {"items": cfg["buttons"]}


def buttons_set(items):
    cfg = CTX["get_config"]()
    clean = []
    for b in items[:60]:
        if not isinstance(b, dict):
            continue
        clean.append({
            "name": str(b.get("name", ""))[:40] or "Кнопка",
            "type": b.get("type") if b.get("type") in ("combo", "run", "url", "text", "cmd") else "combo",
            "value": str(b.get("value", ""))[:500],
            "color": str(b.get("color", "#232733"))[:9],
        })
    cfg["buttons"] = clean
    CTX["save_config"](cfg)
    return {"items": clean}


def button_run(b):
    t, v = b.get("type"), str(b.get("value", ""))
    if t == "combo":
        CTX["combo"](v.replace(" ", "").split("+"))
    elif t == "text":
        CTX["type_text"](v)
    elif t == "url":
        if WIN:
            os.startfile(v)
        else:
            import webbrowser
            webbrowser.open(v)
    elif t == "run":
        open_path(v)
    elif t == "cmd":
        subprocess.Popen(v, shell=True, creationflags=NO_WINDOW)


def open_path(p):
    p = os.path.expandvars(os.path.expanduser(p))
    if WIN:
        try:
            os.startfile(p)
        except OSError:
            subprocess.Popen(p, shell=True, creationflags=NO_WINDOW)
    else:
        subprocess.Popen(["xdg-open", p])


# ---------------------------------------------------------------- файлы
UPLOAD_DIR = Path.home() / "Downloads" / "PC Remote"


def files_roots():
    home = Path.home()
    roots = [{"name": "Загрузки", "path": str(home / "Downloads")},
             {"name": "Рабочий стол", "path": str(home / "Desktop")},
             {"name": "Документы", "path": str(home / "Documents")},
             {"name": "Изображения", "path": str(home / "Pictures")},
             {"name": "Видео", "path": str(home / "Videos")},
             {"name": "С телефона", "path": str(UPLOAD_DIR)}]
    roots = [r for r in roots if Path(r["path"]).exists()]
    if WIN:
        for d in string.ascii_uppercase:
            if os.path.exists(f"{d}:\\"):
                roots.append({"name": f"Диск {d}:", "path": f"{d}:\\"})
    else:
        roots.append({"name": "/", "path": "/"})
    return {"roots": roots}


def files_list(path):
    p = Path(path)
    if not p.is_dir():
        return {"error": "Папка не найдена"}
    items = []
    try:
        for e in os.scandir(p):
            try:
                if e.name.startswith(".") or e.name in ("desktop.ini", "Thumbs.db"):
                    continue
                st = e.stat()
                items.append({"name": e.name, "dir": e.is_dir(), "size": 0 if e.is_dir() else st.st_size,
                              "mtime": st.st_mtime})
            except OSError:
                pass
    except PermissionError:
        return {"error": "Нет доступа к папке"}
    items.sort(key=lambda i: (not i["dir"], i["name"].lower()))
    parent = str(p.parent) if p.parent != p else None
    return {"path": str(p), "parent": parent, "items": items[:2000]}


def safe_name(name):
    name = os.path.basename(str(name)).strip().replace("\x00", "")
    for ch in '<>:"/\\|?*':
        name = name.replace(ch, "_")
    return name or "file"


def unique_path(folder: Path, name: str) -> Path:
    folder.mkdir(parents=True, exist_ok=True)
    p = folder / name
    stem, suf = p.stem, p.suffix
    i = 1
    while p.exists():
        p = folder / f"{stem} ({i}){suf}"
        i += 1
    return p


# ---------------------------------------------------------------- звук с ПК
class AudioStream:
    """Захват системного звука (WASAPI loopback) и отправка на телефон."""
    RATE = 48000
    CHUNK = 960  # 20 мс

    def __init__(self, ws, loop):
        self.ws, self.loop = ws, loop
        self.running = False
        self.error = None
        self.pending = 0

    def start(self):
        self.running = True
        threading.Thread(target=self._run, daemon=True).start()

    def stop(self):
        self.running = False

    def _run(self):
        try:
            import numpy as np
            import soundcard as sc
            spk = sc.default_speaker()
            mic = sc.get_microphone(id=str(spk.name), include_loopback=True)
            with mic.recorder(samplerate=self.RATE, channels=2, blocksize=self.CHUNK) as rec:
                while self.running and not self.ws.closed:
                    data = rec.record(numframes=self.CHUNK * 2)  # 40 мс
                    if self.pending > 6:  # телефон не успевает — пропускаем, чтобы не копить задержку
                        continue
                    pcm = (np.clip(data, -1, 1) * 32767).astype("<i2").tobytes()
                    self.pending += 1
                    fut = asyncio.run_coroutine_threadsafe(self.ws.send_bytes(b"\x02" + pcm), self.loop)
                    fut.add_done_callback(self._done)
        except ImportError:
            self.error = "Нужны библиотеки soundcard и numpy"
        except Exception as e:
            self.error = f"Не удалось захватить звук: {e}"
        if self.error:
            print("audio:", self.error)
            asyncio.run_coroutine_threadsafe(
                self.ws.send_json({"t": "audio_err", "s": self.error}), self.loop)

    def _done(self, _):
        self.pending -= 1


# ---------------------------------------------------------------- геймпад
XUSB = {"up": 0x1, "down": 0x2, "left": 0x4, "right": 0x8, "start": 0x10, "back": 0x20,
        "ls": 0x40, "rs": 0x80, "lb": 0x100, "rb": 0x200, "guide": 0x400,
        "a": 0x1000, "b": 0x2000, "x": 0x4000, "y": 0x8000}

# если драйвера нет — эмулируем клавиатурой и мышью (подходит для большинства игр на ПК)
KEYMAP = {"a": "space", "b": "esc", "x": "e", "y": "q", "lb": "1", "rb": "2", "start": "enter",
          "back": "tab", "up": "up", "down": "down", "left": "left", "right": "right",
          "ls": "shift", "rs": "ctrl", "guide": "cmd"}


def vgamepad_available():
    try:
        import vgamepad  # noqa: F401
        return True
    except Exception:
        return False


class Gamepad:
    def __init__(self):
        self.pad = None
        self.mode = "keys"
        try:
            import vgamepad as vg
            self.pad = vg.VX360Gamepad()
            self.mode = "xbox"
        except Exception:
            self.pad = None
        self.held = set()
        self.mouse_l = self.mouse_r = False

    def update(self, m):
        lx, ly = float(m.get("lx", 0)), float(m.get("ly", 0))
        rx, ry = float(m.get("rx", 0)), float(m.get("ry", 0))
        lt, rt = float(m.get("lt", 0)), float(m.get("rt", 0))
        btn = int(m.get("b", 0)) & 0xFFFF
        if self.pad:
            self.pad.report.wButtons = btn
            self.pad.left_joystick_float(x_value_float=lx, y_value_float=-ly)
            self.pad.right_joystick_float(x_value_float=rx, y_value_float=-ry)
            self.pad.left_trigger_float(value_float=lt)
            self.pad.right_trigger_float(value_float=rt)
            self.pad.update()
            return
        # клавиатурный режим
        want = set()
        th = 0.35
        if ly < -th: want.add("w")
        if ly > th: want.add("s")
        if lx < -th: want.add("a")
        if lx > th: want.add("d")
        for name, bit in XUSB.items():
            if btn & bit:
                want.add(KEYMAP[name])
        resolve = CTX["resolve_key"]
        kb = CTX["kb"]
        for k in want - self.held:
            key = resolve(k)
            if key is not None:
                kb.press(key)
        for k in self.held - want:
            key = resolve(k)
            if key is not None:
                kb.release(key)
        self.held = want
        mouse, Button = CTX["mouse"], CTX["Button"]
        if abs(rx) > 0.08 or abs(ry) > 0.08:
            mouse.move(int(rx * abs(rx) * 25), int(ry * abs(ry) * 25))
        for pressed, attr, b in ((rt > 0.5, "mouse_l", Button.left), (lt > 0.5, "mouse_r", Button.right)):
            if pressed != getattr(self, attr):
                (mouse.press if pressed else mouse.release)(b)
                setattr(self, attr, pressed)

    def release(self):
        try:
            if self.pad:
                self.pad.reset()
                self.pad.update()
            else:
                for k in self.held:
                    key = CTX["resolve_key"](k)
                    if key is not None:
                        CTX["kb"].release(key)
                self.held.clear()
                if self.mouse_l:
                    CTX["mouse"].release(CTX["Button"].left)
                if self.mouse_r:
                    CTX["mouse"].release(CTX["Button"].right)
        except Exception:
            pass


def install_vgamepad():
    """Ставит драйвер ViGEmBus. В exe-версии vgamepad уже встроен — запускаем установщик драйвера."""
    if CTX.get("frozen"):
        res = Path(CTX["res"])
        found = sorted(res.rglob("ViGEmBus*.msi"), key=lambda p: "x64" not in p.name)
        if not found:
            return {"error": "Установщик драйвера не найден. Скачай ViGEmBus с github.com/nefarius/ViGEmBus/releases"}
        os.startfile(str(found[0]))
        return {"ok": True, "msg": "На ПК открылся установщик ViGEmBus — заверши его и перезапусти PC Remote."}
    r = subprocess.run([sys.executable, "-m", "pip", "install", "vgamepad"],
                       capture_output=True, text=True, creationflags=NO_WINDOW)
    if r.returncode != 0:
        return {"error": "Не удалось установить: " + (r.stderr or r.stdout)[-300:]}
    return {"ok": True, "msg": "Готово. Если появился установщик ViGEmBus — заверши его и перезапусти PC Remote."}


# ---------------------------------------------------------------- диспетчер сообщений
async def handle(t, m, ws, conn):
    """Возвращает dict-ответ (будет отправлен клиенту) или None."""
    th = asyncio.to_thread
    if t == "sys":
        return {"t": "sys", **(await th(sys_stats))}
    if t == "procs":
        return {"t": "procs", **(await th(procs))}
    if t == "kill":
        return {"t": "kill", **(await th(kill, m.get("name")))}
    if t == "vol_list":
        try:
            return {"t": "vol", **(await th(isolated, vol_list))}
        except Exception as e:
            return {"t": "vol", "error": f"Ошибка громкости: {e}"}
    if t == "vol_set":
        try:
            await th(isolated, vol_set, m)
        except Exception as e:
            print("vol_set:", e)
        return None
    if t == "bright_get":
        return {"t": "bright", **(await th(isolated, brightness_get))}
    if t == "bright_set":
        await th(isolated, brightness_set, m.get("v", 50))
        return None
    if t == "timer_set":
        return {"t": "timer", **(await th(timer_set, m.get("min", 30), m.get("action", "shutdown")))}
    if t == "timer_cancel":
        return {"t": "timer", **(await th(timer_cancel))}
    if t == "timer_get":
        return {"t": "timer", **timer_status()}
    if t == "btn_get":
        return {"t": "btns", **(await th(buttons_get))}
    if t == "btn_set":
        return {"t": "btns", **(await th(buttons_set, m.get("items", [])))}
    if t == "btn_run":
        await th(button_run, m.get("b", {}))
        return None
    if t == "files_roots":
        return {"t": "roots", **(await th(files_roots))}
    if t == "files_list":
        return {"t": "files", **(await th(files_list, m.get("path", str(Path.home()))))}
    if t == "file_open":
        await th(open_path, m.get("path", ""))
        return None
    if t == "audio":
        if conn.audio:
            conn.audio.stop()
            conn.audio = None
        if m.get("on"):
            conn.audio = AudioStream(ws, asyncio.get_running_loop())
            conn.audio.start()
        return None
    if t == "gp":
        if conn.gamepad is None:
            conn.gamepad = await th(Gamepad)
            await ws.send_json({"t": "gp_mode", "mode": conn.gamepad.mode})
        await th(conn.gamepad.update, m)
        return None
    if t == "gp_info":
        return {"t": "gp_mode", "mode": "xbox" if await th(vgamepad_available) else "keys"}
    if t == "gp_install":
        return {"t": "gp_install", **(await th(install_vgamepad))}
    return None


HANDLED = {"sys", "procs", "kill", "vol_list", "vol_set", "bright_get", "bright_set", "timer_set",
           "timer_cancel", "timer_get", "btn_get", "btn_set", "btn_run", "files_roots", "files_list",
           "file_open", "audio", "gp", "gp_info", "gp_install"}
