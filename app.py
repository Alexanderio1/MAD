"""Локальная демонстрация РГР. Запуск: python app.py"""

import argparse
import json
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from analysis import ROOT, analyze, export, settings

FILES = {
    "/": ("index.html", "text/html"),
    "/app.js": ("app.js", "text/javascript"),
    "/style.css": ("style.css", "text/css"),
}


class Handler(BaseHTTPRequestHandler):
    # Браузер может открывать соединения заранее. Вычисления выполняем по очереди.
    calculation = threading.Lock()

    def reply(self, body, mime="application/json", status=200):
        if mime == "application/json":
            body = json.dumps(body, ensure_ascii=False, allow_nan=False).encode()
        self.send_response(status)
        self.send_header("Content-Type", mime + "; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path == "/config":
            self.reply(self.server.cfg)
        elif self.path in FILES:
            name, mime = FILES[self.path]
            self.reply((ROOT / "web" / name).read_bytes(), mime)
        else:
            self.send_error(404)

    def do_POST(self):
        if self.path != "/analyze":
            return self.send_error(404)
        if self.headers.get_content_type() != "application/json":
            return self.send_error(415)
        try:
            n = int(self.headers.get("Content-Length", 0))
            if not 0 < n <= 4096:
                return self.send_error(413)
            cfg = json.loads(self.rfile.read(n))
            with self.calculation:
                result = analyze(cfg)
        except (ValueError, RecursionError) as error:
            return self.reply({"error": str(error)}, status=400)
        self.reply(result)


def main():
    parser = argparse.ArgumentParser(description="Кластеризация французского стекла")
    parser.add_argument("--config", type=Path, default=ROOT / "config.json")
    parser.add_argument("--export", type=Path, help="Сохранить CSV и JSON вместо запуска сайта")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--no-browser", action="store_true")
    args = parser.parse_args()
    try:
        cfg = settings(args.config)
        if args.export:
            export(analyze(cfg), args.export)
            print(f"Результаты сохранены в {args.export.resolve()}")
            return
        with ThreadingHTTPServer(("127.0.0.1", args.port), Handler) as server:
            server.cfg = cfg
            url = f"http://127.0.0.1:{server.server_port}/"
            print(f"Откройте {url}   Остановка: Ctrl+C", flush=True)
            if not args.no_browser:
                threading.Timer(0.5, webbrowser.open, args=(url,)).start()
            server.serve_forever()
    except KeyboardInterrupt:
        pass
    except (OSError, ValueError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
