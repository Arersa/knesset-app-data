# knesset-app-data

Public data for the Knesset app, built by GitHub Actions. No secrets and no personal data here.

- `plenum-youtube.json`: plenum day → the Knesset channel's YouTube videos (id, title, live start/end, seconds), for recordings
  missing on video.knesset.gov.il. Built daily by the `plenum-youtube` workflow (needs the `YT_API_KEY` secret: a YouTube Data API v3 key).
  App URL: https://raw.githubusercontent.com/Arersa/knesset-app-data/main/plenum-youtube.json
- Parked: protocol timings from YouTube auto-captions (YouTube blocks caption downloads from GitHub runners, tested 5.12.2026).

`caption-test` workflow: checks whether YouTube auto-captions can be downloaded from GitHub runners.
