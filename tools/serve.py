"""Local preview that matches Cloudflare Pages: /app serves app.html, / serves index.html.

Usage: python tools/serve.py [port]   (serves the app/ folder)
"""
import http.server, pathlib, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent / "app"

class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **k):
        super().__init__(*a, directory=str(ROOT), **k)

    def translate_path(self, path):
        local = pathlib.Path(super().translate_path(path))
        # Pretty URLs: an extensionless path that is not a folder maps to its .html file.
        if not local.exists() and local.with_suffix(".html").exists():
            return str(local.with_suffix(".html"))
        return str(local)

if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8765
    http.server.ThreadingHTTPServer(("", port), Handler).serve_forever()
