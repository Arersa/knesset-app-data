# 25th Knesset plenum seating (research, not read by the app yet)

The Knesset site keeps only today's seating, so the 25th Knesset (2022-2026) was rebuilt on 14.12.2026 from:

- `seating-2022-11-15.json`: the temporary seating from the swearing-in (15.11.2022) until the Speaker changed (13.12.2022).
  Read from the Knesset spokesperson's map (Srugim, 14.11.2022). Checked against 44 Wayback seats: 37 the same.
- `seating-2022-12-30.json`: the seating of the 37th government (Netanyahu), from 30.12.2022. Read from the spokesperson's
  map "updated to 30.12.22" (Srugim, 29.12.2022). 121 people, every name matched to KNS_Person.
- `moves.json`: 52 people who are not serving now: their seat on the 30.12.2022 map, their last seat on the Knesset site
  (where they sat when they left), and their roles with dates. Most moves follow a role change (minister in or out,
  a faction leaving the coalition); some columns shifted by 1-2 seats when neighbours left.

- `events.json` (14.12.2026): every dated change between the government's start (30.12.2022) and the 26th Knesset, from
  KNS_PersonToPosition: 37 minister changes (in / out of the government) and 92 MK changes (in / out of the Knesset). These are
  the days seats may have moved. Main ones: 12.10.2023 National Unity joins (Gantz, Eisenkot, Sa'ar, Tropper, Shasha-Biton);
  27.3.2024 Sa'ar and Shasha-Biton out; 13.6.2024 Gantz, Eisenkot, Tropper out; 30.9.2024 Sa'ar in; 8.11.2024 Gallant out,
  Elkin in; 21.1.2025 Otzma Yehudit out, back 19.3.2025; 15–22.7.2025 UTJ and Shas ministers out.
  Not found (14.12.2026): any published seating map between 30.12.2022 and the end of the term (web search), and the Internet Archive has
  the site's seat API (GetMkDetailsContent) only for Nov–Dec 2022 plus one MK on 6.3.2023 (the lobby captures of 26.6.2025 carry
  no seats). So where people sat between these days is not known.

Seat numbers follow the app's hall layout (knesset-app utils/plenumSeats): 1 = the Speaker's chair, 2-28 the government
table, 29-68 right wing and 69-108 left wing (as drawn, chair at the bottom), 109-144 the rows facing the chair.
Unsure: the back row facing the chair has 16 cells on these maps (12 in the layout); those people are under `unsure`.
