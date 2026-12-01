"""Exercise the same one-way graph through matrix and catchment routing."""
import pytest
from fastapi.testclient import TestClient

from backend import main


def test_local_peak_scenario_and_inbound_catchments(tmp_path, monkeypatch):
    pytest.importorskip('osmium')
    geometry = pytest.importorskip('shapely.geometry')
    path = tmp_path / 'one-way.osm'
    path.write_text('''<osm version="0.6">
      <node id="1" lat="14.58" lon="121.04"/>
      <node id="2" lat="14.59" lon="121.04"/>
      <way id="10"><nd ref="1"/><nd ref="2"/>
        <tag k="highway" v="primary"/><tag k="oneway" v="yes"/>
      </way>
    </osm>''')
    monkeypatch.setattr(main, 'LOCAL_ROADS', True)
    monkeypatch.setattr(main, 'OSM_PATHS', (str(path),))
    monkeypatch.setattr(main, 'SOURCE', 'Local OpenStreetMap roads')
    body = dict(locations=[
        dict(location_id='A', latitude=14.58, longitude=121.04),
        dict(location_id='B', latitude=14.59, longitude=121.04),
    ], selected_ids=['A'], thresholds=[8])
    with TestClient(main.app) as client:
        baseline = client.post('/api/matrix', json={**body, 'traffic_profile': 'baseline'}).json()
        peak = client.post('/api/matrix', json={**body, 'traffic_profile': 'pm_peak'}).json()
        assert peak['pairs'][0]['travel_time_minutes'] > baseline['pairs'][0]['travel_time_minutes']
        assert peak['pairs'][1]['travel_time_minutes'] is None
        body['traffic_profile'] = 'pm_peak'
        outbound = client.post('/api/isochrones', json=body).json()
        inbound = client.post('/api/isochrones', json={**body, 'direction': 'to'}).json()
        for data in (inbound, outbound):
            assert data['metadata']['traffic_profile'] == 'pm_peak'
            assert data['features'][0]['properties']['synthetic'] is False
        def contains_destination(data):
            return geometry.shape(data['features'][0]['geometry']).covers(geometry.Point(121.04, 14.59))
        assert contains_destination(outbound)
        assert not contains_destination(inbound)


@pytest.mark.parametrize(('city', 'lat', 'lon', 'reference'), [
    ('Metro Manila', 14.70, 120.95, 13.8),
    ('Cebu', 10.36, 123.92, 14.0),
    ('Davao', 7.08, 125.54, 12.8),
])
def test_default_peak_caps_reach_outside_hotspots(tmp_path, monkeypatch, city, lat, lon, reference):
    pytest.importorskip('osmium')
    geometry = pytest.importorskip('shapely.geometry')
    path = tmp_path / 'street.osm'
    path.write_text(f'''<osm version="0.6">
      <node id="1" lat="{lat}" lon="{lon}"/>
      <node id="2" lat="{lat + 0.01}" lon="{lon}"/>
      <way id="10"><nd ref="1"/><nd ref="2"/><tag k="highway" v="unclassified"/></way>
    </osm>''')
    monkeypatch.setattr(main, 'LOCAL_ROADS', True)
    monkeypatch.setattr(main, 'OSM_PATHS', (str(path),))
    body = dict(locations=[
        dict(location_id='A', latitude=lat, longitude=lon),
        dict(location_id='B', latitude=lat + 0.01, longitude=lon),
    ], selected_ids=['A'], thresholds=[4.5], direction='to')

    with TestClient(main.app) as client:
        baseline = {**body, 'traffic_profile': 'baseline'}
        base_matrix = client.post('/api/matrix', json=baseline).json()
        peak_matrix = client.post('/api/matrix', json=body).json()
        assert peak_matrix['traffic_profile'] == 'pm_peak'
        assert base_matrix['pairs'][1]['travel_time_minutes'] < 4.5 < peak_matrix['pairs'][1]['travel_time_minutes']
        base_feature = client.post('/api/isochrones', json=baseline).json()['features'][0]
        peak_feature = client.post('/api/isochrones', json=body).json()['features'][0]
        target = geometry.Point(lon, lat + 0.01)
        assert geometry.shape(base_feature['geometry']).covers(target)
        assert not geometry.shape(peak_feature['geometry']).covers(target)
        assert peak_feature['properties']['traffic_city'] == city
        assert peak_feature['properties']['traffic_urban_reference_kmh'] == reference
