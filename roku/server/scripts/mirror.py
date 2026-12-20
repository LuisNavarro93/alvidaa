"""Turn the screen-mirror MJPEG stream into single frames the Roku can show."""

import threading
import time
import urllib.request


class MirrorReader:
    """Reads the stream only while the TV keeps asking for frames."""

    def __init__(self, str_url, flt_idle_s=5.0):
        self.str_url = str_url
        self.flt_idle_s = flt_idle_s
        self.bytes_frame = None
        self.flt_last_request = 0.0
        self.obj_lock = threading.Lock()
        self.bool_running = False

    def latest(self):
        """Return the newest frame (waiting up to 3 s for the first one)."""
        with self.obj_lock:
            self.flt_last_request = time.time()
            # first request after idle: start reading the stream
            if not self.bool_running:
                self.bool_running = True
                self.bytes_frame = None
                threading.Thread(target=self._read, daemon=True).start()
        for _ in range(30):
            if self.bytes_frame is not None:
                return self.bytes_frame
            time.sleep(0.1)
        return None

    def _read(self):
        try:
            # a still screen sends no frames; the long timeout keeps one connection open
            with urllib.request.urlopen(self.str_url, timeout=30) as obj_resp:
                # parse multipart parts: headers, blank line, Content-Length bytes
                while time.time() - self.flt_last_request < self.flt_idle_s:
                    int_len = 0
                    while True:
                        bytes_line = obj_resp.readline()
                        if not bytes_line:
                            return
                        if bytes_line.lower().startswith(b"content-length:"):
                            int_len = int(bytes_line.split(b":")[1])
                        elif bytes_line in (b"\r\n", b"\n") and int_len:
                            break
                    self.bytes_frame = obj_resp.read(int_len)
        except Exception as obj_e:
            print(f"mirror: {obj_e}", flush=True)
        finally:
            # closing the stream lets screen-mirror stop ffmpeg when idle
            with self.obj_lock:
                self.bool_running = False
