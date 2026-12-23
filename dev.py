"""Lance le site en local : python dev.py, puis http://localhost:8000"""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

from api.briefing import handler as Briefing


class Dev(SimpleHTTPRequestHandler):
    reply = Briefing.reply

    def do_GET(self):
        if self.path.startswith("/api/briefing"):
            Briefing.do_GET(self)
        else:
            super().do_GET()


if __name__ == "__main__":
    print("http://localhost:8000")
    ThreadingHTTPServer(("localhost", 8000), partial(Dev, directory="public")).serve_forever()
