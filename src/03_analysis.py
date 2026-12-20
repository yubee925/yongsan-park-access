"""3단계: 지표 계산
- 인구 배분: 행정동 인구를 주거용 건물에 (바닥면적 × 층수) 비율로 나눔 (집계구 인구 대체)
- 1인당 생활권 공원면적, 공원 수
- 대형공원(1만㎡ 이상) 500m 이내 인구 비율: 개방 전 / 개방 후 경계 기준 / 개방 후 출입구 기준
- 세 지표 순위 평균으로 종합 순위
"""
import pickle
import pandas as pd, geopandas as gpd
from shapely.ops import unary_union
from config import RAW, PROC, OUT, CRS, BUFFER_M, BIG_PARK_M2, NAMSAN_WEIGHT, GARDEN_REL, NAMSAN_WAY, POP_CSV

OUT.mkdir(exist_ok=True)
dong = gpd.read_file(PROC / "yongsan_dong.gpkg").to_crs(CRS)[["emdnm", "geometry"]].rename(columns={"emdnm": "dong"})
pop = pd.read_csv(POP_CSV).set_index("dong")["population"]
dong["pop"] = dong.dong.map(pop)
assert dong["pop"].notna().all()

parks = gpd.read_file(PROC / "parks.gpkg")
garden = parks[parks.osm == f"relation/{GARDEN_REL}"].geometry.iloc[0]
others = parks[parks.osm != f"relation/{GARDEN_REL}"]
ent = gpd.read_file(PROC / "entrances.gpkg")
mil = gpd.read_file(PROC / "military.gpkg").geometry.iloc[0]

# ---- 건물 기반 인구 배분
NONRES = {"commercial","school","university","retail","church","office","hotel","public","hospital","industrial",
          "roof","garage","garages","warehouse","kindergarten","train_station","transportation","government","civic",
          "service","parking","temple","religious","shed","construction","sports_hall","stadium","college","museum",
          "hut","kiosk","toilets","greenhouse","military","fire_station","bridge","cabin","gatehouse","grandstand",
          "pavilion","ruins","shrine","tent","container","carport","barracks","storage_tank","tower","water_tower","manufacture"}
DEF_LEVELS = {"apartments":15,"residential":4,"house":2,"detached":2,"semidetached_house":2,"terrace":3,"dormitory":5,"yes":3}
b = gpd.read_file(PROC / "buildings.gpkg")
b = b[~b.btype.isin(NONRES)].copy()
lv = pd.to_numeric(b["levels"], errors="coerce")
b["lev"] = lv.fillna(b.btype.map(DEF_LEVELS).fillna(3)).clip(1, 60)
b["w"] = b.area * b["lev"]
b = b.set_geometry(b.representative_point())
b = b[~b.within(mil)]
b = gpd.sjoin(b[["w", "geometry"]], dong[["dong", "geometry"]], predicate="within").drop(columns="index_right")
b["popw"] = b.w / b.groupby("dong").w.transform("sum") * b.dong.map(pop)

# ---- 1인당 생활권 공원면적 (남산은 8% 반영)
nam = parks[parks.osm == f"way/{NAMSAN_WAY}"].geometry.iloc[0]
rest = parks[parks.osm != f"way/{NAMSAN_WAY}"]
u_after = unary_union(rest.geometry)
u_before = unary_union(rest[rest.osm != f"relation/{GARDEN_REL}"].geometry)
area = lambda g, u: g.intersection(u).area + NAMSAN_WEIGHT * g.intersection(nam.difference(u)).area
dong["park_area_before"] = [area(g, u_before) for g in dong.geometry]
dong["park_area"] = [area(g, u_after) for g in dong.geometry]
dong["pc_area_before"] = dong.park_area_before / dong["pop"]
dong["pc_area"] = dong.park_area / dong["pop"]

# ---- 공원 수 (대표점이 동 안에 있는 공원)
pts = parks.copy(); pts["geometry"] = parks.representative_point()
cnt = gpd.sjoin(pts, dong[["dong", "geometry"]], predicate="within").groupby("dong").size()
dong["n_parks"] = dong.dong.map(cnt).fillna(0).astype(int)

# ---- 대형공원 500m 접근 인구 비율
big = others[others.area >= BIG_PARK_M2]
buf = {"before": unary_union(big.geometry).buffer(BUFFER_M)}
buf["boundary"] = buf["before"].union(garden.buffer(BUFFER_M))
buf["entrance"] = buf["before"].union(unary_union(ent.geometry).buffer(BUFFER_M))
for k, g in buf.items():
    inside = b[b.within(g)].groupby("dong").popw.sum()
    dong[f"acc_{k}"] = dong.dong.map(inside).fillna(0) / dong["pop"]

# ---- 종합 순위 (1위 = 공원 여건이 가장 좋음)
for c in ["pc_area", "n_parks", "acc_entrance"]:
    dong["r_" + c] = dong[c].rank(ascending=False, method="min")
dong["score"] = dong[["r_pc_area", "r_n_parks", "r_acc_entrance"]].mean(axis=1)
dong["final_rank"] = dong.score.rank(method="min").astype(int)

# ---- 저장 및 요약
dong.to_file(OUT / "result_dong.gpkg")
pickle.dump({"buf": buf, "garden": garden}, open(OUT / "buffers.pkl", "wb"))
cols = ["dong","pop","pc_area_before","pc_area","n_parks","acc_before","acc_boundary","acc_entrance","final_rank"]
dong[cols].sort_values("final_rank").round(3).to_csv(OUT / "result_dong.csv", index=False, encoding="utf-8-sig")

T = dong["pop"].sum()
s = {k: (dong[f"acc_{k}"] * dong["pop"]).sum() for k in buf}
print(f"1인당 생활권 공원면적(구 전체): {dong.park_area_before.sum()/T:.1f}㎡ → {dong.park_area.sum()/T:.1f}㎡")
print(f"대형공원 500m 접근 인구 비율: 개방 전 {s['before']/T:.1%} / 경계 기준 {s['boundary']/T:.1%} / 출입구 기준 {s['entrance']/T:.1%}")
print(f"새로 접근권에 들어온 인구: 경계 기준 {s['boundary']-s['before']:,.0f}명 / 출입구 기준 {s['entrance']-s['before']:,.0f}명")
print("공원 부족 하위 4개 동:", ", ".join(dong.sort_values("final_rank", ascending=False).dong.head(4)))
