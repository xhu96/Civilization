"""Retrace the existing public-road connections of an Albanian municipal seat."""

import argparse
from hashlib import file_digest
import json
from pathlib import Path

from scipy.sparse.csgraph import dijkstra
from shapely.geometry import LineString

from .extract_kosovo_corridors import describe_path, prepare_network
from .municipalities import PBF_HASH

INPUT = Path(__file__).parent / "input"


def refresh(network, seat, pbf, boundaries):
    with pbf.open("rb") as stream:
        if file_digest(stream, "sha256").hexdigest() != PBF_HASH:
            raise ValueError("Expected the 1 January 2026 Albania road extract")
    hubs = {node["id"]: node for node in network["nodes"]}
    changed = seat["id"]
    links = [edge for edge in network["edges"] if changed in (edge["from"], edge["to"])]
    if not links:
        raise ValueError(f"No corridors found for {changed}")
    neighbours = sorted({edge[key] for edge in links for key in ("from", "to")} - {changed})
    # Preserve the other nodes' existing, road-snapped endpoints exactly.
    points = [dict(seat)] + [dict(hubs[i], coord=hubs[i]["roadCoord"]) for i in neighbours]
    coords, labels, graph, anchors, km, kinds = prepare_network(pbf, boundaries, points)
    hubs[changed].update(points[0])
    for point in points[1:]:
        if point["roadCoord"] != hubs[point["id"]]["roadCoord"]:
            raise ValueError(f"Existing road endpoint changed for {point['id']}")
    ids = [p["id"] for p in points]
    predecessors = dijkstra(graph, indices=anchors, return_predecessors=True)[1]

    def path(a, b):
        i, j = ids.index(a), ids.index(b)
        return describe_path(anchors[i], anchors[j], predecessors[i], graph, coords, km, kinds, labels)

    for edge in links:
        a, b = edge["from"], edge["to"]
        length, road, geometry = path(a, b)
        reverse_length, _, reverse = path(b, a)
        if geometry[0] != hubs[a]["roadCoord"] or geometry[-1] != hubs[b]["roadCoord"]:
            raise ValueError(f"Road endpoint mismatch for {edge['id']}")
        if reverse[0] != geometry[-1] or reverse[-1] != geometry[0]:
            raise ValueError(f"Return road endpoint mismatch for {edge['id']}")
        edge.update(km=length, reverseKm=reverse_length, road=road, path=geometry)
        if LineString(geometry).hausdorff_distance(LineString(reverse)) > 0.0006 or abs(length - reverse_length) > 0.2:
            edge["reversePath"] = reverse
        else:
            edge.pop("reversePath", None)
    return network


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("municipality_id")
    parser.add_argument("pbf", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    seats = json.loads((INPUT / "statistics/seats.json").read_text())
    seat = next(p for p in seats if p["id"] == args.municipality_id)
    network = json.loads((INPUT / "network/network.json").read_text())
    features = json.loads((INPUT / "municipalities.geojson").read_text())["features"]
    result = refresh(network, seat, args.pbf, features)
    args.output.write_text(json.dumps(result, ensure_ascii=False, separators=(",", ":")) + "\n")
