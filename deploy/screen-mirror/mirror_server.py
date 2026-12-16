"""Low-latency MJPEG mirror of the X11 desktop for the TV.

ffmpeg keeps overwriting one JPEG in RAM; every viewer gets only the newest
frame, and only when it changed, so there is no backlog and almost no traffic
while the screen is static.
"""
import http.server
import os
import socketserver
import subprocess
import threading
import time

dict_CONFIG = {
    "str_display": ":0",
    "str_size": "1024x576",
    "int_fps": 10,
    "str_frame": "/dev/shm/screen-mirror.jpg",
    "int_port": 3010,
    "str_boundary": "frame",
}

# shared viewer counter: the grabber runs only while this is above zero
dict_STATE = {"int_viewers": 0}
obj_STATE_LOCK = threading.Lock()


def run_grabber(dict_config):
    """Keep ffmpeg writing the latest screen frame to RAM; restart it if it dies."""
    lst_cmd = [
        "ffmpeg", "-hide_banner", "-loglevel", "error",
        "-f", "x11grab", "-draw_mouse", "0",
        "-framerate", str(dict_config["int_fps"]),
        "-video_size", dict_config["str_size"], "-i", dict_config["str_display"],
        "-q:v", "5", "-f", "image2", "-update", "1", "-atomic_writing", "1",
        "-y", dict_config["str_frame"],
    ]
    obj_proc = None
    # capture only while someone watches: ffmpeg costs most of a CPU core
    while True:
        if dict_STATE["int_viewers"] > 0 and (obj_proc is None or obj_proc.poll() is not None):
            # (re)start on first viewer, or if ffmpeg died mid-stream
            obj_proc = subprocess.Popen(lst_cmd, env={**os.environ, "DISPLAY": dict_config["str_display"]})
        elif dict_STATE["int_viewers"] == 0 and obj_proc is not None and obj_proc.poll() is None:
            # last viewer left: stop capturing
            obj_proc.terminate()
            obj_proc.wait()
            obj_proc = None
            # drop the last frame so the next viewer never sees a stale screen
            if os.path.exists(dict_config["str_frame"]):
                os.remove(dict_config["str_frame"])
        time.sleep(0.5)


class MirrorHandler(http.server.BaseHTTPRequestHandler):
    """Streams multipart JPEG frames, pushing a frame only when it changed."""

    def do_GET(self):
        str_b = dict_CONFIG["str_boundary"]
        self.send_response(200)
        self.send_header("Content-Type", f"multipart/x-mixed-replace;boundary={str_b}")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        flt_last = 0.0
        bytes_prev = b""
        # register this viewer so the grabber starts (or keeps) capturing
        with obj_STATE_LOCK:
            dict_STATE["int_viewers"] += 1
        try:
            while True:
                # only send when ffmpeg replaced the file since the last push
                try:
                    flt_mtime = os.stat(dict_CONFIG["str_frame"]).st_mtime
                except FileNotFoundError:
                    flt_mtime = flt_last
                if flt_mtime != flt_last:
                    with open(dict_CONFIG["str_frame"], "rb") as obj_f:
                        bytes_jpg = obj_f.read()
                    flt_last = flt_mtime
                    # ffmpeg rewrites the file every tick; skip identical frames
                    if bytes_jpg == bytes_prev:
                        continue
                    bytes_prev = bytes_jpg
                    self.wfile.write(
                        f"--{str_b}\r\nContent-Type: image/jpeg\r\n"
                        f"Content-Length: {len(bytes_jpg)}\r\n\r\n".encode()
                        + bytes_jpg + b"\r\n")
                    self.wfile.flush()
                time.sleep(0.03)
        except (BrokenPipeError, ConnectionResetError):
            # viewer left (Back pressed / TV off): just end this stream
            return
        finally:
            # unregister; at zero viewers the grabber stops ffmpeg
            with obj_STATE_LOCK:
                dict_STATE["int_viewers"] -= 1

    def log_message(self, *args):
        # keep the journal quiet: one line per frame would flood it
        pass


class ThreadingServer(socketserver.ThreadingMixIn, http.server.HTTPServer):
    daemon_threads = True
    allow_reuse_address = True


if __name__ == "__main__":
    # grabber runs in the background; viewers are served on their own threads
    threading.Thread(target=run_grabber, args=(dict_CONFIG,), daemon=True).start()
    ThreadingServer(("0.0.0.0", dict_CONFIG["int_port"]), MirrorHandler).serve_forever()
