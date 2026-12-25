# /// script
# requires-python = ">=3.12,<3.15"
# dependencies = ["numpy==2.5.5", "scipy==1.18.1", "osmium==4.3.1", "shapely==2.2.0", "pyproj==3.7.2"]
# ///
"""Build reproducible Kosovo public-road corridors between the 38 OSM administrative centres."""

import hashlib
import json
import sys
from array import array
from collections import Counter
from itertools import combinations, pairwise
from pathlib import Path

import numpy as np
import osmium
from pyproj import Geod
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import connected_components, dijkstra, shortest_path
from scipy.spatial import cKDTree
from shapely import contains_xy, prepare, union_all
from shapely.geometry import LineString, shape

GEOD = Geod(ellps="WGS84")
OSM = "https://download.geofabrik.de/europe/kosovo/kosovo-260101.osm.pbf"
OSM_LICENSE = "https://www.openstreetmap.org/copyright"
BASE = Path(__file__).parent

# Typical speeds only decide which mapped path to use. Kilometres measure the
# resulting road geometry. Local public streets allow access to each hub.
SPEED = {
    "motorway": 100,
    "trunk": 85,
    "primary": 65,
    "secondary": 50,
    "tertiary": 40,
    "unclassified": 30,
    "residential": 23,
    "living_street": 10,
    "service": 10,
}


def road_arrays(path):
    """Store each directed road segment with its original geometry nodes and road name."""
    node_indices, coordinates, road_ids = {}, [], {}
    starts, ends, kinds, speeds = (array("I") for _ in range(4))
    ways = (
        osmium.FileProcessor(path)
        .with_locations()
        .with_filter(osmium.filter.EntityFilter(osmium.osm.WAY))
        .with_filter(osmium.filter.KeyFilter("highway"))
    )
    for way in ways:
        tags = way.tags
        road_type = tags["highway"].removesuffix("_link")
        speed = SPEED.get(road_type)
        access = next(
            (
                tags[k]
                for k in ("motorcar", "motor_vehicle", "vehicle", "access")
                if k in tags
            ),
            None,
        )
        if not speed or access in {
            "no",
            "private",
            "agricultural",
            "forestry",
            "delivery",
            "customers",
        }:
            continue
        if tags.get("area") == "yes" or tags.get("service") in {
            "parking_aisle",
            "driveway",
            "drive-through",
        }:
            continue
        direction = tags.get("oneway:motorcar") or tags.get("oneway")
        if direction is None and (
            tags["highway"] == "motorway" or tags.get("junction") == "roundabout"
        ):
            direction = "yes"
        label = tags.get("ref") or tags.get("name") or ""
        road = road_ids.setdefault(label, len(road_ids))
        previous = None
        for node in way.nodes:
            if not node.location.valid():
                previous = None
                continue
            index = node_indices.get(node.ref)
            if index is None:
                index = len(coordinates)
                node_indices[node.ref] = index
                coordinates.append((node.lon, node.lat))
            if previous is not None and previous != index:
                if direction != "-1":
                    starts.append(previous)
                    ends.append(index)
                    kinds.append(road)
                    speeds.append(speed)
                if direction not in {"1", "yes", "true"}:
                    starts.append(index)
                    ends.append(previous)
                    kinds.append(road)
                    speeds.append(speed)
            previous = index
    return (
        np.asarray(coordinates),
        list(road_ids),
        [np.asarray(v) for v in (starts, ends, kinds, speeds)],
    )


def prepare_network(path, features, hubs):
    coords, labels, (starts, ends, kinds, speeds) = road_arrays(path)
    # A 200 m margin accommodates display generalization of the national outline.
    country = union_all([shape(f["geometry"]) for f in features]).buffer(0.002)
    prepare(country)
    inside = contains_xy(country, coords[:, 0], coords[:, 1])
    keep = inside[starts] & inside[ends]
    starts, ends, kinds, speeds = (v[keep] for v in (starts, ends, kinds, speeds))
    a, b = coords[starts], coords[ends]
    km = GEOD.inv(a[:, 0], a[:, 1], b[:, 0], b[:, 1])[2] / 1000
    times = km / speeds
    # Coalesce duplicate directed segments by keeping the fastest tagged way.
    order = np.lexsort((times, ends, starts))
    starts, ends, times, km, kinds = (
        v[order] for v in (starts, ends, times, km, kinds)
    )
    unique = np.r_[True, (np.diff(starts) != 0) | (np.diff(ends) != 0)]
    starts, ends, times, km, kinds = (
        v[unique] for v in (starts, ends, times, km, kinds)
    )
    offsets = np.r_[
        0, np.cumsum(np.bincount(starts.astype(int), minlength=len(coords)))
    ]
    graph = csr_matrix((times, ends, offsets), shape=(len(coords), len(coords)))
    _, components = connected_components(graph, directed=True, connection="strong")
    main = np.flatnonzero(components == np.bincount(components).argmax())
    scale = [np.cos(np.radians(42.6)), 1]
    tree = cKDTree(coords[main] * scale)
    anchors = main[tree.query(np.array([h["coord"] for h in hubs]) * scale)[1]]
    for hub, idx in zip(hubs, anchors):
        center = hub["coord"]
        offset = GEOD.inv(*center, *coords[idx])[2]
        if offset > 750:
            raise ValueError(
                f"{hub['name']} road endpoint is {offset:.0f} m from its mapped hub"
            )
        hub.update(roadCoord=coords[idx].round(5).tolist(), snapMetres=round(offset))
    return coords, labels, graph, anchors, km, kinds


def choose_links(graph, anchors):
    # Add a direct connection when existing hops make a journey at least 30%
    # slower than the real road route; a connected graph with alternative routes
    # emerges without assuming neighbouring seats are connected through a mountain.
    times = np.array([dijkstra(graph, indices=a)[anchors] for a in anchors])
    if not np.isfinite(times).all():
        raise ValueError("Some hubs cannot reach one another on public roads")
    symmetric = (times + times.T) / 2
    chosen = np.zeros_like(times)
    pairs = sorted(
        combinations(range(len(anchors)), 2), key=lambda pair: symmetric[pair]
    )
    links = []
    for i, j in pairs:
        if shortest_path(chosen, directed=False, indices=i)[j] > symmetric[i, j] * 1.30:
            chosen[i, j] = chosen[j, i] = symmetric[i, j]
            links.append((i, j))
    return sorted(links)


def describe_path(start, end, predecessors, graph, coords, segment_km, kinds, labels):
    vertices = [end]
    while vertices[-1] != start:
        previous = predecessors[vertices[-1]]
        if previous < 0:
            raise ValueError("No driving path")
        vertices.append(previous)
    vertices.reverse()
    km, by_label = 0, Counter()
    for a, b in pairwise(vertices):
        offset, last = graph.indptr[a : a + 2]
        idx = offset + np.searchsorted(graph.indices[offset:last], b)
        if idx >= last or graph.indices[idx] != b:
            raise ValueError("Route has an unmapped road segment")
        distance = segment_km[idx]
        km += distance
        if name := labels[kinds[idx]]:
            by_label[name] += distance
    line = LineString(coords[vertices]).simplify(0.00045, preserve_topology=False)
    road = by_label.most_common(1)[0][0] if by_label else "Local roads"
    return round(km, 1), road, np.round(line.coords, 5).tolist()


def compile_network(path, features):
    hubs = []
    for f in features:
        p = f["properties"]
        hubs.append(
            {
                "id": p["id"],
                "name": p["seatName"],
                "coord": p["seat"],
                "osmNode": p["osmNode"],
            }
        )
    coords, labels, graph, anchors, km, kinds = prepare_network(path, features, hubs)
    links = choose_links(graph, anchors)
    edges = {}
    for i, origin in enumerate(anchors):
        _, predecessors = dijkstra(graph, indices=origin, return_predecessors=True)
        for a, b in links:
            if i not in (a, b):
                continue
            target = b if i == a else a
            length, road, route = describe_path(
                origin, anchors[target], predecessors, graph, coords, km, kinds, labels
            )
            pair = (a, b)
            if i == a:
                start, end = hubs[a]["id"], hubs[b]["id"]
                edges[pair] = {
                    "id": f"{start}-{end}",
                    "from": start,
                    "to": end,
                    "km": length,
                    "road": road,
                    "path": route,
                    "bidirectional": True,
                }
            else:
                edge = edges[pair]
                edge["reverseKm"] = length
                # Both directions commonly share a carriageway. Preserve separate
                # mapped geometry for one-way streets, ramps and other detours.
                offset = LineString(edge["path"]).hausdorff_distance(LineString(route))
                if offset > 0.0006 or abs(length - edge["km"]) > 0.2:
                    edge["reversePath"] = route
    for (a, b), edge in edges.items():
        if (
            edge["path"][0] != hubs[a]["roadCoord"]
            or edge["path"][-1] != hubs[b]["roadCoord"]
        ):
            raise ValueError("Unexpected road path endpoints")
        if "reversePath" in edge and (
            edge["reversePath"][0] != hubs[b]["roadCoord"]
            or edge["reversePath"][-1] != hubs[a]["roadCoord"]
        ):
            raise ValueError("Unexpected reverse road path endpoints")
        if min(edge["km"], edge["reverseKm"]) <= 0:
            raise ValueError("Invalid road length")
    return {
        "nodes": hubs,
        "edges": list(edges.values()),
        "sources": [
            {
                "name": "© OpenStreetMap contributors",
                "url": OSM_LICENSE,
                "downloadUrl": OSM,
                "note": "Roads and hub locations from Geofabrik's 1 January 2026 Kosovo extract. Spatial database under ODbL 1.0.",
            }
        ],
        "method": (
            "Each municipality has a mapped administrative centre. "
            "Each link follows a directed public motor-road path in the Kosovo extract. Road classes weight path selection. "
            "Distances sum unsimplified WGS84 geodesic segments and are rounded to 0.1 km. Road is the longest named road by distance. "
            "The displayed path runs from origin to destination. Reverse distance is computed separately, "
            "and reversePath records materially different return geometry (roughly 60 m apart or 0.2 km different in length). "
            "This game network omits turn restrictions, live conditions and minor access exceptions."
        ),
    }


if __name__ == "__main__":
    pbf = Path(sys.argv[1])
    with pbf.open("rb") as f:
        assert (
            hashlib.file_digest(f, "sha256").hexdigest()
            == "dfbfb8a7225b0c7c176d13b270cec062326fdf89d28fca98bfa32b527c0710fe"
        )
    features = json.loads((BASE / "input/kosovo-municipalities.geojson").read_text())[
        "features"
    ]
    road = compile_network(pbf, features)
    (BASE / "input/network/kosovo_corridors.json").write_text(
        json.dumps(road, ensure_ascii=False, separators=(",", ":")) + "\n"
    )
    print(
        len(road["edges"]),
        "corridors for",
        len(road["nodes"]),
        "administrative centres",
    )
