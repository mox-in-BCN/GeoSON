"""Directed OSM routing with reusable corridor speed scenarios."""
import heapq
import json
import math
from collections import defaultdict
from functools import lru_cache
from pathlib import Path

REGIONS = [(120.65, 14.15, 121.45, 15.02), (123.55, 9.83, 124.18, 10.87),
           (125.18, 6.72, 125.87, 7.52)]
# Approximate speeds, capped by OSM maxspeed when tagged. Units: km/h.
ROAD_SPEED = dict(motorway=85, trunk=55, primary=40, secondary=32, tertiary=28,
                  unclassified=22, residential=20, living_street=10, service=12)
ROAD_SPEED.update({road + '_link': min(speed, 30) for road, speed in list(ROAD_SPEED.items())[:5]})
ARTERIALS = {'trunk', 'primary', 'secondary', 'tertiary', 'trunk_link', 'primary_link',
             'secondary_link', 'tertiary_link'}


def inside(point, bounds):
    x, y = point
    west, south, east, north = bounds
    return west <= x <= east and south <= y <= north


def distance(a, b):
    return 111195 * math.hypot((a[0]-b[0])*math.cos(math.radians((a[1]+b[1])/2)), a[1]-b[1])


@lru_cache(maxsize=4)
def traffic(path):
    data = json.loads(Path(path).read_text(encoding='utf-8'))
    for zone in data['zones']:
        west, south, east, north = zone['bounds']
        if not -180 <= west < east <= 180 or not -90 <= south < north <= 90:
            raise ValueError('Invalid traffic zone bounds.')
        for profile, factor in zone['speed_factors'].items():
            if profile not in data['profiles'] or not 0 < factor <= 1:
                raise ValueError('Invalid traffic speed factor.')
    return data


class RoadNetwork:
    def __init__(self, paths):
        import osmium

        self.points = {}
        self.forward = defaultdict(list)
        self.reverse = defaultdict(list)
        self.bins = defaultdict(list)
        self.street_nodes = set()

        for path in paths:
            processor = osmium.FileProcessor(path, osmium.osm.NODE | osmium.osm.WAY)
            for way in processor.with_locations().with_filter(osmium.filter.EntityFilter(osmium.osm.WAY)):
                tags = way.tags
                road = tags.get('highway')
                if road not in ROAD_SPEED or tags.get('area') == 'yes':
                    continue
                access = tags.get('motorcar', tags.get('motor_vehicle', tags.get('vehicle', tags.get('access'))))
                if access in ('no', 'private', 'delivery', 'agricultural', 'forestry'):
                    continue
                speed = ROAD_SPEED[road]
                limit = tags.get('maxspeed', '').split()
                if limit and limit[0].isdigit() and int(limit[0]) > 0:
                    speed = min(speed, int(limit[0]) * (1.609344 if limit[-1] == 'mph' else 1))
                oneway = tags.get('oneway:motorcar', tags.get('oneway:motor_vehicle', tags.get('oneway')))
                implicit = road == 'motorway' or tags.get('junction') in ('roundabout', 'circular')
                nodes = list(way.nodes)
                for a, b in zip(nodes, nodes[1:]):
                    if not a.location.valid() or not b.location.valid():
                        continue
                    start, end = (a.lon, a.lat), (b.lon, b.lat)
                    if start == end or not any(inside(start, box) and inside(end, box) for box in REGIONS):
                        continue
                    self.points[a.ref], self.points[b.ref] = start, end
                    if road != 'service':
                        self.street_nodes.update((a.ref, b.ref))
                    minutes = distance(start, end) * .06 / speed
                    if oneway != '-1':
                        self.link(a.ref, b.ref, minutes, road)
                    if oneway in ('-1', 'no', '0', 'false') or (oneway is None and not implicit):
                        self.link(b.ref, a.ref, minutes, road)
        if not self.points:
            raise ValueError('No supported roads found in the configured OSM extracts.')
        for edges in (self.forward, self.reverse):
            for node, connections in edges.items():
                edges[node] = list(dict.fromkeys(connections))
        for node, (x, y) in self.points.items():
            self.bins[math.floor(x*100), math.floor(y*100)].append(node)

    def link(self, start, end, minutes, road):
        self.forward[start].append((end, minutes, road))
        self.reverse[end].append((start, minutes, road))

    def snap(self, location):
        point = location.longitude, location.latitude
        x, y = (math.floor(v*100) for v in point)
        candidates = [node for i in range(x-1, x+2) for j in range(y-1, y+2)
                      for node in self.bins.get((i, j), ())]
        nearby = min((node for node in candidates if node in self.street_nodes),
                     key=lambda n: distance(point, self.points[n]), default=None)
        # Mall centroids often sit by disconnected parking aisles.
        if nearby is not None and distance(point, self.points[nearby]) <= 250:
            return nearby
        node = min(candidates, key=lambda n: distance(point, self.points[n]), default=None)
        if node is not None and distance(point, self.points[node]) <= 500:
            return node
        return None

    def edge_minutes(self, start, end, minutes, road, zones):
        if road not in ARTERIALS or not zones:
            return minutes
        a, b = self.points[start], self.points[end]
        midpoint = ((a[0]+b[0])/2, (a[1]+b[1])/2)
        factor = min((factor for bounds, factor in zones if inside(midpoint, bounds)), default=1)
        return minutes / factor

    def search(self, origin, zones, reverse=False, cutoff=math.inf, targets=None):
        edges = self.reverse if reverse else self.forward
        best = {origin: 0.0}
        queue = [(0.0, origin)]
        remaining = None if targets is None else set(targets)
        while queue:
            elapsed, node = heapq.heappop(queue)
            if elapsed != best[node]:
                continue
            if remaining is not None:
                remaining.discard(node)
                if not remaining:
                    break
            for end, minutes, road in edges.get(node, ()):
                arrival = elapsed + self.edge_minutes(node, end, minutes, road, zones)
                if arrival <= cutoff and arrival < best.get(end, math.inf):
                    best[end] = arrival
                    heapq.heappush(queue, (arrival, end))
        return best

    def matrix(self, locations, zones):
        snapped = {p.location_id: self.snap(p) for p in locations}
        targets = set(snapped.values()) - {None}
        for origin, node in snapped.items():
            reached = self.search(node, zones, targets=targets) if node is not None else {}
            for destination, end in snapped.items():
                if origin != destination:
                    yield dict(origin_id=origin, destination_id=destination,
                               travel_time_minutes=reached.get(end))

    def polygons(self, origin, thresholds, zones, reverse):
        from shapely import MultiLineString, Point, union_all
        from shapely.affinity import scale
        from shapely.geometry import mapping

        edges = self.reverse if reverse else self.forward
        reached = self.search(origin, zones, reverse=reverse, cutoff=max(thresholds))
        x_scale = 111195 * math.cos(math.radians(self.points[origin][1]))

        def meters(node):
            x, y = self.points[node]
            return x*x_scale, y*111195

        for threshold in sorted(set(thresholds), reverse=True):
            segments = []
            for start, elapsed in reached.items():
                if elapsed >= threshold:
                    continue
                for end, minutes, road in edges.get(start, ()):
                    fraction = min(1, (threshold-elapsed)/self.edge_minutes(start, end, minutes, road, zones))
                    ax, ay = meters(start)
                    bx, by = meters(end)
                    segments.append(((ax, ay), (ax+(bx-ax)*fraction, ay+(by-ay)*fraction)))
            # Batch the geometry work: a display footprint within 100 m of reachable roads.
            pieces = [MultiLineString(segments[i:i+500]).buffer(100, quad_segs=2)
                      for i in range(0, len(segments), 500)]
            if not pieces:
                pieces = [Point(meters(origin)).buffer(100)]
            shape = union_all(pieces).simplify(15, preserve_topology=True)
            yield threshold, mapping(scale(shape, xfact=1/x_scale, yfact=1/111195, origin=(0, 0)))


@lru_cache(maxsize=1)
def load_network(paths):
    return RoadNetwork(paths)
