from fastapi.testclient import TestClient
import pytest
from backend.main import app


@pytest.fixture(autouse=True)
def enable_mock(monkeypatch):
    monkeypatch.setattr('backend.main.MOCK_ENABLED', True)
    monkeypatch.setattr('backend.main.LOCAL_ROADS', False)
    monkeypatch.setattr('backend.main.MODES', ['driving', 'walking', 'cycling'])

c=TestClient(app)
LOC=[dict(location_id=x,latitude=14.6+i*.01,longitude=121+i*.01) for i,x in enumerate('ABCDEF')]


def demo(threshold=20):
    base=dict(locations=LOC,threshold=threshold,selected_ids=['B'])
    matrix=c.post('/api/matrix',json=base).json()
    return c.post('/api/clusters',json={**base,'pairs':matrix['pairs']}).json()


def test_chain_missing_asymmetric_and_isolate():
    r=demo()
    assert [g['members'] for g in r['clusters']]==[['A','B','C'],['D','E'],['F']]
    assert r['clusters'][0]['indirect_pairs']==[dict(a='A',b='C',reason='exceeds threshold')]
    assert any(p['a']=='E' and p['b']=='F' for p in r['missing_pairs'])
    assert any(p['a']=='C' and p['b']=='D' for p in r['asymmetric_pairs'])
    assert r['clusters'][2]['isolated']


def test_threshold_splits_and_merges():
    assert len(demo(10)['clusters'])==6
    assert len(demo(30)['clusters'])==2


def test_validation():
    assert c.post('/api/clusters',json={'locations':[dict(location_id='X',latitude=91,longitude=0)]}).status_code==422
    assert c.post('/api/clusters',json={'locations':[LOC[0],LOC[0]]}).status_code==422
    assert c.post('/api/clusters',json={'locations':LOC,'pairs':[dict(origin_id='X',destination_id='A',travel_time_minutes=1)]}).status_code==422
    assert c.post('/api/clusters',json={'locations':LOC,'pairs':[dict(origin_id='A',destination_id='B',travel_time_minutes=-1)]}).status_code==422


def test_unknown_zero_boundary_and_duplicate():
    pairs=[dict(origin_id='A',destination_id='B',travel_time_minutes=20),dict(origin_id='B',destination_id='A',travel_time_minutes=20),dict(origin_id='B',destination_id='C',travel_time_minutes=0)]
    r=c.post('/api/clusters',json={'locations':LOC[:3],'pairs':pairs,'threshold':20}).json()
    assert [g['members'] for g in r['clusters']]==[['A','B'],['C']]
    assert len(r['missing_pairs'])==2
    assert c.post('/api/clusters',json={'locations':LOC,'pairs':pairs+[pairs[0]]}).status_code==422


def test_catchments_metadata():
    r=c.post('/api/isochrones',json={'locations':LOC,'selected_ids':['B'],'thresholds':[10,20,30],'direction':'to','mode':'walking'}).json()
    assert len(r['features'])==3
    assert r['features'][0]['properties']['synthetic']
    assert r['metadata']['catchment_direction']=='to'
    ring=r['features'][0]['geometry']['coordinates'][0]
    assert ring[0]==ring[-1]
    assert c.post('/api/isochrones',json={'locations':LOC,'selected_ids':['B'],'thresholds':[0]}).status_code==422


def test_approved_adapter_stub(monkeypatch):
    import backend.main as m
    monkeypatch.setattr(m,'ROUTING_URL','https://approved.internal')
    monkeypatch.setattr(m,'SOURCE','Approved test stub')
    calls=[]
    async def gateway(endpoint,r):
        calls.append((endpoint,r.mode,r.direction))
        if endpoint=='matrix':
            return {'pairs':[{'origin_id':'A','destination_id':'B','travel_time_minutes':12}]}
        return {'type':'FeatureCollection','features':[{'type':'Feature','properties':{'location_id':'A','threshold_minutes':10,'mode':r.mode,'direction':r.direction,'source':'stub'},'geometry':{'type':'Polygon','coordinates':[[[121,14],[121.01,14],[121.01,14.01],[121,14]]]}}]}
    monkeypatch.setattr(m,'internal',gateway)
    data={'locations':LOC[:2],'selected_ids':['A'],'mode':'driving','direction':'to','thresholds':[10]}
    assert c.post('/api/matrix',json=data).json()['source']=='Approved test stub'
    assert c.post('/api/isochrones',json=data).json()['metadata']['routing_source']=='Approved test stub'
    assert calls==[('matrix','driving','to'),('isochrones','driving','to')]
    async def bad(endpoint,r): return {'pairs':[{'origin_id':'A','destination_id':'B','travel_time_minutes':-5}]}
    monkeypatch.setattr(m,'internal',bad)
    assert c.post('/api/matrix',json=data).status_code==502


def test_complete_linkage_uses_slower_direction_and_prevents_chaining():
    pairs = [
        {'origin_id': a, 'destination_id': b, 'travel_time_minutes': minutes}
        for a, b, minutes in [
            ('A', 'B', 12), ('B', 'A', 14), ('B', 'C', 16), ('C', 'B', 18),
            ('A', 'C', 19), ('C', 'A', 34), ('C', 'D', 5),
        ]
    ]
    request = dict(locations=LOC[:4], pairs=pairs, threshold=20, clustering_method='complete')
    result = c.post('/api/clusters', json=request).json()
    assert [group['members'] for group in result['clusters']] == [['A', 'B'], ['C'], ['D']]
    assert result['clusters'][0]['max_pair_minutes'] == 14
    assert len(result['links']) == 1
    assert result['asymmetric_pairs'][0]['a'] == 'A'
    assert any(pair['directions'] == ['D → C'] for pair in result['missing_pairs'])
    assert result['metadata']['clustering_method'] == 'complete'

    request['threshold'] = 34
    merged = c.post('/api/clusters', json=request).json()
    assert [group['members'] for group in merged['clusters']] == [['A', 'B', 'C'], ['D']]
    assert merged['clusters'][0]['max_pair_minutes'] == 34
    assert merged['clusters'][0]['indirect_pairs'] == []
