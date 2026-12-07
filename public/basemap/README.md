# Offline Philippines basemap

The country overview uses Natural Earth's public-domain 1:10m land, roads and populated places. The Cebu and Davao overlays use OpenStreetMap coastlines, streets, selected building footprints, and green and water areas from the same Geofabrik snapshot as GeoSON’s routing data. Natural Earth supplies the national overview and a fallback for unclassified coastal faces. The detail assets and Leaflet share Web Mercator (EPSG:3857) and a single set of image bounds. Metro Manila continues to use its bundled raster basemap.

- Natural Earth public domain map data. [Terms of use](https://www.naturalearthdata.com/about/terms-of-use/)
- © OpenStreetMap contributors. See the [bundled road data notice](../../backend/data/README.md) and [OpenStreetMap copyright and license](https://www.openstreetmap.org/copyright).

The national map overview is separate from the routing data, which covers the local study regions.

To regenerate the assets, install the routing dependencies and `pyshp` in the Python environment. Download the Natural Earth land, roads and populated places ZIPs plus the [Geofabrik Philippines snapshot](https://download.geofabrik.de/asia/philippines.html). Create two extracts with Osmium Tool. The extracts leave a margin beyond the displayed bounds so coastlines can be joined at the edges.

```bash
osmium extract -s complete_ways -b 123.53,9.81,124.20,10.89 philippines-latest.osm.pbf -o cebu-detail.osm.pbf
osmium extract -s complete_ways -b 125.16,6.70,125.89,7.54 philippines-latest.osm.pbf -o davao-detail.osm.pbf
python scripts/bundle_philippines_basemap.py ne_10m_land.zip ne_10m_roads.zip ne_10m_populated_places.zip --cebu-osm cebu-detail.osm.pbf --davao-osm davao-detail.osm.pbf
```

- Land. [Natural Earth physical vectors](https://www.naturalearthdata.com/downloads/10m-physical-vectors/10m-land/)
- Roads. [Natural Earth roads](https://www.naturalearthdata.com/downloads/10m-cultural-vectors/roads/)
- Populated places. [Natural Earth populated places](https://www.naturalearthdata.com/downloads/10m-cultural-vectors/10m-populated-places/)
