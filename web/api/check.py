"""Small HTTP adapter for the existing CLI's checker."""

import json
import os
from dataclasses import asdict
from functools import lru_cache
from http.server import BaseHTTPRequestHandler

from groundcheck.checker import Checker
from groundcheck.model import MiniLM
from groundcheck.text import claims, passages

os.environ.setdefault("HF_HOME", "/tmp/hf")
os.environ.setdefault("HF_HUB_DISABLE_XET", "1")
os.environ.setdefault("HF_HUB_DISABLE_TELEMETRY", "1")


@lru_cache(maxsize=1)
def checker():
    return Checker(MiniLM())


class handler(BaseHTTPRequestHandler):
    def reply(self, code, data):
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(json.dumps(data).encode())

    def do_POST(self):
        try:
            size = int(self.headers.get("Content-Length", "0"))
            if not 0 < size <= 16000:
                raise ValueError
            data = json.loads(self.rfile.read(size))
            doc, answer = data["reference"], data["answer"]
            required = data.get("required", [])
            if (
                not isinstance(required, list)
                or len(required) > 5
                or not all(
                    isinstance(x, str) and x.strip() for x in [doc, answer, *required]
                )
            ):
                raise ValueError
            if len(claims(answer)) * (len(passages(doc)) + len(required)) > 60:
                raise ValueError
        except (KeyError, TypeError, ValueError):
            return self.reply(
                400,
                {
                    "error": "Use shorter, non-empty inputs and at most five required facts."
                },
            )
        report = checker().check(doc, answer, tuple(required))
        self.reply(200, asdict(report))
