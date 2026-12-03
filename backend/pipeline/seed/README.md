# Seed data

## ferry-schedules.istanbulasim.json

Ferry timetables for 13 routes, taken from https://istanbulasim.com/data/ferry-schedules.json
(file's own `fetchedAtUtc`: 2026-05-24, retrieved 2026-12-03).

**Permission / attribution.** The project owner told us the site belongs to a friend of theirs and
asked us to use the file. Before this goes public, get the site owner's OK in writing and credit
them. The timetables themselves come from the operators (Şehir Hatları, Turyol, Dentur Avrasya,
İDO); check their terms of use before shipping this data in a released app.

**Quality: use as a seed, not as truth.** The file mixes sources (see each route's `notes`):

| Provenance | Routes | Notes |
|---|---|---|
| operator timetable (Şehir Hatları, eff. 2026-05-22) | eminonu-kadikoy, eminonu-uskudar, uskudar-eminonu | best quality; `*`/`**` are footnote markers from the table |
| IBB GTFS | karakoy-kadikoy, karakoy-uskudar, kabatas-kadikoy, yenikapu-adalar, eminonu-bogaz, kadikoy-adalar | IBB "public-transport-gtfs-data" is stale (operator data from 2019-2020, calendar ended 2024-12-31) |
| none stated | yenikapu-yalova (İDO), besiktas-uskudar (Turyol), kabatas-uskudar (Dentur) | unverified |
| operator page | asiyan-uskudar | note says daily service |

The site's own validation report compares none of the routes with an official source
(`officialCompared: 0`). Treat every route except the first group as unverified until checked.

Also missing: terminal coordinates (match names to IBB `deniz_iskele_verisi.geojson`, property
`ISKELE_AD`), weekday/weekend split (one `day` list per direction) and the 'night' lists are empty.
