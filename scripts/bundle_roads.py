"""Build the bundled road extract from a Geofabrik Philippines OSM snapshot."""
import argparse
import sys
from pathlib import Path

import osmium

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from backend.road_network import REGIONS, ROAD_SPEED, inside


def bundle(source: Path, output: Path):
    region_nodes = set()
    for node in osmium.FileProcessor(source, osmium.osm.NODE):
        if not node.location.valid():
            continue
        point = node.lon, node.lat
        if any(inside(point, bounds) for bounds in REGIONS):
            region_nodes.add(node.id)
    print(f'Found {len(region_nodes):,} OSM nodes in the study regions.', flush=True)

    # Keep complete road ways so shared junctions, directions and access tags
    # survive extraction. The local engine clips segments to its study bounds.
    count = 0
    output.parent.mkdir(parents=True, exist_ok=True)
    with osmium.BackReferenceWriter(output, source) as writer:
        for way in osmium.FileProcessor(source, osmium.osm.WAY):
            if way.tags.get('highway') in ROAD_SPEED and any(n.ref in region_nodes for n in way.nodes):
                writer.add_way(way)
                count += 1
    print(f'Wrote {count:,} road ways to {output}.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    bundle(args.source, args.output)
