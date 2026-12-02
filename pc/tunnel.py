"""
Доступ к ПК из интернета без открытия портов и без регистрации.

1. Cloudflare Quick Tunnel (cloudflared) даёт временный адрес https://xxxx.trycloudflare.com,
   который ведёт на локальный сервер PC Remote.
2. Адрес меняется при каждом запуске, поэтому ПК публикует его в секретный канал ntfy.sh
   (имя канала знает только телефон, который хоть раз подключался к ПК дома).
3. Подключения через туннель пускаются только по длинному секретному ключу, не по PIN.
"""
import json
import os
import platform
import re
import subprocess
import sys
import threading
import time
import urllib.request
from pathlib import Path

WIN = sys.platform == "win32"
NO_WINDOW = 0x08000000 if WIN else 0
NTFY = "https://ntfy.sh"


def _binary_url():
    arch = platform.machine().lower()
    if WIN:
        return "https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-windows-amd64.exe"
    if sys.platform == "darwin":
        return None  # на macOS: brew install cloudflared
    a = "arm64" if arch in ("aarch64", "arm64") else "amd64"
    return f"https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-linux-{a}"


class Tunnel:
    def __init__(self, here: Path, port: int, cfg: dict, on_change=None):
        self.here, self.port, self.cfg = here, port, cfg
        self.on_change = on_change or (lambda: None)
        self.proc = None
        self.url = None
        self.status = "выключен"
        self.enabled = False
        self._stop = threading.Event()
        self._thread = None

    # ---------- публичное ----------
    def start(self):
        if self.enabled:
            return
        self.enabled = True
        self._stop.clear()
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()
        threading.Thread(target=self._republish_loop, daemon=True).start()

    def stop(self):
        self.enabled = False
        self._stop.set()
        if self.proc and self.proc.poll() is None:
            self.proc.terminate()
        self.proc = None
        self.url = None
        self._set("выключен")

    def info(self):
        return {"enabled": self.enabled, "url": self.url, "status": self.status,
                "key": self.cfg.get("remote_key"), "topic": self.cfg.get("remote_topic")}

    # ---------- внутреннее ----------
    def _set(self, status):
        self.status = status
        print("[tunnel]", status)
        try:
            self.on_change()
        except Exception:
            pass

    def _exe(self):
        name = "cloudflared.exe" if WIN else "cloudflared"
        local = self.here / "bin" / name
        if local.exists():
            return local
        from shutil import which
        found = which("cloudflared")
        if found:
            return Path(found)
        url = _binary_url()
        if not url:
            raise RuntimeError("установи cloudflared вручную")
        self._set("скачиваю cloudflared (≈ 50 МБ)…")
        local.parent.mkdir(exist_ok=True)
        tmp = local.with_suffix(".part")
        req = urllib.request.Request(url, headers={"User-Agent": "pcremote"})
        with urllib.request.urlopen(req, timeout=60) as r, open(tmp, "wb") as f:
            while True:
                chunk = r.read(1 << 16)
                if not chunk:
                    break
                f.write(chunk)
        tmp.replace(local)
        if not WIN:
            local.chmod(0o755)
        return local

    def _publish(self):
        topic = self.cfg.get("remote_topic")
        if not (topic and self.url):
            return
        body = json.dumps({"app": "pcremote", "id": self.cfg.get("id"), "name": self.cfg.get("name"),
                           "url": self.url, "t": int(time.time())})
        try:
            req = urllib.request.Request(f"{NTFY}/{topic}", data=body.encode(), method="POST",
                                         headers={"User-Agent": "pcremote", "Cache": "yes"})
            urllib.request.urlopen(req, timeout=15).read()
        except Exception as e:
            print("[tunnel] не удалось опубликовать адрес:", e)

    def _republish_loop(self):
        # ntfy хранит сообщения 12 часов — обновляем адрес раз в 4 часа
        while not self._stop.wait(4 * 3600):
            self._publish()

    def _run(self):
        backoff = 5
        while not self._stop.is_set():
            try:
                exe = self._exe()
                self._set("запускаю туннель…")
                self.proc = subprocess.Popen(
                    [str(exe), "tunnel", "--no-autoupdate", "--url", f"http://127.0.0.1:{self.port}"],
                    stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8",
                    errors="replace", creationflags=NO_WINDOW)
                for line in self.proc.stdout:
                    if self._stop.is_set():
                        break
                    m = re.search(r"https://[a-z0-9-]+\.trycloudflare\.com", line)
                    if m and m.group(0) != self.url:
                        self.url = m.group(0)
                        self._set("работает")
                        self._publish()
                        backoff = 5
                if self._stop.is_set():
                    break
                self.url = None
                self._set("туннель упал, перезапуск…")
            except Exception as e:
                self.url = None
                self._set(f"ошибка: {e}")
            if self._stop.wait(backoff):
                break
            backoff = min(backoff * 2, 300)
