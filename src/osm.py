"""OSM JSON(api/0.6 map·full)에서 폴리곤을 만드는 도우미"""
import json
from shapely.geometry import LineString, Polygon
from shapely.ops import polygonize, unary_union


def way_polygon(way, nodes):
    ids = way["nodes"]
    if len(ids) < 4 or ids[0] != ids[-1] or any(n not in nodes for n in ids):
        return None
    return Polygon([nodes[n] for n in ids]).buffer(0)


def relation_polygon(path, rid):
    d = json.load(open(path))
    nodes = {e["id"]: (e["lon"], e["lat"]) for e in d["elements"] if e["type"] == "node"}
    ways = {e["id"]: e for e in d["elements"] if e["type"] == "way"}
    rel = next(e for e in d["elements"] if e["type"] == "relation" and e["id"] == rid)
    outer, inner = [], []
    for m in rel["members"]:
        if m["type"] != "way" or m["ref"] not in ways:
            continue
        c = [nodes[n] for n in ways[m["ref"]]["nodes"] if n in nodes]
        if len(c) >= 2:
            (inner if m.get("role") == "inner" else outer).append(LineString(c))
    poly = unary_union(list(polygonize(unary_union(outer))))
    if inner:
        poly = poly.difference(unary_union(list(polygonize(unary_union(inner)))))
    return poly.buffer(0), rel.get("tags", {})


def way_full_polygon(path, wid):
    d = json.load(open(path))
    nodes = {e["id"]: (e["lon"], e["lat"]) for e in d["elements"] if e["type"] == "node"}
    way = next(e for e in d["elements"] if e["type"] == "way" and e["id"] == wid)
    return Polygon([nodes[n] for n in way["nodes"]]).buffer(0), way.get("tags", {})
