"""공통 설정: 경로, 좌표계, 분석 파라미터"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"              # 내려받은 원자료 (git 제외)
PROC = ROOT / "data" / "processed"       # 분석 입력 레이어 (저장소에 포함, 보고서 수치 재현용)
DATA = ROOT / "data"
OUT = ROOT / "output"

CRS = 5179                 # 미터 단위 좌표계 (Korea 2000 / Unified CS)
BUFFER_M = 500             # 근린공원 유치거리 500m
BIG_PARK_M2 = 10_000       # 근린생활권 근린공원 최소 규모 1만㎡
NAMSAN_WEIGHT = 0.08       # 도시자연공원(남산)은 면적의 8%만 반영 (서울시 생활권공원 산정 방식)

# OpenStreetMap ID
GARDEN_REL = 17862382      # 용산어린이정원
MILITARY_REL = 6064633     # 미개방 용산기지 (인구 배분에서 제외)
NAMSAN_WAY = 244397333     # 남산공원 (natural=wood로 태깅되어 별도 처리)
MAIN_GATE = (126.970246, 37.5283307)   # 주출입구(게이트14), OSM 노드
MUSEUM = (126.9803, 37.5240)           # 국립중앙박물관 (부출입구 추정 기준점)

# 행정안전부 주민등록인구 2025년 8월 (data/population_2025_08.csv)
POP_CSV = DATA / "population_2025_08.csv"
