"""
Keeps the Knesset's office holders with their roles and dates (knesset-officers.json): legal adviser, secretary and deputies, director-general,
sergeant-at-arms, accountant, spokesman. Only the old OData V2 has their roles (KNS_PersonToPosition); V4 has the people without them, and the
Knesset means to close V2. So what was saved is never removed: a V2 that stops answering fails the run and the file stays.

File: {"checked": day, "people": [{"id": PersonID, "first", "last", "f": true = a woman, "roles": [{"code", "from", "to": day or null = now, "k": [Knessets]}]}]}
The codes are not in the published table of roles (KNS_Position): their names are in the app (src/constants/officerRoles.ts).
"""
import json
import time
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime
from pathlib import Path
from zoneinfo import ZoneInfo

V2 = "https://knesset.gov.il/Odata/ParliamentInfo.svc/"
UA = "knesset-app-data (github.com/Arersa/knesset-app-data)"
OUT = Path("knesset-officers.json")
ALERT = Path("officers-alert.txt")  # not committed: the workflow fails after saving when it is there, so GitHub mails it
# 32 / 33 legal adviser, 46 / 63 secretary, 720 / 220688 / 817 deputy secretary, 779 sergeant-at-arms, 23119 director-general, 53 spokesman, 724 accountant
CODES = {32, 33, 46, 53, 63, 720, 724, 779, 817, 23119, 220688}
MIN_ROWS = 80  # there were 83 on 30.12.2026 and they are not deleted: fewer = a bad answer
MAX_GAP = 62  # days between two terms of the same role that are one (the data ends a term with each Knesset)
WOMAN = 250
# Wrong dates in V2: (PersonID, code, date there) -> the right one
FIXES = {
    (1996, 46, "2021-04-01"): "2022-04-01",  # דן מרזוק began on 1.4.2022 (Wikipedia, the news of 1.2022)
    (48, 63, "2021-04-06"): "2022-03-31",  # ירדנה מלר-הורוביץ, until him
}


def get(path, tries=3):
    for i in range(tries):
        try:
            req = urllib.request.Request(V2 + path, headers={"Accept": "application/json", "User-Agent": UA})
            with urllib.request.urlopen(req, timeout=40) as r:
                return json.load(r)["value"]
        except Exception as e:  # noqa: BLE001 - any network error: try again
            if i == tries - 1:
                raise
            print(f"retry {path[:60]}: {e}")
            time.sleep(4 * (i + 1))


def rows(path):
    out, skip = [], 0
    while True:
        page = get(f"{path}&$format=json&$top=100&$skip={skip}")
        out += page
        if len(page) < 100:
            return out
        skip += 100


def ranges(published):
    """Code ranges between the published ones: whatever is in them is a role with no name, also one not seen before"""
    ids = [0, *sorted(published), 2_000_000_000]
    return [(a, b) for a, b in zip(ids, ids[1:]) if b - a > 1]


def terms(items):
    """One person's rows -> roles, a row per Knesset joined into one term"""
    out = []
    for r in sorted(items, key=lambda r: (r["code"], r["from"])):
        last = out[-1] if out and out[-1]["code"] == r["code"] else None
        if last and (last["to"] is None or (date.fromisoformat(r["from"]) - date.fromisoformat(last["to"])).days <= MAX_GAP):
            last["k"] = sorted({*last["k"], *r["k"]})
            last["to"] = None if last["to"] is None or r["to"] is None else max(last["to"], r["to"])
        else:
            out.append(dict(r))
    return sorted(out, key=lambda r: r["from"])


def people_of(raw):
    """V2 rows (with KNS_Person) -> the file's people"""
    by = {}
    for r in raw:
        p, code = r["KNS_Person"], r["PositionID"]
        day = lambda v: FIXES.get((r["PersonID"], code, v[:10]), v[:10]) if v else None  # noqa: E731,B023
        x = by.setdefault(r["PersonID"], {"id": r["PersonID"], "first": p["FirstName"].strip(), "last": p["LastName"].strip(), "f": p["GenderID"] == WOMAN, "roles": []})
        x["roles"].append({"code": code, "from": day(r["StartDate"]), "to": day(r["FinishDate"]), "k": [r["KnessetNum"]]})
    for x in by.values():
        x["roles"] = terms(x["roles"])
    return [by[i] for i in sorted(by)]


def merge(old, new):
    """Who is not in the answer any more stays as saved"""
    ids = {p["id"] for p in new}
    return sorted([*new, *(p for p in old if p["id"] not in ids)], key=lambda p: p["id"])


def alerts(old, new):
    """What a person should look at; said once (the next run compares with this file)"""
    def current(people):
        return {(p["id"], r["code"]): f"{p['first']} {p['last']}" for p in people for r in p["roles"] if r["to"] is None}

    was, now = current(old), current(new)
    known = {r["code"] for p in old for r in p["roles"]} | CODES
    out = [f"role code {c} has no name: add it to src/constants/officerRoles.ts in the app" for c in sorted({r["code"] for p in new for r in p["roles"]} - known)]
    if old:
        out += [f"{who} started ({key[1]})" for key, who in now.items() if key not in was]
        out += [f"{who} left ({key[1]})" for key, who in was.items() if key not in now]
    return out


def main():
    ALERT.unlink(missing_ok=True)
    published = [p["PositionID"] for p in rows("KNS_Position?$orderby=PositionID")]
    if not published:
        raise RuntimeError("KNS_Position is empty")

    def one(r):
        f = urllib.parse.quote(f"PositionID gt {r[0]} and PositionID lt {r[1]}")
        return rows(f"KNS_PersonToPosition?$filter={f}&$expand=KNS_Person&$orderby=PersonToPositionID")

    with ThreadPoolExecutor(4) as ex:
        raw = [r for part in ex.map(one, ranges(published)) for r in part]
    if len(raw) < MIN_ROWS:
        raise RuntimeError(f"only {len(raw)} rows: not saved")
    old = json.loads(OUT.read_text())["people"] if OUT.exists() else []
    people = merge(old, people_of(raw))
    found = alerts(old, people)
    day = datetime.now(ZoneInfo("Asia/Jerusalem")).strftime("%Y-%m-%d")
    OUT.write_text(json.dumps({"checked": day, "people": people}, ensure_ascii=False, indent=1) + "\n")
    if found:
        ALERT.write_text("\n".join(found) + "\n")
    print(f"{len(raw)} rows, {len(people)} people, {sum(r['to'] is None for p in people for r in p['roles'])} current")


if __name__ == "__main__":
    main()
