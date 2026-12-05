"""
Maps plenum days to the Knesset channel's YouTube videos ("שידור חי | מליאת הכנסת | 1.12.26").
Reads the channel's uploads playlist (1 quota unit per 50 videos) back to LOOKBACK_DAYS, then video details
(live start/end, duration). Merges into plenum-youtube.json (history is kept). Needs YT_API_KEY.
"""
import json
import os
import re
import sys
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

CHANNEL = "UCpjNXONNE-JUz7QACB1Cgcw"  # ערוץ כנסת 99 (@KnessetTV)
UPLOADS = "UU" + CHANNEL[2:]
LOOKBACK_DAYS = int(os.environ.get("LOOKBACK_DAYS", "14"))
OUT = Path("plenum-youtube.json")
API = "https://www.googleapis.com/youtube/v3/"
DATE = re.compile(r"(\d{1,2})\.(\d{1,2})\.(\d{2}|\d{4})(?!\d)")


def get(path, **params):
    params["key"] = os.environ["YT_API_KEY"]
    with urllib.request.urlopen(API + path + "?" + urllib.parse.urlencode(params), timeout=30) as r:
        return json.load(r)


def plenum_day(title):
    """'2026-12-01' for a full plenum broadcast title, else None (clips, committees)."""
    if "מליאת הכנסת" not in title or "שידור חי" not in title:
        return None
    m = DATE.search(title)
    if not m:
        return None
    d, mo, y = int(m[1]), int(m[2]), int(m[3])
    y = y + 2000 if y < 100 else y
    try:
        return datetime(y, mo, d).strftime("%Y-%m-%d")
    except ValueError:
        return None


def iso_seconds(dur):
    """PT5H59M50S -> 21590"""
    m = re.fullmatch(r"P(?:(\d+)D)?T?(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", dur or "")
    if not m:
        return None
    d, h, mi, s = (int(x or 0) for x in m.groups())
    return d * 86400 + h * 3600 + mi * 60 + s


def main():
    since = datetime.now(timezone.utc) - timedelta(days=LOOKBACK_DAYS)
    found = {}
    token = None
    while True:
        params = {"part": "snippet", "playlistId": UPLOADS, "maxResults": 50}
        if token:
            params["pageToken"] = token
        page = get("playlistItems", **params)
        old = False
        for it in page.get("items", []):
            sn = it["snippet"]
            if datetime.fromisoformat(sn["publishedAt"].replace("Z", "+00:00")) < since:
                old = True
                continue
            day = plenum_day(sn["title"])
            if day:
                found[sn["resourceId"]["videoId"]] = (day, sn["title"])
        token = page.get("nextPageToken")
        if old or not token:
            break

    videos = {}
    ids = list(found)
    for i in range(0, len(ids), 50):
        for v in get("videos", part="contentDetails,liveStreamingDetails", id=",".join(ids[i:i + 50])).get("items", []):
            live = v.get("liveStreamingDetails", {})
            if "actualEndTime" not in live and "actualStartTime" in live:
                continue  # still live: added once it ends
            day, title = found[v["id"]]
            videos.setdefault(day, []).append({
                "id": v["id"],
                "title": title,
                "start": live.get("actualStartTime"),
                "end": live.get("actualEndTime"),
                "seconds": iso_seconds(v["contentDetails"].get("duration")),
            })

    data = json.loads(OUT.read_text()) if OUT.exists() else {"days": {}}
    for day, vs in videos.items():
        data["days"][day] = sorted(vs, key=lambda x: x["start"] or "")
    data["days"] = dict(sorted(data["days"].items(), reverse=True))
    OUT.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n")
    print(f"{len(found)} plenum videos in {len(videos)} days; {len(data['days'])} days in the file")


if __name__ == "__main__":
    if not os.environ.get("YT_API_KEY"):
        print("YT_API_KEY secret is not set: skipping")
        sys.exit(0)
    main()
