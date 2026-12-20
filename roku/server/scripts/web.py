"""HTTP API used by the launcher channel on the TV."""

import http.server
import json
import os
import random
import socketserver

from scripts import ecp, mirror

str_ROKU_MENU = "roku-menu"


class ThreadingServer(socketserver.ThreadingMixIn, http.server.HTTPServer):
    daemon_threads = True
    allow_reuse_address = True


def serve(dict_config, obj_state):
    """Serve /apps, /icon/<id>, /slide and POST /launch/<id> forever."""
    str_ip = dict_config["str_tv_ip"]
    dict_icon_cache = {}
    obj_mirror = mirror.MirrorReader(dict_config["str_mirror_url"])

    class Handler(http.server.BaseHTTPRequestHandler):
        def send(self, int_code, bytes_body=b"", str_type="text/plain"):
            self.send_response(int_code)
            self.send_header("Content-Type", str_type)
            self.send_header("Content-Length", str(len(bytes_body)))
            self.end_headers()
            self.wfile.write(bytes_body)

        def do_GET(self):
            str_path = self.path.split("?")[0]
            try:
                if str_path == "/apps":
                    # configured order, keeping only apps the TV actually has
                    dict_installed = ecp.apps(str_ip)
                    lst_tiles = [{"id": dict_installed[s], "name": s}
                                 for s in dict_config["lst_apps"] if s in dict_installed]
                    # "mirror" is handled inside the launcher, not launched over ECP
                    lst_tiles.append({"id": "mirror", "name": "Screen mirror"})
                    lst_tiles.append({"id": str_ROKU_MENU, "name": "Roku menu"})
                    return self.send(200, json.dumps(lst_tiles).encode(), "application/json")
                if str_path.startswith("/icon/"):
                    str_id = str_path[len("/icon/"):]
                    # icons rarely change: fetch from the TV once and keep them
                    if str_id not in dict_icon_cache:
                        dict_icon_cache[str_id] = ecp.get(str_ip, f"/query/icon/{str_id}")
                    return self.send(200, dict_icon_cache[str_id], "image/png")
                if str_path == "/frame":
                    # newest frame of the server's screen (stream opened on demand)
                    bytes_jpg = obj_mirror.latest()
                    if bytes_jpg is None:
                        return self.send(503, b"no frame")
                    return self.send(200, bytes_jpg, "image/jpeg")
                if str_path == "/slide":
                    # random photo from alvidaa's Picsum pool
                    str_dir = dict_config["str_slides_dir"]
                    lst_jpgs = [f for f in os.listdir(str_dir) if f.endswith(".jpg")]
                    with open(os.path.join(str_dir, random.choice(lst_jpgs)), "rb") as obj_f:
                        return self.send(200, obj_f.read(), "image/jpeg")
            except Exception as obj_e:
                return self.send(502, str(obj_e).encode())
            self.send(404)

        def do_POST(self):
            if not self.path.startswith("/launch/"):
                return self.send(404)
            str_id = self.path[len("/launch/"):]
            try:
                if str_id == str_ROKU_MENU:
                    # let the user stay on the real Roku home until they open an app
                    obj_state.pause()
                    ecp.post(str_ip, "/keypress/Home")
                else:
                    ecp.post(str_ip, f"/launch/{str_id}")
                self.send(200, b"ok")
            except Exception as obj_e:
                self.send(502, str(obj_e).encode())

        def log_message(self, *args):
            # silence per-request logs (icons and photos would flood the journal)
            pass

    ThreadingServer(("0.0.0.0", dict_config["int_port"]), Handler).serve_forever()
