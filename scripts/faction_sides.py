"""
Keeps each faction's side (coalition / opposition) by date (faction-sides.json). The Knesset site has only today's side, MK by MK
(IsCoalition), so a faction that changes sides would lose its old one. Run daily; the app joins this with what each phone saw.

File: {"checked": day, "factions": {"<KNS_Faction Id>": [{"side": true = coalition, "from": first day seen, "seen": last day seen}]}, "names": {...}}
Days are Israel time, oldest run first. The same form and rules as the app's src/utils/sideHistory.ts. A day the run failed on is a hole
between "seen" and the next "from", never a guess.
"""
import json
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from plenum_seating import get

OUT = Path("faction-sides.json")
MIN_MKS = 100  # fewer than this = the site answered badly


def sides_of(mks):
    """Faction id -> side, by most of its MKs (a tie: left out). {} while there is no coalition: the site says False for everyone until a
    government is sworn in, and marks the MKs one by one that night, so fewer than a quarter counts as none (as in the app)"""
    if len(mks) < MIN_MKS:
        raise RuntimeError(f"lobby: only {len(mks)} MKs")
    if not all("IsCoalition" in m and "FactionId" in m for m in mks):
        raise RuntimeError("lobby: no IsCoalition / FactionId: did the site change?")
    if sum(m["IsCoalition"] is True for m in mks) < len(mks) / 4:
        return {}
    votes = {}
    for m in mks:
        if m["FactionId"] is not None and m["IsCoalition"] is not None:
            votes.setdefault(str(m["FactionId"]), []).append(bool(m["IsCoalition"]))
    return {f: sum(v) * 2 > len(v) for f, v in votes.items() if sum(v) * 2 != len(v)}


def record(runs, side, day):
    """One faction's runs with what was seen on this day"""
    last = runs[-1] if runs else None
    if last and last["seen"] > day:
        return runs
    if last and last["side"] == side:
        return [*runs[:-1], {**last, "seen": day}]
    if last and last["from"] == day:  # changed again on the day it began: the later answer
        if len(runs) > 1:
            return [*runs[:-2], {**runs[-2], "seen": day}]
        return [{"side": side, "from": day, "seen": day}]
    return [*runs, {"side": side, "from": day, "seen": day}]


def main():
    mks = (get("MkLobby/GetMkLobbyData?lang=he") or {}).get("mks") or []
    sides = sides_of(mks)
    if not sides:
        print("no coalition now: nothing saved")
        return
    day = datetime.now(ZoneInfo("Asia/Jerusalem")).strftime("%Y-%m-%d")
    data = json.loads(OUT.read_text()) if OUT.exists() else {"factions": {}, "names": {}}
    for f, side in sides.items():
        old = data["factions"].get(f, [])
        data["factions"][f] = record(old, side, day)
        if old and old[-1]["side"] != side:
            print(f"faction {f} changed sides: {'coalition' if side else 'opposition'}")
    data["names"].update({str(m["FactionId"]): (m.get("FactionName") or "").strip() for m in mks if m["FactionId"] is not None})
    data["checked"] = day
    OUT.write_text(json.dumps(data, ensure_ascii=False, indent=1, sort_keys=True) + "\n")
    print(f"{len(sides)} factions, {sum(sides.values())} in the coalition")


if __name__ == "__main__":
    main()
