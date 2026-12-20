"""roku-home: clean home screen backend for the ATVIO Roku TV."""

import threading

from scripts import watcher, web

__version__ = "1.0.0"

dict_CONFIG = {
    "str_tv_ip": "<tv-ip>",
    "int_port": 8770,
    # tiles in display order, matched by the app name the TV reports
    "lst_apps": [
        "Playlet", "Netflix", "Prime Video", "Disney Plus", "Apple TV",
        "ViX: TV, Futbol y Noticias", "Jellyfin", "Spotify Music",
        "HDMI 1 (ARC)", "HDMI 2", "TV en vivo",
    ],
    # photos already downloaded by alvidaa's slideshow (read only)
    "str_slides_dir": "../../slides-cache",
    "flt_poll_s": 1.0,
    # the server's own desktop as an MJPEG stream (screen-mirror service)
    "str_mirror_url": "http://127.0.0.1:3010/",
}


if __name__ == "__main__":
    # watcher bounces the Roku home screen to the launcher channel
    obj_state = watcher.WatcherState()
    threading.Thread(target=watcher.run, args=(dict_CONFIG, obj_state), daemon=True).start()
    # web serves the launcher channel: apps, icons, photos, launches
    web.serve(dict_CONFIG, obj_state)
