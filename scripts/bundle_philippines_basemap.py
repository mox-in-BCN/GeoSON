"""Render GeoSON's offline overview and city detail from public geographic datasets.

Install pyshp in the routing environment, then pass the three Natural Earth
1:10m ZIP files (land, roads, populated places) and two regional OSM extracts.
This script never accepts study locations.
"""
import argparse
import json
import math
from html import escape
from pathlib import Path

import osmium
import shapefile
from shapely import STRtree, box, make_valid, union_all
from shapely.geometry import LineString, Point, Polygon, mapping, shape
from shapely.ops import polygonize

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / 'public' / 'basemap'
COUNTRY = (114.0, 4.5, 127.25, 21.5)
REGIONS = json.loads((ROOT / 'src' / 'basemap-regions.json').read_text())
CITIES = {city: REGIONS[city] for city in ('cebu', 'davao')}
CLASSES = {
    'service': ('#eee7db', 1.0), 'residential': ('#fffdfa', 1.5), 'unclassified': ('#faf8ed', 1.8),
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
    # Leaflet EPSG:3857 uses the same spherical Mercator x/y ratios.
    west, south, east, north = bounds
    scale = 3000
    return (lambda lon, lat: ((lon-west)*scale, (mercator(north)-mercator(lat))*scale),
            ((east-west)*scale, (mercator(north)-mercator(south))*scale))


def path(coords, project, closed=False):
    points = []
    for lon, lat in coords:
        x, y = project(lon, lat)
        point = f'{x:.1f},{y:.1f}'
        if not points or points[-1] != point:
            points.append(point)
    if len(points) < 2:
        return ''
    return 'M' + ' '.join(points) + ('Z' if closed else '')


def land_cells(coast, extent, coarse_land):
    if not coast:
        raise ValueError('No OSM coastlines in the extract.')
    faces = list(polygonize(union_all([extent.boundary, *(line.intersection(extent) for line in coast)])))
    index = STRtree(faces)
    votes = [0] * len(faces)
    # OpenStreetMap coastline ways are directed with land on the left.
    for line in coast:
        points = list(line.coords)
        for a, b in zip(points, points[1:]):
            dx, dy = b[0]-a[0], b[1]-a[1]
            length = math.hypot(dx, dy)
            if length < 1e-8:
                continue
            mid_x, mid_y = (a[0]+b[0])/2, (a[1]+b[1])/2
            shift = min(.00002, length/4) / length
            for direction in (1, -1):
                sample = Point(mid_x-direction*shift*dy, mid_y+direction*shift*dx)
                for face in index.query(sample, predicate='within'):
                    votes[face] += direction
    if not any(vote > 0 for vote in votes) or not any(vote < 0 for vote in votes):
        raise ValueError('OSM coastlines did not divide the extract into land and water.')
    return [
        face for face, vote in zip(faces, votes)
        if vote > 0 or (vote == 0 and coarse_land.covers(face.representative_point()))
    ]


def area_style(tags):
    building = tags.get('building')
    if tags.get('shop') == 'mall' or tags.get('landuse') == 'retail':
        return 'mall'
    if tags.get('natural') == 'water' or tags.get('waterway') == 'riverbank':
        return 'water'
    if tags.get('leisure') in ('park', 'golf_course') or tags.get('landuse') in ('forest', 'recreation_ground'):
        return 'green'
    if building and building != 'no':
        return 'building'
    return None


def city_map(city, source, land):
    bounds = CITIES[city]
    project, (width, height) = projection(bounds)
    extent = box(*bounds)
    roads = {kind: [] for kind in CLASSES}
    areas = {kind: [] for kind in ('green', 'water', 'building', 'mall')}
    coast = []
    named_roads = {}
    processor = osmium.FileProcessor(source, osmium.osm.NODE | osmium.osm.WAY)
    for way in processor.with_locations().with_filter(osmium.filter.EntityFilter(osmium.osm.WAY)):
        tags = way.tags
        road = tags.get('highway', '').removesuffix('_link')
        kind = area_style(tags)
        shoreline = tags.get('natural') == 'coastline'
        if not shoreline and road not in CLASSES and kind is None:
            continue
        coords = [(node.lon, node.lat) for node in way.nodes if node.location.valid()]
        if len(coords) < 2:
            continue
        if shoreline:
            coast.append(LineString(coords))
        if road in CLASSES and tags.get('area') != 'yes':
            if road != 'service' or tags.get('service') not in ('parking_aisle', 'driveway'):
                for piece in parts(LineString(coords).intersection(extent).simplify(.000025), 'LineString'):
                    roads[road].append(path(piece.coords, project))
                    name = tags.get('name')
                    if name and road in ('motorway', 'trunk', 'primary', 'secondary'):
                        previous = named_roads.get(name)
                        if previous is None or piece.length > previous.length:
                            named_roads[name] = piece
        if kind and len(coords) >= 4 and coords[0] == coords[-1]:
            polygon = Polygon(coords)
            # Include large building footprints for local orientation.
            if kind == 'building' and polygon.area < .000000035:
                continue
            if not polygon.is_valid:
                polygon = make_valid(polygon)
            areas[kind].extend(parts(polygon.intersection(extent), 'Polygon'))

    def area_paths(polygons):
        return ''.join(
            path(ring.coords, project, True)
            for polygon in polygons for ring in (polygon.exterior, *polygon.interiors)
        )

    coarse_land = union_all(list(clipped(land, bounds, 'Polygon', .0003)))
    land_paths = area_paths(land_cells(coast, extent, coarse_land))
    svg = [
        f'<svg xmlns="http://www.w3.org/2000/svg" preserveAspectRatio="none" viewBox="0 0 {width:.9f} {height:.9f}">',
        '<rect width="100%" height="100%" fill="#d7e8ed"/>',
        f'<path fill="#f1f1e7" fill-rule="evenodd" d="{land_paths}"/>',
    ]
    for kind, color in [('green', '#dbe6cb'), ('water', '#d7e8ed'), ('building', '#ded8cc'), ('mall', '#dcc5aa')]:
        svg.append(f'<path fill="{color}" fill-rule="evenodd" d="{area_paths(areas[kind])}"/>')
    svg.append('<g fill="none" stroke-linecap="round" stroke-linejoin="round">')
    for road, (color, weight) in CLASSES.items():
        svg.append(f'<path stroke="{color}" stroke-width="{weight}" d="{"".join(roads[road])}"/>')
    svg.append('</g>')
    svg.append('<g fill="#756552" stroke="#f8f8ef" stroke-width="2" paint-order="stroke" font-family="sans-serif" font-size="9" text-anchor="middle">')
    positions = []
    for name, line in sorted(named_roads.items(), key=lambda item: (-item[1].length, item[0])):
        if line.length < .003:
            continue
        midpoint = line.interpolate(.5, normalized=True)
        x, y = project(midpoint.x, midpoint.y)
        if any(math.hypot(x-a, y-b) < 65 for a,b in positions):
            continue
        positions.append((x,y))
        svg.append(f'<text x="{x:.1f}" y="{y:.1f}">{escape(name)}</text>')
    svg.append('</g>')
    svg.append('<g fill="#54605d" stroke="#f8f8ef" stroke-width="3" paint-order="stroke" font-family="sans-serif" font-size="19" text-anchor="middle">')
    for label, lon, lat in LABELS[city]:
        x, y = project(lon, lat)
        svg.append(f'<text x="{x:.1f}" y="{y:.1f}">{label}</text>')
    svg.append('</g></svg>')
    (OUTPUT / f'{city}.svg').write_text(''.join(svg), encoding='utf-8')
    print(f'{city}: {len(coast)} coastlines, {sum(map(len, roads.values()))} road paths, {sum(map(len, areas.values()))} areas')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('land')
    parser.add_argument('roads')
    parser.add_argument('populated_places')
    parser.add_argument('--cebu-osm', required=True)
    parser.add_argument('--davao-osm', required=True)
    args = parser.parse_args()
    OUTPUT.mkdir(parents=True, exist_ok=True)
    with shapefile.Reader(args.land) as land, shapefile.Reader(args.roads) as roads, shapefile.Reader(args.populated_places) as places:
        data = national(land, roads, places)
        (OUTPUT / 'philippines.json').write_text(json.dumps(data, separators=(',', ':')), encoding='utf-8')
        city_map('cebu', args.cebu_osm, land)
        city_map('davao', args.davao_osm, land)
