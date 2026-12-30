"""Serveur local du mur. N'écoute que sur cette machine."""

from __future__ import annotations

import shutil
import subprocess
import tempfile
import webbrowser
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
WALL = ROOT / "wall"


class Handler(SimpleHTTPRequestHandler):
    extensions_map = {**SimpleHTTPRequestHandler.extensions_map, ".js": "text/javascript",
                      ".mjs": "text/javascript", ".wasm": "application/wasm", ".woff2": "font/woff2"}

    def end_headers(self):
        self.send_header("Cache-Control", "no-cache")
        super().end_headers()

    def log_message(self, format, *args):
        if len(args) > 1 and str(args[1]).startswith(("4", "5")):
            super().log_message(format, *args)


def _browser() -> str | None:
    names = ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "chrome", "msedge")
    found = next((shutil.which(n) for n in names if shutil.which(n)), None)
    mac = Path("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")
    return found or (str(mac) if mac.exists() else None)


def serve(port: int = 8000, kiosk: bool = False, open_browser: bool = True) -> None:
    for needed, command in ((WALL / "assets/bust.bin", "sculpt"), (WALL / "content/messages.json", "voices")):
        if not needed.exists():
            raise SystemExit(f"Il manque {needed.relative_to(ROOT)}. Lance : python -m src.wall {command}")
    server = ThreadingHTTPServer(("127.0.0.1", port), partial(Handler, directory=str(WALL)))
    url = f"http://localhost:{port}/" + ("?kiosk" if kiosk else "")
    print(f"Le mur est ouvert : {url}   (Ctrl+C pour arrêter)")
    chrome = _browser()
    if kiosk and chrome:
        # Profil à part : plein écran, son et caméra sans question au démarrage.
        subprocess.Popen([chrome, "--kiosk", "--no-first-run", "--disable-pinch",
                          "--overscroll-history-navigation=0", "--autoplay-policy=no-user-gesture-required",
                          "--use-fake-ui-for-media-stream",
                          f"--user-data-dir={Path(tempfile.gettempdir()) / 'face-to-a-message'}", url])
    elif kiosk:
        print("Chrome est introuvable : ouvre l'adresse à la main et passe en plein écran (F11).")
    elif open_browser:
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nLe mur est fermé.")
