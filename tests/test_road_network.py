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
        baseline = client.post('/api/matrix', json=body).json()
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
