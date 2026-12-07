"""Render GeoSON's offline overview and city detail from public geographic datasets.

Install pyshp in the routing environment, then pass the three Natural Earth
1:10m ZIP files (land, roads, populated places). City streets come from GeoSON's
bundled OpenStreetMap extract. This script never accepts study locations.
"""
import argparse
import json
import math
from pathlib import Path

import osmium
import shapefile
from shapely import box, make_valid
from shapely.geometry import LineString, mapping, shape

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / 'public' / 'basemap'
COUNTRY = (114.0, 4.5, 127.25, 21.5)
CITIES = {
    'cebu': (123.55, 9.83, 124.18, 10.87),
    'davao': (125.18, 6.72, 125.87, 7.52),
}
CLASSES = {
    'residential': ('#fffdfa', 1.5), 'unclassified': ('#faf8ed', 1.8),
    'tertiary': ('#f3dfb0', 2.6), 'secondary': ('#e9c584', 3.3),
    'primary': ('#daa66b', 4.4), 'trunk': ('#d59b66', 4.8), 'motorway': ('#cd8b6d', 5.3),
}
LABELS = {
    'cebu': [('Cebu City', 123.900, 10.306), ('Mandaue', 123.931, 10.344),
             ('Lapu-Lapu', 123.963, 10.315), ('Talisay', 123.850, 10.247),
             ('Consolacion', 123.964, 10.380), ('Liloan', 123.999, 10.403),
             ('Minglanilla', 123.795, 10.245), ('Danao', 124.025, 10.521)],
    'davao': [('Davao City', 125.608, 7.073), ('Buhangin', 125.609, 7.121),
              ('Toril', 125.496, 7.023), ('Tibungco', 125.648, 7.197),
              ('Sasa', 125.658, 7.132), ('Samal', 125.711, 7.086),
              ('Panabo', 125.687, 7.308), ('Santa Cruz', 125.414, 6.834)],
}


def parts(geometry, kind):
    if geometry.is_empty:
        return
    if geometry.geom_type == kind:
        yield geometry
    elif hasattr(geometry, 'geoms'):
        for item in geometry.geoms:
            yield from parts(item, kind)


def clipped(reader, bounds, kind, tolerance):
    extent = box(*bounds)
    for item in reader.iterShapes(bbox=bounds):
        geometry = shape(item.__geo_interface__)
        if not geometry.is_valid:
            geometry = make_valid(geometry)
        yield from parts(geometry.intersection(extent).simplify(tolerance), kind)


def feature(geometry, kind):
    return dict(type='Feature', properties={'kind': kind}, geometry=mapping(geometry))


def national(land, roads, places):
    features = [feature(box(*COUNTRY), 'water')]
    features.extend(feature(p, 'land') for p in clipped(land, COUNTRY, 'Polygon', .0025))
    features.extend(feature(p, 'road') for p in clipped(roads, COUNTRY, 'LineString', .003))
    labels = []
    for item in places.iterShapeRecords(bbox=COUNTRY):
        if item.record['ISO_A2'] != 'PH':
            continue
        lon, lat = item.shape.points[0]
        labels.append(dict(name=item.record['NAME'], lat=lat, lon=lon,
                           zoom=max(5, min(9, item.record['MIN_ZOOM']))))
    return dict(shapes=dict(type='FeatureCollection', features=features), labels=labels)


def mercator(lat):
    return math.asinh(math.tan(math.radians(lat))) * 180 / math.pi


def projection(bounds):
    west, south, east, north = bounds
    scale = 3000
    return (lambda lon, lat: (round((lon-west)*scale), round((mercator(north)-mercator(lat))*scale)),
            (round((east-west)*scale), round((mercator(north)-mercator(south))*scale)))


def path(coords, project, closed=False):
    points = []
    for lon, lat in coords:
        point = project(lon, lat)
        if not points or points[-1] != point:
            points.append(point)
    if len(points) < 2:
        return ''
    return 'M' + ' '.join(f'{x},{y}' for x, y in points) + ('Z' if closed else '')


def city_maps(land):
    paths = {city: {road: [] for road in CLASSES} for city in CITIES}
    projections = {city: projection(bounds) for city, bounds in CITIES.items()}
    extents = {city: box(*bounds) for city, bounds in CITIES.items()}
    source = ROOT / 'backend' / 'data' / 'metro-roads.osm.pbf'
    processor = osmium.FileProcessor(source, osmium.osm.NODE | osmium.osm.WAY)
    for way in processor.with_locations().with_filter(osmium.filter.EntityFilter(osmium.osm.WAY)):
        road = way.tags.get('highway', '').removesuffix('_link')
        if road not in CLASSES or (road == 'residential' and not way.tags.get('name')):
            continue
        coords = [(n.lon, n.lat) for n in way.nodes if n.location.valid()]
        if len(coords) < 2:
            continue
        lon, lat = coords[len(coords)//2]
        for city, (w, s, e, n) in CITIES.items():
            if w-.02 <= lon <= e+.02 and s-.02 <= lat <= n+.02:
                line = LineString(coords)
                for piece in parts(line.intersection(extents[city]).simplify(.00006), 'LineString'):
                    paths[city][road].append(path(piece.coords, projections[city][0]))
    for city, bounds in CITIES.items():
        project, (width,height) = projections[city]
        svg = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}">',
               '<rect width="100%" height="100%" fill="#d7e8ed"/>']
        land_paths = []
        for polygon in clipped(land, bounds, 'Polygon', .0003):
            land_paths.append(path(polygon.exterior.coords, project, True))
            land_paths.extend(path(ring.coords, project, True) for ring in polygon.interiors)
        svg.append(f'<path fill="#f1f1e7" fill-rule="evenodd" d="{"".join(land_paths)}"/>')
        svg.append('<g fill="none" stroke-linecap="round" stroke-linejoin="round">')
        for road, (color, weight) in CLASSES.items():
            svg.append(f'<path stroke="{color}" stroke-width="{weight}" d="{"".join(paths[city][road])}"/>')
        svg.append('</g>')
        svg.append('<g fill="#54605d" stroke="#f8f8ef" stroke-width="3" paint-order="stroke" font-family="sans-serif" font-size="22" text-anchor="middle">')
        for label, lon, lat in LABELS[city]:
            x, y = project(lon, lat)
            svg.append(f'<text x="{x}" y="{y}">{label}</text>')
        svg.append('</g></svg>')
        (OUTPUT / f'{city}.svg').write_text(''.join(svg), encoding='utf-8')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('land')
    parser.add_argument('roads')
    parser.add_argument('populated_places')
    args = parser.parse_args()
    OUTPUT.mkdir(parents=True, exist_ok=True)
    with shapefile.Reader(args.land) as land, shapefile.Reader(args.roads) as roads, shapefile.Reader(args.populated_places) as places:
        data = national(land, roads, places)
        (OUTPUT / 'philippines.json').write_text(json.dumps(data, separators=(',', ':')), encoding='utf-8')
        city_maps(land)
