"""A small local stand-in for the payment methods API.

The CellNumber in the request decides which prepared response is returned.
The mapping lives in testdata/scenarios.json.

Run it by hand with:  python -m mock_server.server
"""

import argparse
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

TESTDATA_DIR = Path(__file__).resolve().parent.parent / "testdata"


def load_scenarios():
    """Return the prepared scenarios, keyed by cell number."""
    text = (TESTDATA_DIR / "scenarios.json").read_text(encoding="utf-8")
    return {item["cell_number"]: item for item in json.loads(text).values()}


class PaymentHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        url = urlsplit(self.path)
        if url.path != "/payment/":
            self._send_json(404, {"status": 404, "message": "Path not found"})
            return

        cell_number = parse_qs(url.query).get("CellNumber", [""])[0]
        if not cell_number:
            self._send_json(400, {"status": 400, "message": "CellNumber is required"})
            return

        scenario = load_scenarios().get(cell_number)
        if scenario is None:
            self._send_json(404, {"status": 404, "message": "Unknown CellNumber"})
            return

        body_path = TESTDATA_DIR / "responses" / scenario["response_file"]
        body = json.loads(body_path.read_text(encoding="utf-8"))
        self._send_json(scenario["http_status"], body)

    def _send_json(self, http_status, body):
        payload = json.dumps(body, ensure_ascii=False).encode("utf-8")
        self.send_response(http_status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def log_message(self, format, *args):
        """Stay quiet; the test suite logs requests and responses itself."""


def create_server(host="127.0.0.1", port=8080):
    return ThreadingHTTPServer((host, port), PaymentHandler)


def main():
    parser = argparse.ArgumentParser(description="Mock payment methods API")
    parser.add_argument("--port", type=int, default=8080)
    args = parser.parse_args()

    server = create_server(port=args.port)
    print(f"Mock server is running on http://localhost:{args.port} (Ctrl+C to stop)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
