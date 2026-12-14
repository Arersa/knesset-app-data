"""
Keeps the history of the Knesset plenum seating (plenum-seating.json). The Knesset site has only today's seating
(GetMkDetailsContent PlenumSeatNumber per MK), and it changes when a government forms or an MK is replaced, so votes
of past weeks need the seating of their day. Reads the lobby (current MKs + ministers), then each one's seat, and adds a
new dated seating only when who-sits-where changed. A partial read is never saved.

File: {"seatings": [{"since": first day seen, "last": last day seen, "seats": [[site id, first, last, faction, seat]]}]}
newest first. "since" is the day the change was first seen (the run is daily), not the exact day it happened.
"""
import json
import sys
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

API = "https://knesset.gov.il/WebSiteApi/knessetapi/"
UA = "knesset-app-data (github.com/Arersa/knesset-app-data)"
OUT = Path("plenum-seating.json")
MIN_SEATED = 100  # fewer seats than this = the site answered badly: keep the file as is


def get(path, tries=3):
    for i in range(tries):
        try:
            req = urllib.request.Request(API + path, headers={"Accept": "application/json", "User-Agent": UA})
            with urllib.request.urlopen(req, timeout=90) as r:
                return json.load(r)
        except Exception as e:  # noqa: BLE001 - any network error: try again
            if i == tries - 1:
                raise
            print(f"retry {path}: {e}")
            time.sleep(5 * (i + 1))


def seat_number(v):
    """The site's seat ('43', '' or a number) -> 1..144, else None (same as the app's mkProfileService.seatNumber)"""
    try:
        n = float(str(v if v is not None else "").strip() or "x")
    except ValueError:
        return None
    return int(n) if n.is_integer() and 1 <= n <= 144 else None


def key(seats):
    """Who sits where (and in which faction): names are left out, so a spelling fix on the site is not a new seating"""
    return sorted((s[0], s[4], s[3]) for s in seats)


def merge(data, seats, today):
    """Adds today's seating to the history: the newest entry's 'last' moves on, or a new entry when the seating changed"""
    hist = data.setdefault("seatings", [])
    if hist and key(hist[0]["seats"]) == key(seats):
        hist[0]["last"] = today
        hist[0]["seats"] = seats  # names as the site writes them today
        return False
    hist.insert(0, {"since": today, "last": today, "seats": seats})
    return True


def read_seats():
    lobby = get("MkLobby/GetMkLobbyData?lang=he")
    if not lobby or not lobby.get("mks"):
        raise RuntimeError("lobby: empty response")
    people = {p["MkId"]: p for p in lobby["mks"] + (lobby.get("ministers") or [])}

    def one(p):
        c = get(f"MKs/GetMkDetailsContent?mkId={p['MkId']}&languageKey=he") or {}
        seat = seat_number(c.get("PlenumSeatNumber"))
        faction = (p.get("FactionName") or "").strip() or None
        return [p["MkId"], (p.get("Firstname") or "").strip(), (p.get("Lastname") or "").strip(), faction, seat] if seat else None

    with ThreadPoolExecutor(6) as ex:
        rows = [r for r in ex.map(one, people.values()) if r]
    print(f"{len(rows)} seats of {len(people)} people")
    return sorted(rows, key=lambda r: r[4])


def main():
    seats = read_seats()
    if len(seats) < MIN_SEATED:
        print(f"only {len(seats)} seats: not saved")
        sys.exit(1)
    today = datetime.now(ZoneInfo("Asia/Jerusalem")).strftime("%Y-%m-%d")
    data = json.loads(OUT.read_text()) if OUT.exists() else {"seatings": []}
    changed = merge(data, seats, today)
    OUT.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n")
    print(("new seating" if changed else "same seating") + f"; {len(data['seatings'])} seatings in the file")


if __name__ == "__main__":
    main()
