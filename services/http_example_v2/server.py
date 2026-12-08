"""Fixed synthetic v2 HTTP response; no external side effects or user code."""
import json
import os
import signal
from http.server import BaseHTTPRequestHandler, HTTPServer

healthy = True


def health(value):
    global healthy
    healthy = value


signal.signal(signal.SIGUSR1, lambda *_: health(False))
signal.signal(signal.SIGUSR2, lambda *_: health(True))
signal.signal(signal.SIGTERM, lambda *_: os._exit(0))


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        status = 200 if self.path != '/healthz' or healthy else 503
        body = ({'ok': healthy, 'revision': 'v2'} if self.path == '/healthz' else
                {'service': 'http-example', 'revision': 'v2', 'message': os.environ['SERVICE_MESSAGE']})
        raw = json.dumps(body).encode()
        self.send_response(status)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def log_message(self, format, *args):
        print(json.dumps({'event': 'http', 'method': 'GET', 'path': self.path,
                          'healthy': healthy, 'revision': 'v2'}), flush=True)


HTTPServer(('0.0.0.0', 8080), Handler).serve_forever()
