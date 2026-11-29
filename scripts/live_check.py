"""Smoke-check a deployed AirAlly URL. Prints nothing secret."""

import json
import sys
import urllib.request


def main() -> None:
    base = sys.argv[1].rstrip("/")
    home = urllib.request.urlopen(base + "/", timeout=20)
    if home.status != 200:
        raise SystemExit("home failed")
    ready = json.load(urllib.request.urlopen(base + "/api/v1/ready", timeout=20))
    if ready.get("status") != "ready":
        raise SystemExit("not ready")
    air = json.load(urllib.request.urlopen(base + "/api/v1/air?lat=28.61&lon=77.21&country=IN", timeout=30))
    if not air.get("aqi", {}).get("valid"):
        raise SystemExit("air invalid")
    print(base)


if __name__ == "__main__":
    main()
