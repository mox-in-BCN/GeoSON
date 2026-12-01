"""Stateless, local geographic clustering and a fixed approved routing gateway."""
import math
import os
from importlib.util import find_spec
from itertools import combinations
from pathlib import Path
from typing import Literal

import httpx
from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from starlette.concurrency import run_in_threadpool

from .complete_linkage import complete_linkage
from .road_network import load_network, traffic
from .traffic import TrafficCosts, default_profile
from pydantic import BaseModel, Field

app = FastAPI(title='GeoStudy', version='1.0.0')
ROUTING_URL = os.getenv('ROUTING_URL', '').rstrip('/')
BUNDLED_ROADS = Path(__file__).with_name('data') / 'metro-roads.osm.pbf'
MOCK_ENABLED = os.getenv('GEOSON_ENABLE_MOCK') == '1'
OSM_PATHS = tuple(p.strip() for p in os.getenv('GEOSON_OSM_FILES', '').split(',') if p.strip())
if not OSM_PATHS and not MOCK_ENABLED:
    OSM_PATHS = (str(BUNDLED_ROADS),)
LOCAL_ROADS = bool(OSM_PATHS and not ROUTING_URL)
TRAFFIC_FILE = os.getenv('GEOSON_TRAFFIC_FILE', str(Path(__file__).with_name('traffic_profiles.json')))
SOURCE = (os.getenv('ROUTING_SOURCE', 'Approved internal service') if ROUTING_URL
          else 'Local OpenStreetMap roads' if LOCAL_ROADS else 'Local synthetic mock')
MODES = [s.strip() for s in os.getenv('ROUTING_MODES', 'driving,walking,cycling').split(',') if s.strip()]
if LOCAL_ROADS:
    MODES = ['driving']
RULE = 'Link when both directed travel times are within the threshold; group connected components.'
COMPLETE_RULE = 'Complete linkage using the slower direction; every pair in a cluster must be known and within the threshold both ways.'


class Location(BaseModel):
    location_id: str = Field(min_length=1, max_length=200)
    latitude: float = Field(ge=-90, le=90, allow_inf_nan=False)
    longitude: float = Field(ge=-180, le=180, allow_inf_nan=False)
    name: str = ''
    firm: str = ''


class Pair(BaseModel):
    origin_id: str
    destination_id: str
    travel_time_minutes: float | None = Field(default=None, ge=0, allow_inf_nan=False)


class Study(BaseModel):
    locations: list[Location] = Field(max_length=300)
    pairs: list[Pair] = Field(default_factory=list, max_length=90000)
    threshold: float = Field(default=20, gt=0, le=240)
    thresholds: list[float] = Field(default_factory=lambda: [10, 20, 30], max_length=8)
    mode: str = 'driving'
    direction: Literal['from', 'to'] = 'from'
    selected_ids: list[str] = Field(default_factory=list)
    pair_source: str = 'Uploaded travel-time table'
    clustering_method: Literal['complete', 'connected'] = 'connected'
    traffic_profile: str | None = Field(default=None, max_length=60)

    def check(self):
        ids = [p.location_id for p in self.locations]
        if len(ids) != len(set(ids)) or any(not i.strip() for i in ids):
            raise HTTPException(422, 'Location IDs must be unique and nonblank.')
        if self.mode not in MODES:
            raise HTTPException(422, 'Unsupported travel mode.')
        if any(not math.isfinite(t) or not 0 < t <= 240 for t in self.thresholds):
            raise HTTPException(422, 'Catchment thresholds must be between 0 and 240 minutes.')
        return ids


def metadata(r, source):
    return dict(threshold_minutes=r.threshold, thresholds_minutes=r.thresholds,
                travel_mode=r.mode, catchment_direction=r.direction,
                direction_rule='both directions', clustering_method=r.clustering_method,
                grouping_rule=COMPLETE_RULE if r.clustering_method == 'complete' else RULE,
                routing_source=source)


@app.get('/api/config')
def config():
    result = dict(source=SOURCE, mock=not bool(ROUTING_URL or LOCAL_ROADS), modes=MODES,
                  routing_ready=bool(ROUTING_URL or LOCAL_ROADS or MOCK_ENABLED))
    if LOCAL_ROADS:
        if not all(find_spec(name) for name in ('osmium', 'shapely')):
            result.update(routing_ready=False, routing_notice='Install the updated Python dependencies with pip install -r requirements.lock.')
        elif not all(Path(path).is_file() for path in OSM_PATHS):
            result.update(routing_ready=False, routing_notice='Road data is missing. Update the checkout or check GEOSON_OSM_FILES.')
        try:
            result['traffic'] = traffic(TRAFFIC_FILE)
            result['default_traffic_profile'] = default_profile(result['traffic'])
        except (OSError, ValueError, KeyError, TypeError):
            raise HTTPException(503, 'Check the local traffic profile file.')
    return result


def local_routing(r, catchments=False):
    try:
        catalog = traffic(TRAFFIC_FILE)
        network = load_network(OSM_PATHS)
    except (ImportError, OSError, ValueError, RuntimeError, KeyError, TypeError):
        raise HTTPException(503, 'Check the local OSM extracts, routing dependencies and traffic profile file.')
    profile = default_profile(catalog) if r.traffic_profile is None else r.traffic_profile
    if profile != 'baseline' and profile not in catalog['profiles']:
        raise HTTPException(422, 'Unknown traffic profile.')
    costs = TrafficCosts.from_catalog(catalog, profile)
    traffic_metadata = dict(traffic_profile=profile,
                            traffic_source=catalog['source'] if profile != 'baseline' else 'OSM tags and baseline speed assumptions')
    if not catchments:
        return dict(pairs=list(network.matrix(r.locations, costs)), source=SOURCE, **traffic_metadata)
    features = []
    for loc in r.locations:
        if loc.location_id not in r.selected_ids:
            continue
        node = network.snap(loc)
        if node is None:
            raise HTTPException(422, f'No supported road within 500 m of {loc.location_id}. Check extract coverage.')
        region = costs.region_at(network.points[node])
        regional_metadata = {} if region is None else dict(
            traffic_city=region.city,
            traffic_urban_reference_kmh=region.urban_kmh,
            traffic_motorway_cap_kmh=region.motorway_kmh,
        )
        for threshold, polygon in network.polygons(node, r.thresholds, costs, r.direction == 'to'):
            properties = dict(location_id=loc.location_id, threshold_minutes=threshold,
                              mode=r.mode, direction=r.direction, source=SOURCE, synthetic=False,
                              **traffic_metadata, **regional_metadata)
            features.append(dict(type='Feature', geometry=polygon, properties=properties))
    return dict(type='FeatureCollection', features=features,
                metadata={**metadata(r, SOURCE), **traffic_metadata, 'road_buffer_meters': 100})


def require_mock():
    if not MOCK_ENABLED:
        raise HTTPException(503, 'Configure local OpenStreetMap data or an approved routing service.')



@app.post('/api/clusters')
def clusters(r: Study):
    ids = r.check()
    times = {}
    for p in r.pairs:
        if p.origin_id not in ids or p.destination_id not in ids:
            raise HTTPException(422, f'Unknown location ID: {p.origin_id} → {p.destination_id}')
        key = (p.origin_id, p.destination_id)
        if key in times:
            raise HTTPException(422, f'Duplicate directed pair: {key}')
        times[key] = p.travel_time_minutes
    neighbors = {i: set() for i in ids}
    links, missing, asymmetric = [], [], []
    for a, b in combinations(ids, 2):
        ab, ba = times.get((a, b)), times.get((b, a))
        if ab is None or ba is None:
            missing.append(dict(a=a, b=b, directions=[f'{x} → {y}' for x, y, t in [(a, b, ab), (b, a, ba)] if t is None]))
            continue
        link = dict(a=a, b=b, outbound=ab, inbound=ba)
        if (ab <= r.threshold) != (ba <= r.threshold):
            asymmetric.append(link)
        if max(ab, ba) <= r.threshold:
            neighbors[a].add(b)
            neighbors[b].add(a)
            links.append(link)
    if r.clustering_method == 'complete':
        partitions = complete_linkage(ids, times, r.threshold)
    else:
        seen, partitions = set(), []
        for root in ids:
            if root in seen:
                continue
            stack, members = [root], []
            seen.add(root)
            while stack:
                node = stack.pop()
                members.append(node)
                for other in sorted(neighbors[node]):
                    if other not in seen:
                        seen.add(other)
                        stack.append(other)
            partitions.append(sorted(members, key=ids.index))

    link_by_pair = {frozenset((link['a'], link['b'])): link for link in links}
    groups = []
    for members in partitions:
        group_links = []
        indirect = []
        for a, b in combinations(members, 2):
            link = link_by_pair.get(frozenset((a, b)))
            if link is not None:
                group_links.append(link)
            ab, ba = times.get((a, b)), times.get((b, a))
            if ab is None or ba is None or max(ab, ba) > r.threshold:
                indirect.append(dict(a=a, b=b, reason='unknown pair' if ab is None or ba is None else 'exceeds threshold'))
        groups.append(dict(id=len(groups)+1, members=members, isolated=len(members)==1,
                           indirect_pairs=indirect, links=group_links,
                           max_pair_minutes=max((max(link['outbound'], link['inbound']) for link in group_links), default=None)
                           if not indirect else None))
    displayed_links = [link for group in groups for link in group['links']] if r.clustering_method == 'complete' else links
    return dict(clusters=groups, links=displayed_links, missing_pairs=missing, asymmetric_pairs=asymmetric,
                metadata=metadata(r, r.pair_source))


async def internal(endpoint, r):
    headers = {'Authorization': f'Bearer {os.environ["ROUTING_TOKEN"]}'} if os.getenv('ROUTING_TOKEN') else {}
    try:
        async with httpx.AsyncClient(timeout=90, follow_redirects=False) as client:
            response = await client.post(f'{ROUTING_URL}/{endpoint}', json=r.model_dump(exclude={'traffic_profile', 'clustering_method'}), headers=headers)
            response.raise_for_status()
            data = response.json()
            if not isinstance(data, dict):
                raise ValueError('Expected object')
            return data
    except (httpx.HTTPError, ValueError):
        raise HTTPException(502, 'Configured routing service failed. Check the local server configuration.')


@app.post('/api/matrix')
async def matrix(r: Study):
    r.check()
    if ROUTING_URL:
        data = await internal('matrix', r)
        try:
            pairs = [Pair.model_validate(p) for p in data['pairs']]
            clusters(r.model_copy(update={'pairs': pairs}))
        except (KeyError, ValueError, TypeError, HTTPException):
            raise HTTPException(502, 'Routing service returned an invalid directed matrix.')
        return dict(pairs=[p.model_dump() for p in pairs], source=SOURCE)
    if LOCAL_ROADS:
        return await run_in_threadpool(local_routing, r)
    require_mock()
    fixture = {('A','B'):(12,14), ('B','C'):(16,18), ('A','C'):(31,34), ('C','D'):(17,26),
               ('D','E'):(11,13), ('A','D'):(40,42), ('A','E'):(49,48), ('B','D'):(33,35),
               ('B','E'):(42,44), ('C','E'):(29,31)}
    pairs = []
    for i, a in enumerate(r.locations):
        for j, b in enumerate(r.locations):
            if i == j:
                continue
            key = tuple(sorted([a.location_id, b.location_id]))
            if key == ('E','F'):
                continue
            if key in fixture:
                t = fixture[key][0 if a.location_id == key[0] else 1]
            else:
                km = 111*math.hypot(a.latitude-b.latitude, (a.longitude-b.longitude)*math.cos(math.radians(a.latitude)))
                t = round(km/0.35+3+(2 if i > j else 0), 1)
                if 'F' in key:
                    t = max(t, 55)
            factor = {'driving':1, 'walking':5, 'cycling':2}.get(r.mode, 1)
            pairs.append(dict(origin_id=a.location_id, destination_id=b.location_id, travel_time_minutes=round(t*factor, 1)))
    return dict(pairs=pairs, source=SOURCE)


@app.post('/api/isochrones')
async def isochrones(r: Study):
    ids = r.check()
    if not r.selected_ids or any(i not in ids for i in r.selected_ids):
        raise HTTPException(422, 'Select at least one valid location.')
    if not r.thresholds:
        raise HTTPException(422, 'Enter at least one threshold.')
    if ROUTING_URL:
        data = await internal('isochrones', r)
        if data.get('type') != 'FeatureCollection' or not isinstance(data.get('features'), list):
            raise HTTPException(502, 'Routing service must return a GeoJSON FeatureCollection.')
        for f in data['features']:
            if not isinstance(f, dict) or not isinstance(f.get('geometry'), dict) or f['geometry'].get('type') not in ('Polygon','MultiPolygon') or not f['geometry'].get('coordinates'):
                raise HTTPException(502, 'Routing service returned an invalid polygon.')
            p = f.get('properties', {})
            if not isinstance(p,dict) or p.get('location_id') not in r.selected_ids or p.get('threshold_minutes') not in r.thresholds or p.get('mode') != r.mode or p.get('direction') != r.direction:
                raise HTTPException(502, 'Routing service returned missing or inconsistent feature properties.')
            p.update(source=SOURCE, synthetic=False)
        expected = {(i,t) for i in r.selected_ids for t in r.thresholds}
        actual = {(f['properties']['location_id'],f['properties']['threshold_minutes']) for f in data['features']}
        if actual != expected:
            raise HTTPException(502, 'Routing service must return every selected location and threshold.')
        data['metadata'] = metadata(r, SOURCE)
        return data
    if LOCAL_ROADS:
        return await run_in_threadpool(local_routing, r, True)
    require_mock()
    features = []
    for loc in r.locations:
        if loc.location_id not in r.selected_ids:
            continue
        for t in sorted(set(r.thresholds), reverse=True):
            radius = t*{'driving':0.00065, 'cycling':0.0004, 'walking':0.00018}.get(r.mode,0.00065)
            coords = []
            for k in range(72):
                angle = 2*math.pi*k/72
                wobble = 1+0.12*math.sin(5*angle)+0.08*math.cos(3*angle)
                coords.append([loc.longitude+radius*1.1*wobble*math.cos(angle), loc.latitude+radius*0.78*wobble*math.sin(angle)])
            coords.append(coords[0])
            features.append(dict(type='Feature', properties=dict(location_id=loc.location_id, threshold_minutes=t,
                                 mode=r.mode, direction=r.direction, source=SOURCE, synthetic=True),
                                 geometry=dict(type='Polygon', coordinates=[coords])))
    return dict(type='FeatureCollection', features=features, metadata=metadata(r, SOURCE))


DIST = Path(__file__).resolve().parents[1]/'dist'
if DIST.exists():
    app.mount('/', StaticFiles(directory=DIST, html=True), name='frontend')
