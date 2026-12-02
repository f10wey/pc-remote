"""
Установка / удаление автозапуска PC Remote на Windows.

  python autostart.py install    — автозапуск при входе в Windows + правила брандмауэра + запуск сейчас
  python autostart.py uninstall  — убрать автозапуск, остановить сервер, удалить правила
"""
import ctypes
import json
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
SERVER = HERE / "server.py"
RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
VALUE = "PCRemote"
RULE = "PC Remote"


def pythonw():
    p = Path(sys.executable).with_name("pythonw.exe")
    return p if p.exists() else Path(sys.executable)


def port():
    try:
        return int(json.loads((HERE / "config.json").read_text(encoding="utf-8")).get("port", 8765))
    except Exception:
        return 8765


def run_elevated(cmd: str):
    """Запускает cmd от администратора (появится окно UAC). Ждёт завершения."""
    class SEI(ctypes.Structure):
        _fields_ = [("cbSize", ctypes.c_ulong), ("fMask", ctypes.c_ulong), ("hwnd", ctypes.c_void_p),
                    ("lpVerb", ctypes.c_wchar_p), ("lpFile", ctypes.c_wchar_p), ("lpParameters", ctypes.c_wchar_p),
                    ("lpDirectory", ctypes.c_wchar_p), ("nShow", ctypes.c_int), ("hInstApp", ctypes.c_void_p),
                    ("lpIDList", ctypes.c_void_p), ("lpClass", ctypes.c_wchar_p), ("hkeyClass", ctypes.c_void_p),
                    ("dwHotKey", ctypes.c_ulong), ("hIcon", ctypes.c_void_p), ("hProcess", ctypes.c_void_p)]
    sei = SEI()
    sei.cbSize = ctypes.sizeof(sei)
    sei.fMask = 0x40  # SEE_MASK_NOCLOSEPROCESS
    sei.lpVerb = "runas"
    sei.lpFile = "cmd.exe"
    sei.lpParameters = "/c " + cmd
    sei.nShow = 0
    if not ctypes.windll.shell32.ShellExecuteExW(ctypes.byref(sei)):
        return False
    ctypes.windll.kernel32.WaitForSingleObject(sei.hProcess, 30000)
    ctypes.windll.kernel32.CloseHandle(sei.hProcess)
    return True


def firewall(add: bool):
    p = port()
    if add:
        cmd = (f'netsh advfirewall firewall delete rule name="{RULE}" >nul 2>&1 & '
               f'netsh advfirewall firewall add rule name="{RULE}" dir=in action=allow protocol=TCP localport={p} profile=any & '
               f'netsh advfirewall firewall add rule name="{RULE}" dir=in action=allow protocol=UDP localport=8766 profile=any')
    else:
        cmd = f'netsh advfirewall firewall delete rule name="{RULE}"'
    return run_elevated(cmd)


def stop_server():
    ps = ("Get-CimInstance Win32_Process | Where-Object { $_.Name -match '^pythonw?\\.exe$' -and "
          f"$_.CommandLine -like '*{SERVER.name}*' -and $_.CommandLine -like '*{HERE.name}*' }} | "
          "ForEach-Object { Stop-Process -Id $_.ProcessId -Force }")
    subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True)


def install():
    import winreg
    cmdline = f'"{pythonw()}" "{SERVER}"'
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, RUN_KEY) as k:
        winreg.SetValueEx(k, VALUE, 0, winreg.REG_SZ, cmdline)
    print("✔ Автозапуск при входе в Windows включён")

    print("… Разрешаю доступ в брандмауэре (подтверди окно администратора)")
    print("✔ Брандмауэр настроен" if firewall(True) else
          "✖ Брандмауэр не настроен — при первом запуске разреши доступ вручную")

    stop_server()
    time.sleep(1)
    subprocess.Popen([str(pythonw()), str(SERVER)], cwd=HERE,
                     creationflags=0x00000008 | 0x00000200)  # DETACHED_PROCESS | NEW_PROCESS_GROUP
    for _ in range(20):
        time.sleep(0.5)
        if (HERE / "config.json").exists():
            break
    cfg = json.loads((HERE / "config.json").read_text(encoding="utf-8"))
    print()
    print("✔ PC Remote запущен. Значок — в трее у часов (может быть под стрелкой ^).")
    print(f"   Имя ПК: {cfg['name']}")
    print(f"   PIN:    {cfg['pin']}")
    print("   В приложении на телефоне нажми «Найти ПК».")


def uninstall():
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY, 0, winreg.KEY_SET_VALUE) as k:
            winreg.DeleteValue(k, VALUE)
    except FileNotFoundError:
        pass
    print("✔ Автозапуск выключен")
    stop_server()
    print("✔ Сервер остановлен")
    print("… Удаляю правила брандмауэра (подтверди окно администратора)")
    firewall(False)
    print("✔ Готово")


if __name__ == "__main__":
    if sys.platform != "win32":
        sys.exit("Автозапуск сделан только для Windows")
    {"install": install, "uninstall": uninstall}.get(
        sys.argv[1] if len(sys.argv) > 1 else "", lambda: print(__doc__))()
