"""Historical traffic scenarios for the local driving graph."""
from dataclasses import dataclass
from functools import lru_cache
from math import isfinite
from typing import NamedTuple

ARTERIALS = {'trunk', 'primary', 'secondary', 'tertiary', 'trunk_link', 'primary_link',
             'secondary_link', 'tertiary_link'}
URBAN_CLASS_FACTORS = {
    'trunk': 1.25, 'primary': 1.1, 'secondary': 1.0, 'tertiary': 0.95,
    'unclassified': 0.9, 'residential': 0.85, 'living_street': 0.65, 'service': 0.65,
}


def inside(point, bounds):
    x, y = point
    west, south, east, north = bounds
    return west <= x <= east and south <= y <= north


class RegionSpeed(NamedTuple):
    city: str
    bounds: tuple[float, ...]
    urban_kmh: float
    motorway_kmh: float


def validate_regions(data):
    if not isinstance(data.get('regions', []), list):
        raise ValueError('Traffic regions must be a list.')
    for region in data.get('regions', []):
        west, south, east, north = region['bounds']
        if not -180 <= west < east <= 180 or not -90 <= south < north <= 90:
            raise ValueError('Invalid traffic region bounds.')
        if region['urban_kmh'].keys() != region['motorway_kmh'].keys():
            raise ValueError('Regional urban and motorway profiles must match.')
        for speeds in (region['urban_kmh'], region['motorway_kmh']):
            for profile, speed in speeds.items():
                if profile not in data['profiles'] or not isfinite(speed) or not 0 < speed <= 130:
                    raise ValueError('Invalid regional speed.')


def default_profile(catalog):
    return 'pm_peak' if 'pm_peak' in catalog['profiles'] else 'baseline'


@lru_cache(maxsize=1024)
def class_cap(road, urban_kmh, motorway_kmh):
    if road == 'motorway':
        return motorway_kmh
    road_class = road.removesuffix('_link')
    return urban_kmh * URBAN_CLASS_FACTORS.get(road_class, 1.0)


@dataclass(frozen=True)
class TrafficCosts:
    regions: tuple[RegionSpeed, ...] = ()
    zones: tuple = ()

    @classmethod
    def from_catalog(cls, catalog, profile):
        if profile == 'baseline':
            return cls()
        regions = tuple(
            RegionSpeed(r['city'], tuple(r['bounds']), r['urban_kmh'][profile], r['motorway_kmh'][profile])
            for r in catalog.get('regions', []) if profile in r['urban_kmh']
        )
        zones = tuple(
            (tuple(z['bounds']), z['speed_factors'][profile])
            for z in catalog['zones'] if profile in z['speed_factors']
        )
        return cls(regions, zones)

    def region_at(self, point):
        for region in self.regions:
            if inside(point, region.bounds):
                return region
        return None

    def travel_minutes(self, start, end, minutes, road, baseline_kmh):
        if not self.regions and (not self.zones or road not in ARTERIALS):
            return minutes
        midpoint = ((start[0] + end[0]) / 2, (start[1] + end[1]) / 2)
        region = self.region_at(midpoint)
        if region is not None:
            cap = class_cap(road, region.urban_kmh, region.motorway_kmh)
            if cap < baseline_kmh:
                minutes *= baseline_kmh / cap
        if road in ARTERIALS and self.zones:
            factor = min((factor for bounds, factor in self.zones if inside(midpoint, bounds)), default=1)
            minutes /= factor
        return minutes
