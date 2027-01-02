"""Lea's page in the browser: run ``python server.py``, open http://localhost:8765.

The server listens on this machine only. Lea's life is kept in ``life``.
"""

from __future__ import annotations

import argparse
import json
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from lea import HERE, Lea, LeaError
from trainer import Trainer

sys.path.insert(0, str(HERE / "playworld"))

from amounts import Amounts  # noqa: E402
from play import Play, PlayError, World  # noqa: E402

MAX_BODY = 2_000_000


def make_handler(lea: Lea, trainer: Trainer, port: int, play: Play | World | None = None,
                 amounts: Amounts | None = None) -> type[BaseHTTPRequestHandler]:
    allowed_hosts = {f"localhost:{port}", f"127.0.0.1:{port}"}
    routes = {
        "/api/read": lambda d: lea.read(d["sentences"], bool(d.get("more"))),
        "/api/ask": lambda d: lea.ask(d["text"]),
        "/api/reward": lambda d: lea.reward(d["id"]),
        "/api/correct": lambda d: lea.correct(d["id"], d["sentence"]),
        "/api/train": lambda d: trainer.start(d["questions"], d.get("size", "large"),
                                              d.get("categories"), bool(d.get("rephrase")),
                                              bool(d.get("play"))),
        "/api/stop-training": lambda d: trainer.stop(),
        "/api/undo-training": lambda d: (lea.undo_training(), trainer.status())[1],
        "/api/reset": lambda d: trainer.reset(),
        "/api/grow": lambda d: (lea.add_region(d["name"], d["neurons"], bool(d.get("shelter", True))),
                                trainer.status())[1],
    }
    if play:  # her own eyes, or for a Lea born without them a second, small brain
        routes |= {"/api/play-practise": lambda d: play.practise(d["trials"]),
                   "/api/play-stop": lambda d: play.stop(),
                   "/api/play-expect": lambda d: play.expect(d), "/api/play-do": lambda d: play.do(d),
                   "/api/play-ask": lambda d: play.ask(d["text"], d.get("before", "")),
                   "/api/play-reset": lambda d: play.reset()}
    if amounts:
        routes |= {"/api/amounts-practise": lambda d: amounts.practise(d["sums"]),
                   "/api/amounts-stop": lambda d: amounts.stop(),
                   "/api/amounts-ask": lambda d: amounts.ask(d["a"], d["b"]),
                   "/api/amounts-reset": lambda d: amounts.reset()}

    class Handler(BaseHTTPRequestHandler):
        def _send(self, code: int, body: bytes, content_type: str) -> None:
            self.send_response(code)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def _json(self, code: int, data: dict) -> None:
            self._send(code, json.dumps(data, ensure_ascii=False).encode(), "application/json")

        def _foreign(self) -> bool:
            """Refuse other hosts, so no other website in the same browser can reach Lea."""
            if self.headers.get("Host") in allowed_hosts:
                return False
            self._json(403, {"error": "Nur von diesem Rechner aus erreichbar."})
            return True

        def do_GET(self) -> None:
            if self._foreign():
                return
            if self.path == "/":
                self._send(200, (HERE / "page.html").read_bytes(), "text/html; charset=utf-8")
            elif self.path == "/api/status":
                self._json(200, lea.status())
            elif self.path == "/api/training":
                self._json(200, trainer.status())
            elif self.path == "/api/play" and play:
                self._json(200, play.status())
            elif self.path == "/api/amounts" and amounts:
                self._json(200, amounts.status())
            else:
                self._json(404, {"error": "Gibt es nicht."})

        def do_POST(self) -> None:
            if self._foreign():
                return
            # a cross-site form cannot send this content type without a refused preflight
            if self.headers.get("Content-Type", "").split(";")[0] != "application/json":
                return self._json(415, {"error": "Nur JSON."})
            length = int(self.headers.get("Content-Length") or 0)
            if self.path not in routes:
                return self._json(404, {"error": "Gibt es nicht."})
            if length > MAX_BODY:
                return self._json(413, {"error": "Das ist zu groß."})
            try:
                self._json(200, routes[self.path](json.loads(self.rfile.read(length))))
            except (LeaError, PlayError) as error:
                self._json(400, {"error": str(error)})
            except (KeyError, TypeError, ValueError, AttributeError):
                self._json(400, {"error": "Unverständliche Anfrage."})
            except (RuntimeError, OSError) as error:
                self._json(500, {"error": f"Das hat nicht geklappt, es gilt der Stand davor: {error}"})

        def log_message(self, *args) -> None:
            pass

    return Handler


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--life", type=Path, default=HERE / "life", help="directory of Lea's life")
    args = parser.parse_args()
    # bind first: a second server on the same life must not touch it
    server = ThreadingHTTPServer(("127.0.0.1", args.port), BaseHTTPRequestHandler)
    life = Lea(args.life)
    server.RequestHandlerClass = make_handler(
        life, Trainer(life), args.port, World(life, args.life.with_name(f"{args.life.name}-playworld")),
        Amounts(args.life.with_name(f"{args.life.name}-amounts")))
    if life.put_away:
        print("Lea hat jetzt ein größeres Brain und wurde dafür neu geboren. "
              f"Die alte liegt in {life.put_away}")
    print(f"Lea ist wach: http://localhost:{args.port}  (beenden mit Strg+C)", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("Lea schläft. Ihr Stand ist gespeichert.")
