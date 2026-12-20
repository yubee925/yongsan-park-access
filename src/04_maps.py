"""4단계: 결과 지도 (output/*.png)"""
import pickle
import matplotlib as mpl, matplotlib.pyplot as plt, geopandas as gpd
from matplotlib import font_manager as fm
from shapely.ops import unary_union
from config import RAW, PROC, OUT, BUFFER_M

# 한글 글꼴: 시스템에 NanumGothic/Malgun Gothic/AppleGothic 중 있는 것을 사용
for name in ["NanumGothic", "Malgun Gothic", "AppleGothic"]:
    if any(name == f.name for f in fm.fontManager.ttflist):
        mpl.rcParams["font.family"] = name; break
mpl.rcParams["axes.unicode_minus"] = False

d = gpd.read_file(OUT / "result_dong.gpkg")
e = gpd.read_file(PROC / "entrances.gpkg")
P = pickle.load(open(OUT / "buffers.pkl", "rb")); buf, garden = P["buf"], P["garden"]
g = gpd.GeoSeries([garden], crs=d.crs)
xmin, ymin, xmax, ymax = unary_union(d.geometry).bounds

def frame(ax, title):
    ax.set_xlim(xmin - 200, xmax + 200); ax.set_ylim(ymin - 200, ymax + 200)
    ax.set_axis_off(); ax.set_title(title, fontsize=14, weight="bold")

def labels(ax, col, fmt):
    for _, r in d.iterrows():
        p = r.geometry.representative_point()
        ax.annotate(f"{r.dong}\n{fmt(r[col])}", (p.x, p.y), ha="center", fontsize=7.5)

fig, ax = plt.subplots(1, 3, figsize=(18, 6.6))
d.plot(column="pc_area", cmap="Greens", scheme="UserDefined", classification_kwds=dict(bins=[1, 3, 6, 12]),
       legend=True, ax=ax[0], edgecolor="white", linewidth=0.8,
       legend_kwds=dict(title="㎡/인", loc="lower left", fontsize=9, labels=["1 미만", "1–3", "3–6", "6–12", "12 이상"]))
labels(ax[0], "pc_area", lambda v: f"{v:.1f}")
frame(ax[0], "① 1인당 생활권 공원면적 (개방 후)")

for i, (col, mode, title) in enumerate([
        ("acc_boundary", "boundary", "② 대형공원 500m 접근 인구비율\n(어린이정원 경계 기준)"),
        ("acc_entrance", "entrance", "③ 대형공원 500m 접근 인구비율\n(어린이정원 출입구 기준)")], start=1):
    a = ax[i]
    d.plot(column=col, cmap="Blues", vmin=0, vmax=1, ax=a, edgecolor="white", linewidth=0.8,
           legend=(i == 2), legend_kwds=dict(shrink=0.6, label="접근 인구비율"))
    gpd.GeoSeries([buf["before"]], crs=d.crs).boundary.plot(ax=a, color="gray", linewidth=0.6, linestyle="--")
    g.plot(ax=a, facecolor="#f4a261", edgecolor="#e76f51", alpha=0.8)
    if mode == "boundary":
        g.buffer(BUFFER_M).boundary.plot(ax=a, color="#e76f51", linewidth=1.4)
    else:
        e.buffer(BUFFER_M).boundary.plot(ax=a, color="#e76f51", linewidth=1.4)
        e.plot(ax=a, color="red", markersize=40, marker="*", zorder=5)
    labels(a, col, lambda v: f"{v*100:.0f}%")
    frame(a, title)

fig.text(0.5, 0.02, "회색 점선: 개방 전 대형공원(1만㎡ 이상) 500m권 · 주황: 용산어린이정원 · 주황 실선: 어린이정원 500m권 · ★ 출입구\n"
         "자료: 행정안전부 주민등록인구(2025.8), OpenStreetMap, vuski/admdongkor 행정동 경계(2025.7)",
         ha="center", fontsize=9, color="#444")
plt.tight_layout(rect=[0, 0.06, 1, 1]); plt.savefig(OUT / "map_park_accessibility.png", dpi=150)

fig, a = plt.subplots(figsize=(7, 6.5))
low = d.final_rank >= d.final_rank.max() - 3
d.plot(ax=a, color=low.map({True: "#d62828", False: "#e9ecef"}), edgecolor="white")
for (_, r), l in zip(d.iterrows(), low):
    p = r.geometry.representative_point()
    a.annotate(f"{r.dong}\n{int(r.final_rank)}위", (p.x, p.y), ha="center", fontsize=8, weight="bold" if l else "normal")
g.plot(ax=a, facecolor="#f4a261", alpha=0.7)
frame(a, "④ 종합지표 순위 · 공원 부족 하위 4개 동")
plt.tight_layout(); plt.savefig(OUT / "map_low_rank.png", dpi=150)
print("지도 저장:", OUT)
