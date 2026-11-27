"""Regenerate the mall example's synthetic directed matrix; never calls routing."""
import asyncio
import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from backend.main import Location, Study, matrix, ROUTING_URL


def main():
    if ROUTING_URL:
        raise SystemExit('Unset ROUTING_URL: this script creates local synthetic examples only.')
    with (ROOT/'examples/locations.csv').open(newline='', encoding='utf-8') as f:
        locations = [Location.model_validate(r) for r in csv.DictReader(f)]
    result = asyncio.run(matrix(Study(locations=locations)))
    with (ROOT/'examples/travel-times.csv').open('w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=['origin_id', 'destination_id', 'travel_time_minutes'], lineterminator='\n')
        writer.writeheader()
        writer.writerows(result['pairs'])
    print(f"Wrote {len(result['pairs'])} synthetic directed pairs for {len(locations)} malls.")


if __name__ == '__main__':
    main()
