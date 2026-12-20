"""Send the TV back to the launcher channel whenever the Roku home screen appears."""

import threading
import time

from scripts import ecp

str_LAUNCHER_ID = "dev"
# the Store and Settings live inside the Roku home, so a menu visit must time out
flt_MENU_PAUSE_S = 600.0


class WatcherState:
    """Shared pause: the 'Roku menu' tile stops bouncing for a while."""

    def __init__(self):
        self.obj_lock = threading.Lock()
        self.flt_pause_until = 0.0

    def pause(self):
        with self.obj_lock:
            self.flt_pause_until = time.time() + flt_MENU_PAUSE_S

    def clear(self):
        with self.obj_lock:
            self.flt_pause_until = 0.0

    def paused(self):
        with self.obj_lock:
            return time.time() < self.flt_pause_until


def run(dict_config, obj_state):
    """Poll the active app and bounce on every switch into the Roku home screen."""
    str_ip = dict_config["str_tv_ip"]
    str_prev = "unknown"
    bool_was_paused = False
    while True:
        try:
            str_now = ecp.active_app_id(str_ip) or "home"
        except Exception:
            # TV off the network: treat the next appearance as a fresh start
            str_now = "offline"
        # opening a real app ends a "Roku menu" visit early
        if str_now not in ("home", "offline", str_LAUNCHER_ID):
            obj_state.clear()
        bool_paused = obj_state.paused()
        # bounce on entering home, or when a menu visit times out while on home
        bool_trigger = str_prev != "home" or (bool_was_paused and not bool_paused)
        if str_now == "home" and bool_trigger and not bool_paused:
            try:
                if ecp.is_power_on(str_ip):
                    ecp.post(str_ip, f"/launch/{str_LAUNCHER_ID}")
                    print("watcher: Roku home -> launcher", flush=True)
            except Exception as obj_e:
                print(f"watcher: {obj_e}", flush=True)
        bool_was_paused = bool_paused
        str_prev = str_now
        time.sleep(dict_config["flt_poll_s"])
