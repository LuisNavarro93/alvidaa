"""Minimal Roku External Control Protocol (ECP) client."""

import urllib.request
import xml.etree.ElementTree as ET


def get(str_tv_ip, str_path, flt_timeout=3.0):
    """GET an ECP path and return the raw bytes."""
    with urllib.request.urlopen(f"http://{str_tv_ip}:8060{str_path}", timeout=flt_timeout) as obj_resp:
        return obj_resp.read()


def post(str_tv_ip, str_path):
    """POST an ECP command (launch, keypress)."""
    obj_req = urllib.request.Request(f"http://{str_tv_ip}:8060{str_path}", data=b"", method="POST")
    with urllib.request.urlopen(obj_req, timeout=3) as obj_resp:
        return obj_resp.status


def apps(str_tv_ip):
    """Return installed apps as {name: id}, skipping the sideloaded launcher."""
    obj_root = ET.fromstring(get(str_tv_ip, "/query/apps"))
    # input names use non-breaking spaces ("HDMI\xa01"); normalize for matching
    return {obj_a.text.replace("\xa0", " "): obj_a.get("id")
            for obj_a in obj_root.findall("app") if obj_a.get("id") != "dev"}


def active_app_id(str_tv_ip):
    """Return the foreground app id; None means the Roku home screen."""
    obj_app = ET.fromstring(get(str_tv_ip, "/query/active-app")).find("app")
    # the home screen is an app too ("Roku Dynamic Menu"), marked type="home"
    if obj_app is None or obj_app.get("type") == "home":
        return None
    return obj_app.get("id")


def is_power_on(str_tv_ip):
    """True only when the screen is on (never wake the TV from standby)."""
    return b"<power-mode>PowerOn</power-mode>" in get(str_tv_ip, "/query/device-info")
