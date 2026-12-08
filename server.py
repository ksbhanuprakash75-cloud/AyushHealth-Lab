"""Serve the dashboard and connect its API to the persistent C++ indexes."""
import argparse
import groq_chat
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from collections import Counter
import subprocess
import sqlite3
from threading import Lock
from urllib.parse import parse_qs, urlsplit

ROOT = Path(__file__).resolve().parent
ASSETS = {
    "/": ("web/index.html", "text/html; charset=utf-8"),
    "/style.css": ("web/style.css", "text/css; charset=utf-8"),
    "/app.js": ("web/app.js", "text/javascript; charset=utf-8"),
    "/logo.svg": ("web/logo.svg", "image/svg+xml"),
    "/healthcare.jpg": ("web/healthcare.jpg", "image/jpeg"),
    "/results/charts.html": ("results/charts.html", "text/html; charset=utf-8"),
    "/results/benchmark.csv": ("results/benchmark.csv", "text/csv; charset=utf-8"),
}


def load_patients(database):
    if not database.is_file():
        raise RuntimeError("hospital.db not found. Copy your imported database here or run import_dataset.py.")
    with sqlite3.connect(database.as_uri() + "?mode=ro", uri=True) as conn:
        conn.row_factory = sqlite3.Row
        rows = conn.execute("""
            SELECT patient_id AS id, name, age, gender, blood_group, diagnosis, hospital, admission_type, test_results
            FROM patients ORDER BY patient_id
        """).fetchall()
    if len(rows) != 1000 or [r["id"] for r in rows] != list(range(1,1001)):
        raise RuntimeError("Expected exactly 1,000 patients with IDs 1 through 1000.")
    return [dict(r) for r in rows]


def summarize_cases(patients):
    admissions = Counter()
    tests = Counter()
    for patient in patients:
        admission = str(patient.get("admission_type") or "").strip().title()
        result = str(patient.get("test_results") or "").strip().title()
        admissions[admission if admission in ("Elective", "Urgent", "Emergency") else "Unknown"] += 1
        tests[result if result in ("Normal", "Inconclusive", "Abnormal") else "Unknown"] += 1
    return {
        "total": len(patients),
        "admissions": {key: admissions[key] for key in ("Elective", "Urgent", "Emergency", "Unknown")},
        "tests": {key: tests[key] for key in ("Normal", "Inconclusive", "Abnormal", "Unknown")},
    }


def initialize_engine(process, patients):
    process.stdin.write(f"load {len(patients)}\n")
    for record in patients:
        # JSON escapes quotes, newlines and non-ASCII text safely.
        process.stdin.write(f"{record['id']} {json.dumps(record, ensure_ascii=True)}\n")
    process.stdin.flush()


class Engine:
    def __init__(self, process):
        self.process = process
        self.lock = Lock()

    def request(self, command):
        with self.lock:
            self.process.stdin.write(command + "\n")
            self.process.stdin.flush()
            line = self.process.stdout.readline()
            if not line:
                raise RuntimeError("Dataset engine stopped")
            return json.loads(line)


def integer(query, key, default, minimum, maximum):
    raw = query.get(key, [default])
    if len(raw) != 1 or not raw[0].isascii() or not raw[0].isdecimal() or len(raw[0]) > 10:
        raise ValueError(f"{key} must be a whole number")
    value = int(raw[0])
    if not minimum <= value <= maximum:
        raise ValueError(f"{key} must be between {minimum} and {maximum}")
    return value


class Handler(BaseHTTPRequestHandler):
    def respond(self, status, body, content_type):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def json(self, status, payload):
        self.respond(status, json.dumps(payload).encode(), "application/json; charset=utf-8")

    def do_POST(self):
        if urlsplit(self.path).path != "/api/chat":
            self.json(404, {"error": "Route not found"})
            return
        # Prevent other websites from using the local API and spending credits.
        port = self.server.server_port
        host = self.headers.get("Host")
        origin = self.headers.get("Origin")
        if host not in (f"127.0.0.1:{port}", f"localhost:{port}") or (
            origin is not None and origin != "http://" + host
        ):
            self.json(403, {"error": "Only the local dashboard can use this API."})
            return
        if self.headers.get_content_type() != "application/json":
            self.json(415, {"error": "JSON required."})
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if not 0 < length <= 12000:
                raise ValueError()
            data = json.loads(self.rfile.read(length))
            message = data.get("message") if isinstance(data, dict) else None
            if not isinstance(message, str) or not 0 < len(message.strip()) <= 1000:
                raise ValueError()
        except (ValueError, UnicodeError):
            self.json(400, {"error": "Enter a message between 1 and 1000 characters."})
            return
        try:
            reply = groq_chat.answer(message.strip())
        except groq_chat.ChatError as error:
            self.json(error.status, {"error": str(error)})
            return
        self.json(200, {"reply": reply})

    def do_GET(self):
        url = urlsplit(self.path)
        if url.path in ASSETS:
            name, content_type = ASSETS[url.path]
            try:
                body = (ROOT / name).read_bytes()
            except FileNotFoundError:
                self.send_error(404)
                return
            self.respond(200, body, content_type)
            return
        if url.path == "/api/chat/status":
            self.json(200, {"configured": groq_chat.configured()})
            return
        if url.path == "/api/cases":
            self.json(200, self.server.cases)
            return
        query = parse_qs(url.query, keep_blank_values=True)
        try:
            if url.path == "/api/stats":
                command = "stats"
            elif url.path == "/api/patients":
                offset = integer(query, "offset", "0", 0, 2147483647)
                limit = integer(query, "limit", "8", 1, 100)
                command = f"page {offset} {limit}"
            elif url.path == "/api/lookup":
                patient_id = integer(query, "id", "", 1, 2147483647)
                command = f"find {patient_id}"
            else:
                self.json(404, {"error": "Route not found"})
                return
        except ValueError as error:
            self.json(400, {"error": str(error)})
            return
        try:
            payload = self.server.engine.request(command)
        except (OSError, RuntimeError, ValueError):
            self.json(503, {"error": "Dataset engine unavailable. Restart the local server."})
            return
        self.json(200, payload)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()
    executable = ROOT / "ayush"
    if not executable.is_file():
        parser.exit(1, "Compile first: c++ -std=c++17 -O2 main.cpp -o ayush\n")
    try:
        patients = load_patients(ROOT / "hospital.db")
    except (RuntimeError, sqlite3.Error) as error:
        parser.exit(1, f"Database error: {error}\n")
    with subprocess.Popen(
        [str(executable), "serve"], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
        text=True, encoding="utf-8",
    ) as process:
        try:
            initialize_engine(process, patients)
            engine = Engine(process)
            stats = engine.request("stats")
            print(f"Loaded {stats['total']} SQLite records into AVL Tree and Hash Table.", flush=True)
            with ThreadingHTTPServer(("127.0.0.1", args.port), Handler) as server:
                server.engine = engine
                server.cases = summarize_cases(patients)
                print("Groq AI: " + ("configured (choose AI mode in chat)" if groq_chat.configured() else "not configured; local chat available"), flush=True)
                print(f"Ayush Health Lab is ready at http://127.0.0.1:{server.server_port}", flush=True)
                server.serve_forever()
        except KeyboardInterrupt:
            pass
        finally:
            process.stdin.close()


if __name__ == "__main__":
    main()
