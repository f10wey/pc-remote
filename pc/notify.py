"""Отправить уведомление на телефон (пока открыт пульт).

  notify.bat "Загрузка завершена"
  notify.bat "Заголовок" "Текст"
"""
import json
import sys
import urllib.request
from pathlib import Path

cfg = json.loads((Path(__file__).resolve().parent / "config.json").read_text(encoding="utf-8"))
args = sys.argv[1:] or ["Привет с ПК!"]
title, text = (args[0], " ".join(args[1:])) if len(args) > 1 else (cfg.get("name", "PC Remote"), args[0])
req = urllib.request.Request(
    f"http://127.0.0.1:{cfg.get('port', 8765)}/api/notify?pin={cfg['pin']}",
    data=json.dumps({"title": title, "text": text}).encode(), headers={"Content-Type": "application/json"})
with urllib.request.urlopen(req, timeout=5) as r:
    res = json.loads(r.read())
print("Отправлено на телефонов:", res.get("delivered", 0))
