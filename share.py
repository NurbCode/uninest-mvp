from __future__ import annotations

import hashlib
import os
import re
import socket
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parent
PORT = int(os.environ.get("PORT", "8000"))
APP_URL = f"http://127.0.0.1:{PORT}"
VERSION = "2026.11.2"
CLOUDFLARED_SHA256 = "555b46c85582461d189cac30d14ad05480d612613801be9f110b8ce08c5b2113"
CLOUDFLARED_URL = f"https://github.com/cloudflare/cloudflared/releases/download/{VERSION}/cloudflared-windows-amd64.exe"
LOCAL_APPDATA = Path(os.environ.get("LOCALAPPDATA") or (Path.home() / "AppData" / "Local"))
CLOUDFLARED_PATH = LOCAL_APPDATA / "UniNest" / "cloudflared.exe"


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def ensure_cloudflared() -> Path:
    CLOUDFLARED_PATH.parent.mkdir(parents=True, exist_ok=True)
    if CLOUDFLARED_PATH.exists() and sha256(CLOUDFLARED_PATH) == CLOUDFLARED_SHA256:
        return CLOUDFLARED_PATH

    temporary = CLOUDFLARED_PATH.with_suffix(".download")
    temporary.unlink(missing_ok=True)
    print(f"Загружаю cloudflared {VERSION} с официального релиза Cloudflare…", flush=True)
    request = urllib.request.Request(CLOUDFLARED_URL, headers={"User-Agent": "UniNest-MVP"})
    try:
        with urllib.request.urlopen(request, timeout=90) as response, temporary.open("wb") as target:
            received = 0
            next_notice = 8 * 1024 * 1024
            while True:
                chunk = response.read(1024 * 1024)
                if not chunk:
                    break
                target.write(chunk)
                received += len(chunk)
                if received >= next_notice:
                    print(f"Загружено {received // (1024 * 1024)} МБ…", flush=True)
                    next_notice += 8 * 1024 * 1024
        actual = sha256(temporary)
        if actual.lower() != CLOUDFLARED_SHA256:
            raise RuntimeError("Контрольная сумма cloudflared не совпала с официальным релизом.")
        temporary.replace(CLOUDFLARED_PATH)
    except Exception:
        temporary.unlink(missing_ok=True)
        raise
    return CLOUDFLARED_PATH


def port_is_open() -> bool:
    try:
        with socket.create_connection(("127.0.0.1", PORT), timeout=0.5):
            return True
    except OSError:
        return False


def stop_process(process: subprocess.Popen[bytes] | None, label: str) -> None:
    if process is None or process.poll() is not None:
        return
    print(f"Останавливаю {label}…", flush=True)
    process.terminate()
    try:
        process.wait(timeout=6)
    except subprocess.TimeoutExpired:
        process.kill()
        process.wait(timeout=3)


def main() -> int:
    server: subprocess.Popen[bytes] | None = None
    tunnel: subprocess.Popen[str] | None = None
    started_server = False
    try:
        cloudflared = ensure_cloudflared()
        if not port_is_open():
            print(f"Запускаю UniNest на порту {PORT}…", flush=True)
            flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
            server = subprocess.Popen(
                [sys.executable, str(PROJECT_DIR / "app.py")],
                cwd=PROJECT_DIR,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                creationflags=flags,
            )
            started_server = True
            deadline = time.monotonic() + 25
            while time.monotonic() < deadline and not port_is_open():
                if server.poll() is not None:
                    raise RuntimeError("Сервер UniNest остановился при запуске.")
                time.sleep(0.4)
            if not port_is_open():
                raise RuntimeError(f"UniNest не открыл порт {PORT} за 25 секунд.")
        else:
            print(f"Использую уже запущенный UniNest: {APP_URL}", flush=True)

        print("\nОткрываю временную публичную ссылку. Окно нужно оставить открытым.", flush=True)
        tunnel = subprocess.Popen(
            [str(cloudflared), "tunnel", "--url", APP_URL],
            cwd=PROJECT_DIR,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            encoding="utf-8",
            errors="replace",
            bufsize=1,
        )
        announced = False
        assert tunnel.stdout is not None
        for line in tunnel.stdout:
            print(line, end="", flush=True)
            if not announced:
                match = re.search(r"https://[a-z0-9-]+\.trycloudflare\.com", line, re.IGNORECASE)
                if match:
                    print(f"\nОтправь эту ссылку участникам: {match.group(0)}\n", flush=True)
                    announced = True
            if tunnel.poll() is not None:
                break
        return tunnel.wait()
    except KeyboardInterrupt:
        print("\nПубличный доступ остановлен.", flush=True)
        return 0
    except Exception as error:
        print(f"\nНе удалось запустить общую ссылку: {error}", flush=True)
        return 1
    finally:
        stop_process(tunnel, "Cloudflare tunnel")
        if started_server:
            stop_process(server, "сервер UniNest")


if __name__ == "__main__":
    raise SystemExit(main())
