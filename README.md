# India Biennale '26 event map

Unofficial map of events listed on https://indiabiennale.culture.gov.in/ (scraped 2026-12-07).

- `index.html`: Leaflet map + filterable programme list (loads `events.json` and `base.json`)
- `events.json`: 170 events, 14 venues; each event's `occ` is `[from, to, startTime, endTime, place]`
- `base.json`: simplified OpenStreetMap basemap (roads, Yamuna, parks, metro lines in line colours, monument grounds, neighbourhood names)
- `buses.json`: from the Delhi bus static GTFS (DTC + DIMTS, feed v32): stops within ~550 m of each venue, the routes calling there (stop_times), full route shapes (shapes.txt) and trips per day

## Re-scrape

    S=scraper; W=work; mkdir -p $W dl
    curl -sL https://indiabiennale.culture.gov.in/ -o dl/index.html
    curl -sL https://indiabiennale.culture.gov.in/experiences -o dl/experiences.html
    python3 $S/extract.py dl/index.html $W/payload.txt
    python3 $S/extract.py dl/experiences.html $W/experiences.txt
    # then pull the "venues"/"events" arrays into work/raw.json and the 72-item "items" array into work/experiences.json, and run build.py

The homepage embeds all events in its Next.js RSC payload; `/experiences` marks which are performances.
Basemap: `curl --data-urlencode data@scraper/q.overpass https://overpass-api.de/api/interpreter -o dl/osm.json && python3 scraper/base.py dl/osm.json base.json`

Extra basemap layers: `scraper/metro_lines.overpass` (→ q2c.json) and `scraper/heritage_places.overpass` (→ q3.json), then
`python3 scraper/base.py dl/osm.json base.json dl/q2c.json dl/q3.json`.
Buses (current): `python3 scraper/buses_gtfs.py events.json <unzipped GTFS dir> buses.json`.
Buses (old OSM version, gappy): run `scraper/bus_stops_routes.overpass` (→ q4.json), fetch the member ways' geometry with `way(id:…);out geom;` (→ q5.json), then
`python3 scraper/buses.py events.json dl/q4.json dl/q5.json buses.json`.
