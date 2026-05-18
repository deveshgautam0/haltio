"""
demo/server.py
Minimal HTTP server (stdlib only) that:
  - Serves dashboard.html at http://localhost:8000
  - GET  /api/approvals       → returns approvals.json
  - POST /api/approve?id=xxx  → marks approval as "approved"
  - POST /api/reject?id=xxx   → marks approval as "rejected"

Run with:
    python demo/server.py
"""

import json
import os
import sys
import time
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import urlparse, parse_qs

# Resolve paths relative to project root
PROJECT_ROOT  = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEMO_DIR      = os.path.dirname(os.path.abspath(__file__))
APPROVALS_FILE = os.path.join(PROJECT_ROOT, "approvals.json")
DASHBOARD_FILE = os.path.join(DEMO_DIR, "dashboard.html")

PORT = 8000


# ---------------------------------------------------------------------------
# File helpers (same retry strategy as in core.py)
# ---------------------------------------------------------------------------

def read_approvals() -> list:
    for _ in range(5):
        try:
            with open(APPROVALS_FILE, "r", encoding="utf-8") as fh:
                data = json.load(fh)
                return data if isinstance(data, list) else []
        except (FileNotFoundError, json.JSONDecodeError):
            return []
        except OSError:
            time.sleep(0.05)
    return []


def write_approvals(data: list) -> None:
    tmp = APPROVALS_FILE + ".tmp"
    for _ in range(5):
        try:
            with open(tmp, "w", encoding="utf-8") as fh:
                json.dump(data, fh, indent=2)
            os.replace(tmp, APPROVALS_FILE)
            return
        except OSError:
            time.sleep(0.05)


def update_approval_status(approval_id: str, new_status: str) -> bool:
    """Return True if the entry was found and updated."""
    from datetime import datetime, timezone
    resolved = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")

    data = read_approvals()
    found = False
    for entry in data:
        if entry.get("id") == approval_id:
            entry["status"] = new_status
            entry["resolved_at"] = resolved
            found = True
            break
    if found:
        write_approvals(data)
    return found


# ---------------------------------------------------------------------------
# Request handler
# ---------------------------------------------------------------------------

class HaltioHandler(BaseHTTPRequestHandler):

    def log_message(self, format, *args):  # noqa: A002
        """Suppress default request logging (it's noisy for a demo)."""
        pass

    # ---- helpers -----------------------------------------------------------

    def _send_json(self, data, status: int = 200) -> None:
        body = json.dumps(data, indent=2).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(body)

    def _send_html(self, body: bytes, status: int = 200) -> None:
        self.send_response(status)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _send_error_json(self, message: str, status: int = 400) -> None:
        self._send_json({"error": message}, status)

    def _parse_query(self):
        parsed = urlparse(self.path)
        return parsed.path, parse_qs(parsed.query)

    # ---- GET ---------------------------------------------------------------

    def do_GET(self):
        path, params = self._parse_query()

        if path == "/" or path == "/index.html":
            # Serve dashboard.html
            try:
                with open(DASHBOARD_FILE, "rb") as fh:
                    self._send_html(fh.read())
            except FileNotFoundError:
                self._send_html(b"<h1>dashboard.html not found</h1>", 404)

        elif path == "/api/approvals":
            self._send_json(read_approvals())

        else:
            self._send_error_json("Not found", 404)

    # ---- POST --------------------------------------------------------------

    def do_POST(self):
        path, params = self._parse_query()

        if path in ("/api/approve", "/api/reject"):
            ids = params.get("id", [])
            if not ids:
                self._send_error_json("Missing 'id' query parameter")
                return

            approval_id = ids[0]
            new_status = "approved" if path == "/api/approve" else "rejected"

            if update_approval_status(approval_id, new_status):
                self._send_json({"ok": True, "id": approval_id, "status": new_status})
                print(f"  {'✅' if new_status == 'approved' else '🚫'}  [{new_status.upper()}] approval id={approval_id}")
            else:
                self._send_error_json(f"Approval id='{approval_id}' not found", 404)

        else:
            self._send_error_json("Not found", 404)

    # ---- OPTIONS (CORS preflight) ------------------------------------------

    def do_OPTIONS(self):
        self.send_response(200)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    # Ensure approvals.json exists
    if not os.path.exists(APPROVALS_FILE):
        with open(APPROVALS_FILE, "w", encoding="utf-8") as fh:
            json.dump([], fh)

    server = HTTPServer(("", PORT), HaltioHandler)
    print()
    print("  🛡️   Haltio dashboard running at http://localhost:8000")
    print("  ℹ️   Press Ctrl+C to stop.")
    print()

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n  Server stopped.")
        server.server_close()
