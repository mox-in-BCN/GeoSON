"""Fixed synthetic-demo extent only. Never accepts case coordinates. Run once, not at startup."""
import math
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import httpx


def tile(lon, lat):
    return int((lon+180)/360*4096), int((1-math.asinh(math.tan(math.radians(lat)))/math.pi)/2*4096)


def fetch(pair):
    x,y=pair
    path=Path(f'public/tiles/12/{x}/{y}.png')
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        return
    with httpx.Client(timeout=30, headers={'User-Agent':'GeoStudy-Local-Demo/1.0 (fixed synthetic demo extent)'}) as c:
        r=c.get(f'https://tile.openstreetmap.org/12/{x}/{y}.png')
        r.raise_for_status()
        path.write_bytes(r.content)


if __name__=='__main__':
    a,b=tile(120.7,14.85),tile(121.4,14.35)
    with ThreadPoolExecutor(max_workers=3) as pool:
        list(pool.map(fetch, [(x,y) for x in range(a[0],b[0]+1) for y in range(a[1],b[1]+1)]))
    print('Bundled fixed demo basemap extent:', a,b)
