# Bundled road network

`metro-roads.osm.pbf` is about 29 MB and contains 465,426 supported OpenStreetMap road ways and their referenced nodes for the GeoSON study regions around Metro Manila, Cebu and Davao. The app uses this derivative road database under the Open Database License (ODbL) 1.0.

© OpenStreetMap contributors. [OpenStreetMap copyright and license](https://www.openstreetmap.org/copyright)

Source snapshot from [Geofabrik Philippines](https://download.geofabrik.de/asia/philippines.html), with replication timestamp 1 December 2026 at 5:26 a.m. Philippine time (30 November 2026 at 21:26 UTC). The extraction keeps roads that touch an included study region. The routing engine clips edges at the bounds in [road_network.py](../road_network.py).

To rebuild from a local copy of the source snapshot, install the project dependencies and run this command from the repository root.

```bash
python scripts/bundle_roads.py philippines-latest.osm.pbf metro-roads-updated.osm.pbf
```

Use `GEOSON_OSM_FILES` to try the refreshed extract before replacing the bundled file. The road data and the editable traffic assumptions are maintained separately.
