"""
Keeps the history of the Knesset plenum seating (plenum-seating.json). The Knesset site has only today's seating
(GetMkDetailsContent PlenumSeatNumber per MK), and it changes when a government forms or an MK is replaced, so votes
of past weeks need the seating of their day. Reads the lobby (current MKs + ministers), then each one's seat, and adds a
new dated seating only when who-sits-where changed. A partial read is never saved: a failed request stops the run, and a
read that loses more than MAX_LOST seats at once against the newest copy (the site answering with empty seats) is kept
aside as "pending" and saved only when the next run sees the same seating (a real change stays; a bad answer does not).

File: {"seatings": [{"since": first day seen, "last": last day seen, "seats": [[site id, first, last, faction, seat, PersonID]]}]}
PersonID = the Knesset data's id (KNS_MkSiteCode: SiteId -> KnsID), null when the site id is not there yet; the app matches by it
before names (spellings differ between the site and the data).
newest first. "since" is the day the change was first seen (the run is daily), not the exact day it happened.
"""
import json
import re
import sys
import time
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

API = "https://knesset.gov.il/WebSiteApi/knessetapi/"
ODATA = "https://knesset.gov.il/OdataV4/ParliamentInfo/"
UA = "knesset-app-data (github.com/Arersa/knesset-app-data)"
OUT = Path("plenum-seating.json")
ALERT = Path("seating-alert.txt")  # not committed: the workflow fails after saving when it is there, so GitHub mails it
MIN_SEATED = 60  # fewer seats than this = the site answered badly, whatever the history says
MAX_LOST = 15  # more people losing their seat at once than this = wait for a second run to confirm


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
    """The site's seat ('43', '' or a number) -> a whole number from 1, else None. No upper limit: seats are added (144 in 11.2026, 146 in
    12.2026), and one the app's map does not know yet is still kept here"""
    try:
        n = float(str(v if v is not None else "").strip() or "x")
    except ValueError:
        return None
    return int(n) if n.is_integer() and n >= 1 else None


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


def lost(prev, seats):
    """People with a seat in prev and none now (left the Knesset, or the site gave them no seat)"""
    now = {s[0] for s in seats}
    return [s for s in prev if s[0] not in now]


def guard(data, seats, today):
    """'save', or 'pending' when the read loses more than MAX_LOST seats and was not seen before: data['pending'] keeps it.
    A pending read seen again (same seating) is saved, dated from the day it was first seen."""
    hist = data.get("seatings") or []
    pend = data.get("pending")
    if not hist or len(lost(hist[0]["seats"], seats)) <= MAX_LOST:
        data.pop("pending", None)
        return "save", today
    if pend and key(pend["seats"]) == key(seats):
        data.pop("pending", None)
        return "save", pend["since"]
    data["pending"] = {"since": today, "seats": seats}
    return "pending", today


def person_ids():
    """Knesset site id -> PersonID (KNS_MkSiteCode, ~1,200 rows, 100 a page). {} on failure: the seats are saved without ids"""
    out, skip = {}, 0
    try:
        while True:
            req = urllib.request.Request(f"{ODATA}KNS_MkSiteCode?$top=100&$skip={skip}", headers={"Accept": "application/json", "User-Agent": UA})
            with urllib.request.urlopen(req, timeout=90) as r:
                rows = json.load(r)["value"]
            out.update({row["SiteId"]: row["KnsID"] for row in rows})
            if len(rows) < 100:
                return out
            skip += 100
    except Exception as e:  # noqa: BLE001
        print(f"person ids failed: {e}")
        return {}


def odata(path):
    """All rows of an OData V4 query (100 a page)"""
    out, skip = [], 0
    while True:
        sep = "&" if "?" in path else "?"
        req = urllib.request.Request(f"{ODATA}{path}{sep}$skip={skip}", headers={"Accept": "application/json", "User-Agent": UA})
        with urllib.request.urlopen(req, timeout=90) as r:
            rows = json.load(r)["value"]
        out += rows
        if len(rows) < 100:
            return out
        skip += 100


def people_by_id(ids):
    """KNS_Person names by PersonID, 10 ids a request (longer filters fail)"""
    ids, out = sorted(set(i for i in ids if i)), {}
    for i in range(0, len(ids), 10):
        f = urllib.parse.quote(" or ".join(f"Id eq {x}" for x in ids[i:i + 10]))
        out.update({p["Id"]: p for p in odata(f"KNS_Person?$select=Id,FirstName,LastName&$filter={f}")})
    return out


def knesset_mks():
    """Everyone who has been an MK in the current Knesset: PersonID -> KNS_Person row ({} on failure)"""
    try:
        now = odata("KNS_PersonToPosition?$select=KnessetNum&$top=1&$filter=" + urllib.parse.quote("PositionID eq 54 and IsCurrent eq true"))
        k = max(r["KnessetNum"] for r in now)
        rows = odata("KNS_PersonToPosition?$select=PersonID&$filter=" + urllib.parse.quote(f"PositionID eq 54 and KnessetNum eq {k}"))
        return people_by_id(r["PersonID"] for r in rows)
    except Exception as e:  # noqa: BLE001
        print(f"MKs failed: {e}")
        return {}


NIQQUD = re.compile("[\u0591-\u05C7]")


def norm(t):
    """Hebrew name for comparing: no vowel marks, quotes or hyphens, single spaces"""
    return re.sub(r"\s+", " ", re.sub("[\"'\u05F3\u05F4-]", " ", NIQQUD.sub("", t or ""))).strip()


def name_forms(first, last):
    """The full names a person may go by: 'first last', also with the bracketed first name ('יאיא (יאיר)') or without it.
    The site's ministers list has no first name: the full name is in last."""
    first = first or ""
    firsts = {norm(first), norm(re.sub(r"\([^)]*\)", "", first))} | {norm(m) for m in re.findall(r"\(([^)]*)\)", first)}
    return {norm(f"{f} {last or ''}") for f in firsts}


def same_name(a, b):
    """The same full name, or one adds a word at the end (the site's 'אוחנה חכמון' for 'אוחנה')"""
    return any(x == y or x.startswith(y + " ") or y.startswith(x + " ") for x in a for y in b if x and y)


def resolve_ids(seats, mks, known):
    """
    Each seat row's PersonID as the 6th field. KNS_MkSiteCode.KnsID (the 6th field coming in) is not the PersonID for most MKs
    of the 26th Knesset (found 14.12.2026), so: the MK of this Knesset with the same name (one only); else the KnsID when it is a
    person with that name (known: KNS_Person rows, e.g. a minister who is not an MK this term); else null.
    """
    out = []
    for s in seats:
        forms = name_forms(s[1], s[2])
        hits = [pid for pid, p in mks.items() if same_name(forms, name_forms(p["FirstName"], p["LastName"]))]
        kns = s[5] if len(s) > 5 else None
        p = known.get(kns)
        pid = hits[0] if len(hits) == 1 else kns if p and same_name(forms, name_forms(p["FirstName"], p["LastName"])) else None
        out.append(s[:5] + [pid])
    return out


def with_ids(seats, ids):
    """Each seat row gets its PersonID as the 6th field (null when unknown): by site id from KNS_MkSiteCode, then checked by name"""
    raw = [s[:5] + [ids.get(s[0])] for s in seats]
    return resolve_ids(raw, knesset_mks(), people_by_id_safe(s[5] for s in raw))


def people_by_id_safe(ids):
    try:
        return people_by_id(ids)
    except Exception as e:  # noqa: BLE001
        print(f"people failed: {e}")
        return {}


def fix_ids(data):
    """Re-check the PersonIDs of every saved seating (python plenum_seating.py --fix-ids)"""
    mks = knesset_mks()
    known = people_by_id_safe(s[5] for c in data["seatings"] for s in c["seats"] if len(s) > 5)
    for c in data["seatings"]:
        c["seats"] = resolve_ids(c["seats"], mks, known)
    return data


def people_of(lobby):
    """The current MKs, and the ministers who are not MKs (Norwegian law, or never elected): the lobby has those only in
    governmentPositions, a row per role, with the full name in one field and no faction"""
    people = {p["MkId"]: p for p in lobby["mks"]}
    for g in lobby.get("governmentPositions") or []:
        if g.get("IsMk") is False and g.get("MkId") and (g.get("Fullname") or "").strip() and g["MkId"] not in people:
            people[g["MkId"]] = {"MkId": g["MkId"], "Firstname": "", "Lastname": g["Fullname"], "FactionName": None}
    return people


def check_lobby(lobby):
    """The fields the job reads are there; else stop, nothing saved (the ministers were lost for 11 days in 12.2026 with every run green)"""
    if not lobby or not lobby.get("mks"):
        raise RuntimeError("lobby: empty response")
    gov = lobby.get("governmentPositions")
    if not gov:
        raise RuntimeError("lobby: no governmentPositions (the ministers' list): did the site change?")
    for name, rows, fields in (("mks", lobby["mks"], ("MkId", "Firstname", "Lastname", "FactionName")), ("governmentPositions", gov, ("MkId", "Fullname", "IsMk"))):
        missing = [f for f in fields if not any(f in r for r in rows)]
        if missing:
            raise RuntimeError(f"lobby: {name} has no {', '.join(missing)}: did the site change?")


def shared_seats(seats):
    """Seats given to several people: {seat: [names]}"""
    by = {}
    for s in seats:
        by.setdefault(s[4], []).append(f"{s[1]} {s[2]}".strip())
    return {n: names for n, names in sorted(by.items()) if len(names) > 1}


def alerts(old, seats):
    """What a person should look at, against all the older copies / the newest one. Said once: the next run compares with this copy"""
    if not old:
        return []
    out = []
    not_mk = lambda rows: [s for s in rows if not s[3] and not s[1]]  # noqa: E731
    if not_mk(old[0]["seats"]) and not not_mk(seats):
        out.append("no seated minister who is not an MK, and the copy before had some: a new government, or the site's list changed")
    top = max(s[4] for c in old for s in c["seats"])
    new = sorted({s[4] for s in seats if s[4] > top})
    if new:
        out.append(f"new seat numbers {new} (the highest so far was {top}): add them to the app's map (src/utils/plenumSeats.ts)")
    return out


def read_seats():
    lobby = get("MkLobby/GetMkLobbyData?lang=he")
    check_lobby(lobby)
    people = people_of(lobby)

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
    seats = with_ids(read_seats(), person_ids())
    if len(seats) < MIN_SEATED:
        print(f"only {len(seats)} seats: not saved")
        sys.exit(1)
    today = datetime.now(ZoneInfo("Asia/Jerusalem")).strftime("%Y-%m-%d")
    data = json.loads(OUT.read_text()) if OUT.exists() else {"seatings": []}
    for n, names in shared_seats(seats).items():
        print(f"shared seat {n}: {', '.join(names)}")
    found = alerts(data.get("seatings") or [], seats)
    action, since = guard(data, seats, today)
    if action == "pending":
        gone = lost(data["seatings"][0]["seats"], seats)
        print(f"{len(gone)} seats lost at once: kept as pending until the next run confirms it")
        changed = False
    else:
        changed = merge(data, seats, today)
        if changed and since != today:
            data["seatings"][0]["since"] = since
    OUT.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n")
    ALERT.unlink(missing_ok=True)
    if found and action == "save":
        ALERT.write_text("\n".join(found) + "\n")
    print(("new seating" if changed else "same seating") + f"; {len(data['seatings'])} seatings in the file")


if __name__ == "__main__":
    if sys.argv[1:] == ["--fix-ids"]:
        OUT.write_text(json.dumps(fix_ids(json.loads(OUT.read_text())), ensure_ascii=False, indent=1) + "\n")
    else:
        main()
