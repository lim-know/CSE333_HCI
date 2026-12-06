"""최종 리포트용 보조 분석 (docs/analysis-results.md 5장). 담당: 정원준.

모두 **탐색적 분석**이다. 가설 검정(H1~H5, stats.py)은 바꾸지 않는다. 그 결과를 읽는 데 필요한
구간·분해·그림만 만들고, 새 p값은 내지 않는다.

사용법 (analysis 폴더에서):
    ..\\.venv\\Scripts\\python supplementary.py ..\\data\\raw [출력 폴더, 기본값 analysis/output]

지금 들어 있는 것:
- #7 정밀도: 조건 차이의 신뢰구간 (contrast_intervals)
"""
from __future__ import annotations

import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats as sps

import stats
from build_steps import build_steps
from logdata import load_dataset
from validate_log import validate


# ---------- 공통: analyze.py 와 같은 단계 표 ----------

def load_prepared(root: str) -> pd.DataFrame:
    """analyze.py 와 같은 순서로 본과제 단계 표를 만든다.

    순서: 로그 점검 → 단계 표(build_steps) → 제외·이상치 표시(stats.prepare) → 25% 규칙으로 참가자 제외.
    가설 검정과 같은 단계, 같은 참가자를 써야 여기서 낸 구간이 검정 결과와 맞는다.
    """
    data = load_dataset(root)
    errors, _ = validate(data)
    if errors:
        raise SystemExit(f"로그 점검 오류 {len(errors)}건. validate_log.py 로 먼저 확인한다.")
    prepared = stats.prepare(build_steps(data.events, data.scripts, data.sessions))
    drop = stats.participants_to_drop(prepared)
    return prepared[~prepared["participant"].isin(drop["participant"])]


def complete_wide(cells: pd.DataFrame, dv: str) -> pd.DataFrame:
    """긴 형식 셀 표 → 넓은 형식(행 = 참가자, 열 = C1·C2·C3). 세 조건 중 빈 칸이 있는 참가자는 뺀다.

    stats.py 의 가설 함수(h1·h2·h3)와 같은 규칙이다. RM-ANOVA 가 빈 칸 있는 참가자를 통째로 빼므로,
    구간도 같은 참가자로 계산해야 검정과 짝이 맞는다.
    """
    kept, _ = stats.complete_cases(cells, dv)
    return stats.wide(kept, dv)


# ---------- #7 정밀도: 조건 차이의 신뢰구간 ----------
#
# 왜 하는가: n = 12 라 "유의하지 않다"만으로는 차이가 작은 건지, 그냥 모르는 건지 알 수 없다.
# 구간을 같이 쓰면 "이 정도 큰 차이까지는 배제할 수 없다 / 배제할 수 있다"를 말할 수 있다.
# (분석 계획 1장 6번: 효과크기와 신뢰구간을 p값과 같이 보고)
#
# 시간(H1·H2): 참가자마다 로그 시간 평균의 차이 d = log(A) − log(B) 를 구한다. d 의 평균과 t 분포 구간을
#   낸 뒤 exp 로 되돌리면 "A 가 B 의 몇 배 걸렸나"(기하평균의 비율)가 된다.
#   예: 0.78 이면 A 가 B 보다 22% 빠르고, 1.36 이면 36% 느리다.
# 오차(H3): |log2 오차| 의 차이 C3 − C1 을 그대로 쓴다. 이미 로그 척도라 되돌리지 않는다.
#
# 구간의 종류:
# - 쌍별 비교(H1 세 쌍, H2 계획한 두 쌍): 양측 95%. Holm 보정 전 구간이라, Holm p값과 판정이
#   다를 수 있다. 리포트에 "uncorrected" 라고 적는다.
# - H2 동등성(C2/C3): 양측 90%. TOST(α = .05)와 같은 구간이다. 구간 전체가 0.80~1.25 안에 들어야
#   동등하다고 말할 수 있다 (TOST p < .05 와 같은 판정).
# - H3 비열등성: 단측 95% 상한. 양측 90% 구간의 위쪽 끝과 같다. 상한이 마진 log2(1.10) 보다 작으면
#   비열등 (stats.h3 의 단측 t 검정 p < .05 와 같은 판정).

H1_PAIRS = [("C2", "C1"), ("C3", "C1"), ("C3", "C2")]   # A/B: "A 가 B 의 몇 배"
H2_PAIRS = [("C2", "C1"), ("C3", "C1")]                 # 계획한 비교 (분석 계획 5장): 둘 다 C1 과
EQUIVALENCE_RATIO = (float(np.exp(-stats.TOST_BOUND)), float(np.exp(stats.TOST_BOUND)))   # (0.80, 1.25)

INTERVAL_COLUMNS = ["hypothesis", "contrast", "measure", "interval", "n", "estimate", "ci_low", "ci_high",
                    "bound_low", "bound_high", "meets_bound", "note"]


def paired_interval(a: pd.Series, b: pd.Series, level: float) -> dict:
    """같은 참가자의 두 값 a, b 에서 차이 d = a − b 의 평균과 양측 level 신뢰구간.

    대응 t 검정과 같은 계산이다: 평균 ± t(분위 0.5 + level/2, 자유도 n − 1) × 표준오차.
    단측 95% 상한이 필요하면 level=0.90 으로 부르고 위쪽 끝을 쓴다 (양측 90% 의 위쪽 끝 = 단측 95% 상한).
    """
    d = (a - b).dropna()
    n = len(d)
    mean = float(d.mean())
    se = float(d.std(ddof=1) / np.sqrt(n))
    half = float(sps.t.ppf(0.5 + level / 2, n - 1)) * se
    return {"n": n, "estimate": mean, "se": se, "ci_low": mean - half, "ci_high": mean + half}


def ratio_row(hypothesis: str, w: pd.DataFrame, a: str, b: str, level: float, interval: str, note: str,
              bounds: tuple[float, float] | None = None) -> dict:
    """시간 비율 A/B 한 줄. w 는 로그 시간의 넓은 표. 구간을 exp 로 되돌려 비율 척도로 적는다.

    bounds 를 주면(동등성 범위) 구간 전체가 그 안에 있는지(meets_bound)도 적는다.
    """
    iv = paired_interval(w[a], w[b], level)
    row = {"hypothesis": hypothesis, "contrast": f"{a}/{b}", "measure": "시간 비율 (기하평균)",
           "interval": interval, "n": iv["n"], "estimate": np.exp(iv["estimate"]),
           "ci_low": np.exp(iv["ci_low"]), "ci_high": np.exp(iv["ci_high"]),
           "bound_low": np.nan, "bound_high": np.nan, "meets_bound": pd.NA, "note": note}
    if bounds is not None:
        low, high = bounds
        row.update(bound_low=low, bound_high=high, meets_bound=bool(row["ci_low"] > low and row["ci_high"] < high))
    return row


def h1_intervals(prepared: pd.DataFrame) -> list[dict]:
    """H1 펜+굵기 단계: 세 쌍의 시간 비율과 95% 구간 (보정 전)."""
    w = complete_wide(stats.cell_means(prepared, "switch_size"), "log_t")
    return [ratio_row("H1", w, a, b, 0.95, "양측 95%", "쌍별, Holm 보정 전") for a, b in H1_PAIRS]


def h2_intervals(prepared: pd.DataFrame) -> list[dict]:
    """H2 굵기만 단계: 계획한 두 쌍의 95% 구간 + C2/C3 동등성의 90% 구간 (TOST 와 짝)."""
    w = complete_wide(stats.cell_means(prepared, "size_only"), "log_t")
    rows = [ratio_row("H2", w, a, b, 0.95, "양측 95%", "계획한 쌍, Holm 보정 전") for a, b in H2_PAIRS]
    rows.append(ratio_row("H2", w, "C2", "C3", 0.90, "양측 90%", "동등성: TOST 와 같은 구간",
                          bounds=EQUIVALENCE_RATIO))
    return rows


def h3_interval(prepared: pd.DataFrame) -> list[dict]:
    """H3 첫 시도 굵기 오차: C3 − C1 차이의 단측 95% 상한과 비열등성 마진 비교.

    stats.h3 는 "C3 − 마진" 과 C1 을 단측 t 검정한다. 그 출력의 구간에는 마진이 빠져 있으므로
    여기서는 원래 차이 C3 − C1 에서 직접 계산한다 (마진을 다시 더한 것과 같은 값).
    """
    w = complete_wide(stats.first_attempt_cells(prepared), "abs_log2_err")
    iv = paired_interval(w["C3"], w["C1"], 0.90)
    upper = iv["ci_high"]
    return [{"hypothesis": "H3", "contrast": "C3−C1", "measure": "|log2 굵기 오차| 차이",
             "interval": "단측 95% 상한", "n": iv["n"], "estimate": iv["estimate"],
             "ci_low": -np.inf, "ci_high": upper, "bound_low": np.nan, "bound_high": stats.NONINF_MARGIN,
             "meets_bound": bool(upper < stats.NONINF_MARGIN),
             # 리포트에서 읽기 쉽게: log2 차이를 굵기 배율로. 상한이 0.059 면 2^0.059 ≈ 1.04배
             "note": f"상한을 굵기 배율로 {2 ** upper:.3f}배, 마진은 1.10배"}]


def contrast_intervals(prepared: pd.DataFrame) -> pd.DataFrame:
    """#7 결과 표: H1 세 쌍, H2 두 쌍 + 동등성, H3 비열등성 상한."""
    rows = h1_intervals(prepared) + h2_intervals(prepared) + h3_interval(prepared)
    return pd.DataFrame(rows, columns=INTERVAL_COLUMNS)


# ---------- 실행 ----------

def main(root: str, out_dir: str | None = None) -> int:
    out = Path(out_dir) if out_dir else Path(__file__).resolve().parent / "output"
    out.mkdir(parents=True, exist_ok=True)
    prepared = load_prepared(root)
    print(f"참가자 {prepared['participant'].nunique()}명, 본과제 {len(prepared)}단계")

    intervals = contrast_intervals(prepared)
    with pd.option_context("display.width", 160, "display.max_columns", None):
        print("\n[#7 정밀도: 조건 차이의 신뢰구간]")
        print(intervals.round(4).to_string(index=False))
    intervals.to_csv(out / "보조_정밀도_구간.csv", index=False)
    print(f"\n표 저장: {out}")
    return 0


if __name__ == "__main__":
    # analyze.py 와 같은 이유로 0으로 나누기 경고만 끈다 (값이 모두 같은 칸).
    warnings.filterwarnings("ignore", category=RuntimeWarning)
    if len(sys.argv) not in (2, 3):
        sys.exit("사용법: python supplementary.py <데이터 폴더> [출력 폴더]")
    sys.exit(main(sys.argv[1], sys.argv[2] if len(sys.argv) == 3 else None))
