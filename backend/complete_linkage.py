"""Complete linkage over a directed travel-time table."""
from heapq import heapify, heappop, heappush
from itertools import combinations


def complete_linkage(ids, times, threshold):
    # Sorting the singleton IDs makes equal-distance merges reproducible.
    active = {index: [location] for index, location in enumerate(sorted(ids))}
    distances = {}
    queue = []
    for left, right in combinations(active, 2):
        a, b = active[left][0], active[right][0]
        ab, ba = times.get((a, b)), times.get((b, a))
        if ab is None or ba is None or max(ab, ba) > threshold:
            continue
        distance = max(ab, ba)
        distances[left, right] = distance
        queue.append((distance, left, right))
    heapify(queue)

    next_id = len(active)
    while queue:
        _, left, right = heappop(queue)
        if left not in active or right not in active:
            continue
        members = active.pop(left) + active.pop(right)
        for other in active:
            left_distance = distances.get(tuple(sorted((left, other))))
            right_distance = distances.get(tuple(sorted((right, other))))
            # An absent distance means a missing direction or a pair over the threshold.
            if left_distance is None or right_distance is None:
                continue
            distance = max(left_distance, right_distance)
            distances[other, next_id] = distance
            heappush(queue, (distance, other, next_id))
        active[next_id] = members
        next_id += 1

    return sorted(sorted(members) for members in active.values())
