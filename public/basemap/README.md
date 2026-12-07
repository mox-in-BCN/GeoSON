# Offline Philippines basemap

The country overview uses Natural Earth's public-domain 1:10m land, roads and populated places. The Cebu and Davao overlays use the same coastline source with streets from GeoSON's bundled OpenStreetMap extract. Metro Manila continues to use its bundled raster basemap.

- Natural Earth public domain map data. [Terms of use](https://www.naturalearthdata.com/about/terms-of-use/)
- © OpenStreetMap contributors. See the [bundled road data notice](../../backend/data/README.md) and [OpenStreetMap copyright and license](https://www.openstreetmap.org/copyright).

The three added map assets total about 2 MB unpacked and add about 0.6 MB to the ZIP. The map overview is separate from the routing data, which covers the local study regions.

To regenerate the assets, install the routing dependencies and `pyshp` in the Python environment. Download the Natural Earth land, roads and populated places ZIPs and run the generator from the repository root.

```bash
python scripts/bundle_philippines_basemap.py ne_10m_land.zip ne_10m_roads.zip ne_10m_populated_places.zip
```

- Land. [Natural Earth physical vectors](https://www.naturalearthdata.com/downloads/10m-physical-vectors/10m-land/)
- Roads. [Natural Earth roads](https://www.naturalearthdata.com/downloads/10m-cultural-vectors/roads/)
- Populated places. [Natural Earth populated places](https://www.naturalearthdata.com/downloads/10m-cultural-vectors/10m-populated-places/)
