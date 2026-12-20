"""1단계: 원자료 내려받기
- 행정동 경계: vuski/admdongkor (2025.7, GeoParquet)
- OpenStreetMap: 용산구 일대를 0.01° 타일로 나눠 OSM API(map)로 수집
- 다각형 relation(공원·정원·군사지역 등)은 /full 로 별도 수집
"""
import json, time
import numpy as np, requests, geopandas as gpd
from config import RAW, CRS, GARDEN_REL, MILITARY_REL, NAMSAN_WAY

RAW.mkdir(parents=True, exist_ok=True)
S = requests.Session(); S.headers["User-Agent"] = "yongsan-park-accessibility (student project)"
API = "https://api.openstreetmap.org/api/0.6"

def get(url, path, tries=4):
    if path.exists() and path.stat().st_size > 0:
        return
    for i in range(tries):
        try:
            r = S.get(url, timeout=120, headers={"Accept": "application/json"}); r.raise_for_status()
            path.write_bytes(r.content); return
        except Exception as e:
            print("retry", url, e); time.sleep(3 * (i + 1))
    raise RuntimeError(url)

# 1) 행정동 경계 → 용산구만 추출
pq = RAW / "emd_20250701.parquet"
if not pq.exists():
    r = S.get("https://raw.githubusercontent.com/vuski/admdongkor/master/parquet/emd_20250701.parquet", timeout=300)
    r.raise_for_status(); pq.write_bytes(r.content)
g = gpd.read_parquet(pq)
y = g[(g.sidonm.str.contains("서울")) & (g.sggnm.str.contains("용산"))]
y.to_file(RAW / "yongsan_dong.gpkg")
print("행정동", len(y))

# 2) OSM 타일 (용산구 경계 + 약 700m 여유)
b = y.to_crs(4326).total_bounds; pad = 0.007
tiles = RAW / "tiles"; tiles.mkdir(exist_ok=True)
for x in np.arange(round(b[0] - pad, 3), b[2] + pad, 0.01):
    for yy in np.arange(round(b[1] - pad, 3), b[3] + pad, 0.01):
        bbox = f"{x:.3f},{yy:.3f},{x+0.01:.3f},{yy+0.01:.3f}"
        get(f"{API}/map.json?bbox={bbox}", tiles / f"{bbox.replace(',', '_')}.json")
print("타일", len(list(tiles.glob("*.json"))))

# 3) 타일에 걸친 공원 relation + 고정 relation 전체 형상
rel_ids = {GARDEN_REL, MILITARY_REL}
for f in tiles.glob("*.json"):
    for e in json.load(open(f))["elements"]:
        if e["type"] == "relation" and e.get("tags", {}).get("leisure") == "park":
            rel_ids.add(e["id"])
full = RAW / "full"; full.mkdir(exist_ok=True)
for rid in sorted(rel_ids):
    get(f"{API}/relation/{rid}/full.json", full / f"r{rid}.json")
get(f"{API}/way/{NAMSAN_WAY}/full.json", full / f"w{NAMSAN_WAY}.json")
print("relation", len(rel_ids))
