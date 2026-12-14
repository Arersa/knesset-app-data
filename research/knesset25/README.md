# 25th Knesset plenum seating (research, not read by the app yet)

The Knesset site keeps only today's seating, so the 25th Knesset (2022-2026) was rebuilt on 14.12.2026 from:

- `seating-2022-11-15.json`: the temporary seating from the swearing-in (15.11.2022) until the Speaker changed (13.12.2022).
  Read from the Knesset spokesperson's map (Srugim, 14.11.2022). Checked against 44 Wayback seats: 37 the same.
- `seating-2022-12-30.json`: the seating of the 37th government (Netanyahu), from 30.12.2022. Read from the spokesperson's
  map "updated to 30.12.22" (Srugim, 29.12.2022). 121 people, every name matched to KNS_Person.
- `moves.json`: 52 people who are not serving now: their seat on the 30.12.2022 map, their last seat on the Knesset site
  (where they sat when they left), and their roles with dates. Most moves follow a role change (minister in or out,
  a faction leaving the coalition); some columns shifted by 1-2 seats when neighbours left.

Seat numbers follow the app's hall layout (knesset-app utils/plenumSeats): 1 = the Speaker's chair, 2-28 the government
table, 29-68 right wing and 69-108 left wing (as drawn, chair at the bottom), 109-144 the rows facing the chair.
Unsure: the back row facing the chair has 16 cells on these maps (12 in the layout); those people are under `unsure`.
