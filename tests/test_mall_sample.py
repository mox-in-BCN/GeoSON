"""Verify the shipped sample and matching matrix work together through the API."""
import csv
from pathlib import Path
from fastapi.testclient import TestClient
from backend.main import app

EXAMPLES = Path(__file__).resolve().parents[1] / 'examples'


def read_csv(name):
    with (EXAMPLES / name).open(encoding='utf-8', newline='') as f:
        return list(csv.DictReader(f))


def test_major_malls_and_matrix_are_compatible(monkeypatch):
    monkeypatch.setattr('backend.main.MOCK_ENABLED', True)
    monkeypatch.setattr('backend.main.LOCAL_ROADS', False)
    monkeypatch.setattr('backend.main.MODES', ['driving', 'walking', 'cycling'])
    locations = read_csv('locations.csv')
    ids = {r['location_id'] for r in locations}
    assert len(locations) == len(ids) == 52
    assert len({r['name'] for r in locations}) == 52
    assert {r['firm'] for r in locations} >= {'SM', 'Ayala', 'Robinsons', 'Rockwell', 'Megaworld'}
    assert all(14.3 < float(r['latitude']) < 14.85 and 120.85 < float(r['longitude']) < 121.2 for r in locations)
    assert {r['location_id'] for r in read_csv('locations-sources.csv')} == ids
    pairs = read_csv('travel-times.csv')
    expected = {(a, b) for a in ids for b in ids if a != b}
    assert len(pairs) == len(expected)
    assert {(r['origin_id'], r['destination_id']) for r in pairs} == expected
    with TestClient(app) as client:
        response = client.post('/api/clusters', json={'locations': locations, 'pairs': pairs, 'threshold': 20})
        assert response.status_code == 200, response.text
        data = response.json()
        assert {m for group in data['clusters'] for m in group['members']} == ids
        assert data['missing_pairs'] == []
        matrix = client.post('/api/matrix', json={'locations': locations})
        assert matrix.status_code == 200
        assert len(matrix.json()['pairs']) == len(expected)
