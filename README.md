# knesset-app-data

Public data for the Knesset app, built by GitHub Actions. No secrets and no personal data here.

- `plenum-youtube.json`: plenum day → the Knesset channel's YouTube videos (id, title, live start/end, seconds), for recordings
  missing on video.knesset.gov.il. Built daily by the `plenum-youtube` workflow (needs the `YT_API_KEY` secret: a YouTube Data API v3 key).
  App URL: https://raw.githubusercontent.com/Arersa/knesset-app-data/main/plenum-youtube.json
- `plenum-seating.json`: history of the plenum seating (who sits in which seat), because the Knesset site has only today's.
  `seatings` newest first: `since` (first day seen), `last` (last day seen), `seats` = [site MkId, first, last, faction, seat, PersonID]
  (PersonID: the MK of the current Knesset with that name; else KNS_MkSiteCode's KnsID when it is a person with that name, e.g. a
  minister who is not an MK; null when unknown. KnsID alone is not the PersonID for most new MKs. Re-check a file: `--fix-ids`).
  Ministers who are not MKs have no faction and their full name in `last`. The copies of 11.12–22.12.2026 (the four after the 9.11 one) miss
  them and seats 145–146: the script did not read them until 23.12.2026.
  Built twice a day (07:00 and 21:00 Israel time; an hour later in summer) by the `plenum-seating` workflow: a new entry only when someone's seat or faction changed. A read that loses more
  than 15 seats at once is kept as `pending` and saved only if the next day's run sees the same (a bad answer from the site is not saved). Seeded with the
  seating of 9.11–10.12.2026 (read 8.12) and the 38th government's from 11.12.2026.
  The run fails (GitHub mails it) without saving when the site's lists lost a field the job reads, and after saving, once, when all the
  ministers who are not MKs disappeared or a seat number above the highest so far showed up. The log names the seats given to several people.
  App URL: https://raw.githubusercontent.com/Arersa/knesset-app-data/main/plenum-seating.json
- `faction-sides.json`: each faction's side (coalition / opposition) by date, because the Knesset site has only today's.
  `factions`: KNS_Faction Id → runs of `side` (true = coalition), `from` and `seen` (first and last day seen, Israel time); `names`; `checked`.
  Built twice a day by the `faction-sides` workflow, from 29.12.2026. No side is written while there is no coalition, or when the site answers badly.
  The run fails (GitHub mails it) when the site answers badly, and once, after saving, when a faction changed sides on days no run saw. That the job
  still runs is checked weekly from the app's repo (`checked`, npm run check:serving).
  App URL: https://raw.githubusercontent.com/Arersa/knesset-app-data/main/faction-sides.json
- `knesset-officers.json`: the Knesset's office holders since 1999 (legal adviser, secretary and deputies, director-general, sergeant-at-arms, accountant,
  spokesman): `id` (PersonID), `first`, `last`, `f` (a woman), `roles` = `code`, `from`, `to` (null = now), `k` (Knessets). Built daily by the `knesset-officers`
  workflow from the old OData V2, the only place with their roles; nobody saved is ever removed, because the Knesset means to close V2. Two wrong dates are fixed in the
  script (FIXES). The run fails (GitHub mails it) when V2 does not answer, and once, after saving, when someone started or left, or a role has no name.
  App URL: https://raw.githubusercontent.com/Arersa/knesset-app-data/main/knesset-officers.json
- `expenses/`: MK expenses from the "contact with the public" budget, 2024 onward, from the Excel files the Knesset publishes twice a year
  (main.knesset.gov.il, mkexpenses.aspx). `mk/<PersonID>.json`: one MK, all years; `suppliers.json`: every supplier with who paid it;
  `source/<year>.json`: all of a year, from which the others are made. Made by hand on the Mac (the site blocks automatic download):
  `npm run update:expenses` in the app's repo.
  App URL: https://raw.githubusercontent.com/Arersa/knesset-app-data/main/expenses/suppliers.json
- `research/knesset25/`: the 25th Knesset's seating rebuilt from two published maps (14.12.2026), not read by the app yet.
- Parked: protocol timings from YouTube auto-captions (YouTube blocks caption downloads from GitHub runners, tested 5.12.2026).

`caption-test` workflow: checks whether YouTube auto-captions can be downloaded from GitHub runners.
