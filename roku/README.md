# Roku clean home

The same idea as alvidaa, for Roku TVs: a launcher channel replaces the Roku home screen.

- `channel/`: SceneGraph launcher channel (sideloaded in the dev slot). Shows the clock,
  alvidaa's photo slideshow, app tiles, a screen-mirror view, and keeps the idle screen away
  for up to 2 h after the last remote press.
- `server/`: stdlib-only Python backend. Serves the app list, icons, photos and mirror frames,
  launches apps over ECP, and sends the TV back to the launcher when the Roku home appears.
  The "Roku menu" tile pauses that for 10 min (Store and Settings live inside the Roku home).

## Setup

1. Roku: enable developer mode (Home x3, Up x2, Right, Left, Right, Left, Right) and set a password.
2. Set `<tv-ip>` in `server/main.py` and `<server-ip>` in `channel/components/HomeScene.xml`.
3. Server: `cp ../deploy/systemd/roku-home.service ~/.config/systemd/user/ && systemctl --user enable --now roku-home`
4. Channel: `cd channel && zip -qr ../home.zip manifest source components images`, then
   `curl --digest -u rokudev:<password> -F mysubmit=Install -F archive=@../home.zip http://<tv-ip>/plugin_install`
5. Install Playlet from the Roku Channel Store for ad-free YouTube; it shows up as the first tile.
