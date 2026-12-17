"""The full-history control for memorybench: no memory system at all.

Speaks the same four routes as a PillowOS endpoint (/add, /sleep, /search, /forget), so provider/index.ts runs against it
unchanged. Every session is stored word for word; search ignores the question and returns the whole conversation,
oldest session first, so the reader sees everything. Standard library only.

    python3 server/fullhistory.py --port 8091 --root ./fullhistory-store
"""

from __future__ import annotations

import argparse
import json
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path


class FullHistory:
    def __init__(self, root: Path):
        self.root = root
        self.lock = threading.Lock()

    def _path(self, uid: str) -> Path:
        return self.root / f"{uid}.json"

    def _load(self, uid: str) -> dict:
        f = self._path(uid)
        return json.loads(f.read_text()) if f.exists() else {}

    def add(self, b: dict) -> dict:
        uid, sid = str(b["user_id"]), str(b["session_id"])
        date = b.get("date") or ""
        when = time.strftime("%-d %B %Y, %H:%M", time.strptime(date[:16], "%Y-%m-%dT%H:%M")) if date else "unknown date"
        msgs = [m for m in b.get("messages") or [] if str(m.get("content") or "").strip()]
        lines = [f"{m.get('speaker') or m.get('role')}: {m['content']}" for m in msgs]
        with self.lock:
            store = self._load(uid)
            store[sid] = {"date": date, "content": f"DATE: {when}\nCONVERSATION:\n" + "\n".join(lines)}
            self._path(uid).write_text(json.dumps(store))
        return {"stored": len(lines)}

    def sleep(self, b: dict) -> dict:
        return {"sessions": len(self._load(str(b["user_id"])))}

    def search(self, b: dict) -> dict:
        store = self._load(str(b["user_id"]))
        order = sorted(store.items(), key=lambda kv: (kv[1]["date"], kv[0]))
        return {"data": [{"id": sid, "kind": "session", "content": v["content"], "score": 1.0} for sid, v in order], "ms": 0}

    def forget(self, b: dict) -> dict:
        self._path(str(b["user_id"])).unlink(missing_ok=True)
        return {"forgotten": True}


def handler(store: FullHistory):
    class H(BaseHTTPRequestHandler):
        def log_message(self, *a) -> None:
            pass

        def _send(self, code: int, obj: dict) -> None:
            data = json.dumps(obj).encode()
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self) -> None:
            self._send(200, {"status": "ok", "mode": "full-history"})

        def do_POST(self) -> None:
            body = json.loads(self.rfile.read(int(self.headers.get("Content-Length") or 0)) or b"{}")
            routes = {"/add": store.add, "/sleep": store.sleep, "/search": store.search, "/forget": store.forget}
            route = routes.get(self.path.rstrip("/"))
            if route is None:
                self._send(404, {"error": "not found"})
                return
            try:
                self._send(200, route(body))
            except Exception as e:
                self._send(500, {"error": f"{type(e).__name__}: {e}"})

    return H


def main() -> None:
    ap = argparse.ArgumentParser(description="Full-history control for memorybench")
    ap.add_argument("--port", type=int, default=8091)
    ap.add_argument("--root", default="fullhistory-store")
    a = ap.parse_args()
    root = Path(a.root)
    root.mkdir(parents=True, exist_ok=True)
    print(f"full-history control on :{a.port}", flush=True)
    ThreadingHTTPServer(("127.0.0.1", a.port), handler(FullHistory(root))).serve_forever()


if __name__ == "__main__":
    main()
