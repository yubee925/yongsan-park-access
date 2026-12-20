"""2단계: 분석 레이어 만들기 (공원, 건물, 어린이정원, 출입구)"""
import json
import pandas as pd, geopandas as gpd
from shapely.geometry import Point
from shapely.ops import nearest_points
from config import RAW, PROC, CRS, GARDEN_REL, MILITARY_REL, NAMSAN_WAY, MAIN_GATE, MUSEUM
from osm import way_polygon, relation_polygon, way_full_polygon

PROC.mkdir(parents=True, exist_ok=True)
import shutil; shutil.copy(RAW / "yongsan_dong.gpkg", PROC / "yongsan_dong.gpkg")
nodes, ways = {}, {}
for f in (RAW / "tiles").glob("*.json"):
    for e in json.load(open(f))["elements"]:
        if e["type"] == "node": nodes[e["id"]] = (e["lon"], e["lat"])
        elif e["type"] == "way": ways[e["id"]] = e

# 공원: leisure=park way + relation + 남산공원
parks, bld = [], []
for w in ways.values():
    t = w.get("tags", {})
    if t.get("leisure") == "park":
        p = way_polygon(w, nodes)
        if p: parks.append(dict(osm=f"way/{w['id']}", name=t.get("name"), geometry=p))
    if "building" in t:
        p = way_polygon(w, nodes)
        if p: bld.append(dict(btype=t["building"], levels=t.get("building:levels"), geometry=p))
for f in (RAW / "full").glob("r*.json"):
    rid = int(f.stem[1:])
    if rid == MILITARY_REL: continue
    p, t = relation_polygon(f, rid)
    if not p.is_empty and t.get("leisure") == "park":
        parks.append(dict(osm=f"relation/{rid}", name=t.get("name"), geometry=p))
p, _ = way_full_polygon(RAW / "full" / f"w{NAMSAN_WAY}.json", NAMSAN_WAY)
parks.append(dict(osm=f"way/{NAMSAN_WAY}", name="남산공원", geometry=p))

parks = gpd.GeoDataFrame(parks, crs=4326).to_crs(CRS)
parks = parks[~parks.geometry.is_empty].drop_duplicates("osm")
parks["area"] = parks.area
parks = parks[parks.area >= 100]          # 면적 100㎡ 미만 조각 제거
parks.to_file(PROC / "parks.gpkg")
gpd.GeoDataFrame(bld, crs=4326).to_crs(CRS).to_file(PROC / "buildings.gpkg")

# 어린이정원과 출입구
garden = parks[parks.osm == f"relation/{GARDEN_REL}"].geometry.iloc[0]
main = gpd.GeoSeries([Point(*MAIN_GATE)], crs=4326).to_crs(CRS).iloc[0]
museum = gpd.GeoSeries([Point(*MUSEUM)], crs=4326).to_crs(CRS).iloc[0]
sub = nearest_points(garden.exterior, museum)[0]   # 박물관 북측과 가장 가까운 정원 경계점
gpd.GeoDataFrame(dict(name=["주출입구(게이트14)", "부출입구(박물관 북측, 추정)"]),
                 geometry=[main, sub], crs=CRS).to_file(PROC / "entrances.gpkg")
mil, _ = relation_polygon(RAW / "full" / f"r{MILITARY_REL}.json", MILITARY_REL)
gpd.GeoSeries([mil], crs=4326).to_crs(CRS).to_file(PROC / "military.gpkg")
print("공원", len(parks), "건물", len(bld), "정원 면적", round(garden.area))
