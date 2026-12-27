"""A pretend Patram server for tests. It does not read images: it looks the page up by hash and answers with KNOWN damage,
so tests can check that the scoring counts exactly what was damaged. Never use its output as a result."""
import base64, hashlib, json, threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from bench.make_pages import indian


def html(t, damage):
    """damage: {(row, col): replacement text}, plus optional 'drop_row': i and 'short_row': i"""
    out = ["<table><tr>" + "".join(f"<th>{h}</th>" for h in t["heads"]) + "</tr>"]
    for i, r in enumerate(t["printed"]):
        if damage.get("drop_row") == i: continue
        c = [damage.get((i, j), indian(v)) for j, v in enumerate(r)]
        if damage.get("short_row") == i: c = c[1:]
        out.append("<tr>" + "".join(f"<td>{x}</td>" for x in [t["labels"][i]] + c) + "</tr>")
    return "Here is the page:\n" + "\n".join(out) + "</table>"


def serve(answers, allow_logprobs=True):
    """answers: {sha256 of image: text}. Returns (server, url); server.calls counts requests."""
    class H(BaseHTTPRequestHandler):
        def log_message(self, *a): pass

        def do_POST(self):
            b = json.loads(self.rfile.read(int(self.headers["Content-Length"]))); srv.calls += 1
            code, body = 200, None
            if b.get("logprobs") and not allow_logprobs: code, body = 400, {"error": "logprobs not supported"}
            else:
                img = base64.b64decode(b["messages"][0]["content"][0]["image_url"]["url"].split(",", 1)[1])
                text = answers.get(hashlib.sha256(img).hexdigest())
                if text is None: code, body = 404, {"error": "unknown page"}
                else: body = {"model": "MOCK", "choices": [{"finish_reason": "stop", "message": {"content": text},
                              "logprobs": {"content": [{"token": "x", "logprob": -.1}]} if b.get("logprobs") else None}]}
            raw = json.dumps(body).encode(); self.send_response(code); self.send_header("Content-Length", str(len(raw))); self.end_headers(); self.wfile.write(raw)
    srv = ThreadingHTTPServer(("127.0.0.1", 0), H); srv.calls = 0
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, f"http://127.0.0.1:{srv.server_port}"
