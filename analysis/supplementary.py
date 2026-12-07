"""최종 리포트용 보조 분석 (docs/analysis-results.md 5장). 담당: 정원준.

모두 **탐색적 분석**이다. 가설 검정(H1~H5, stats.py)은 바꾸지 않는다. 그 결과를 읽는 데 필요한
구간·분해·그림만 만들고, 새 p값은 내지 않는다.

사용법 (analysis 폴더에서):
    ..\\.venv\\Scripts\\python supplementary.py ..\\data\\raw [출력 폴더, 기본값 analysis/output]

지금 들어 있는 것:
- #7 정밀도: 조건 차이의 신뢰구간 (contrast_intervals)
- #6 (a)(b) 오류 쪼개기: 오답 획을 펜·굵기로, 제스처를 결과별로 나누고 참가자별 분포를 본다 (error_breakdown)
- #10 시작점 민감도: 전환 시간을 "지시가 뜬 때"부터 다시 잰다 (start_point_sensitivity)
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


# ---------- #6 (a)(b) 오류 쪼개기 ----------
#
# 왜 하는가: H4 는 "오답 획 + 되돌린 발동"을 펜 다운 100회당으로 합친 값 하나다. 그 값만으로는
# (1) 무엇이 틀렸는지(펜인지 굵기인지), (2) 몇 사람이 낸 오류인지 알 수 없다. C2 는 SD 가 평균의 2배라
# 소수가 대부분을 냈을 가능성이 있었다 (docs/analysis-results.md 3장 H4).
#
# 사람 실수와 인식기 문제로는 나누지 않는다. 로그만으로는 구분할 수 없어서, 로그에 보이는 사건 종류로만
# 나눈다 (12/6 결정). 값은 모두 build_steps.py 가 이미 단계마다 센 열을 더한 것이다. 새로 판정하는 것은 없다.
#
# 단계·참가자: H4(stats.error_cells)와 같다. 지시가 나오지 않은 단계(not_reached)만 빼고, timeout·skipped
# 단계와 본문 복귀·no_change 단계도 넣는다. 그래서 이 표의 합계는 3장 H4 표의 합계와 같아야 한다.
#
# "획" 단위와 "단계" 단위를 둘 다 낸다. 한 단어를 틀린 상태로 다 쓰면 획이 여러 개 생겨서, 획 수는
# 한 번의 실수를 여러 번으로 센다. "오답 획이 하나라도 있었던 단계 수"는 실수 한 번을 한 번으로 센다.

# (단계 표의 열 이름, 리포트용 이름, 세는 단위). 순서대로 표의 행이 된다.
ERROR_MEASURES = [
    ("n_wrong_strokes", "오답 획 (전체)", "획"),
    ("n_wrong_slot", "오답 획: 펜이 틀림", "획"),
    ("n_wrong_size", "오답 획: 펜은 맞고 굵기만 틀림", "획"),
    ("step_wrong", "오답 획이 있었던 단계 (전체)", "단계"),
    ("step_wrong_slot", "펜이 틀린 획이 있었던 단계", "단계"),
    ("step_wrong_size", "굵기만 틀린 획이 있었던 단계", "단계"),
    # 제스처 한 번 = 인식기가 IDLE 를 떠났다가 돌아올 때까지 (build_steps._gesture_episodes)
    ("n_gesture_used", "제스처: 바뀐 상태로 씀 (정상 사용)", "제스처"),
    ("n_gesture_reverted", "제스처: 상태가 바뀐 뒤 되돌림 (H4에 씀)", "제스처"),
    ("n_gesture_unchanged", "제스처: 펜을 댔지만 상태 그대로", "제스처"),
    # build_steps 의 정의상 '펜 없이 슬롯이 바뀌고 정상 사용이 아닌 것'은 모두 되돌림이다 → 위 줄의 일부
    ("n_penless_slot_change", "제스처: 펜 없이 슬롯이 바뀐 뒤 되돌림 (되돌림에 포함)", "제스처"),
]
H4_RATE_LABEL = "H4 지표: 펜 다운 100회당 (오답 획 + 되돌림)"

BREAKDOWN_COLUMNS = ["measure", "unit", "condition", "n_participants", "total", "participants_with_any",
                     "median", "min", "max", "top1_share"]
BY_STEP_TYPE_COLUMNS = ["n_steps", "n_wrong_slot", "n_wrong_size", "step_wrong_slot", "step_wrong_size",
                        "n_gesture_reverted", "n_gesture_unchanged"]


def error_steps(prepared: pd.DataFrame) -> pd.DataFrame:
    """H4 와 같은 단계·참가자만 남기고, '이 단계에 오답 획이 있었나'를 0/1 열로 붙인다."""
    use = prepared[prepared["outcome"] != "not_reached"].copy()
    # H4 는 세 조건 모두 값이 있는 참가자만 쓴다 (complete_cases). 같은 사람을 쓰려고 그 결과를 그대로 따른다.
    _, dropped = stats.complete_cases(stats.error_cells(prepared), "errors_per_100")
    use = use[~use["participant"].isin(dropped)]
    use["step_wrong"] = (use["n_wrong_strokes"] > 0).astype(int)
    use["step_wrong_slot"] = (use["n_wrong_slot"] > 0).astype(int)
    use["step_wrong_size"] = (use["n_wrong_size"] > 0).astype(int)
    return use


def spread(per_participant: pd.Series, with_share: bool = True) -> dict:
    """한 조건 안에서 참가자별 값(개수 또는 비율)이 어떻게 퍼져 있는지.

    - participants_with_any: 0 보다 큰 사람 수 ("몇 명이 이 오류를 냈나")
    - median·min·max: 참가자별 값의 중앙값과 범위. 평균·SD 는 한두 사람에 크게 끌려가서 같이 본다
    - top1_share: 가장 많은 한 사람이 그 조건 합계에서 차지한 몫. 0.85 면 한 사람이 85% 를 냈다.
      합계가 0 이거나 비율 지표(with_share=False)면 비운다
    """
    total = float(per_participant.sum())
    share = float(per_participant.max() / total) if with_share and total > 0 else np.nan
    return {"n_participants": int(per_participant.size), "total": total if with_share else np.nan,
            "participants_with_any": int((per_participant > 0).sum()),
            "median": float(per_participant.median()), "min": float(per_participant.min()),
            "max": float(per_participant.max()), "top1_share": share}


def error_breakdown(prepared: pd.DataFrame) -> pd.DataFrame:
    """#6 (a)(b) 결과 표: 오류 종류 × 조건마다 합계, 낸 사람 수, 참가자별 중앙값·범위, 한 사람의 몫.

    마지막 줄들은 H4 지표 자체(펜 다운 100회당)의 참가자별 분포다. stats.error_cells 값을 그대로 쓴다.
    """
    use = error_steps(prepared)
    columns = [column for column, _, _ in ERROR_MEASURES]
    per = use.groupby(["condition", "participant"])[columns].sum()
    rows = []
    for column, label, unit in ERROR_MEASURES:
        for condition in stats.CONDITION_ORDER:
            if condition not in per.index.get_level_values("condition"):
                continue
            rows.append({"measure": label, "unit": unit, "condition": condition,
                         **spread(per.loc[condition, column])})
    cells, _ = stats.complete_cases(stats.error_cells(prepared), "errors_per_100")
    for condition in stats.CONDITION_ORDER:
        values = cells.loc[cells["condition"] == condition, "errors_per_100"]
        if len(values):
            rows.append({"measure": H4_RATE_LABEL, "unit": "100회당", "condition": condition,
                         **spread(values, with_share=False)})
    return pd.DataFrame(rows, columns=BREAKDOWN_COLUMNS)


def errors_by_step_type(prepared: pd.DataFrame) -> pd.DataFrame:
    """#6 (a)(b) 보조 표: 조건 × 단계 종류마다 오답 획·단계와 되돌림·상태 그대로 제스처의 합계.

    어느 단계에서 생겼는지 보려는 것이다. 예: C3 의 굵기만 단계에서 펜이 틀린 획이 생기면, 굵기만 바꾸려 해도
    손가락 수로 펜을 다시 지정해야 하는 C3 의 구조 때문일 수 있다 (C2 는 1손가락 드래그라 펜이 바뀌지 않는다).
    """
    use = error_steps(prepared).assign(n_steps=1)
    return use.groupby(["condition", "step_type"])[BY_STEP_TYPE_COLUMNS].sum().astype(int).reset_index()


# ---------- #10 시작점 민감도 ----------
#
# 왜 하는가: 주 지표(전환 시간)는 "이전 상태로 그은 마지막 획이 끝난 때(t_prev_ink_end)"부터 잰다.
# 그런데 제스처가 인식되지 않아 이전 상태 그대로 획이 그어지면, 그 획도 본문 획으로 처리되어 시작점이 그 뒤로
# 밀린다. 그러면 실패한 시도에 쓴 시간이 빠진다. 툴바(C1)에서는 거의 없는 일이라 C2·C3 에 유리한 쪽으로 기운다.
#
# 방법: build_steps 가 이미 계산한 "지시가 뜬 때 → 정답 첫 획" 시간(time_cue_to_correct)으로 H1·H2 비율을
# 다시 본다. 지시 시각은 참가자의 행동과 상관없이 정해지므로 실패한 시도가 있어도 밀리지 않는다.
# - 단계와 참가자는 주 분석과 똑같다 (used_for_time). 이상치도 다시 판정하지 않는다. 그래야 달라진 것이
#   시작점 하나뿐이다.
# - 결과를 본 뒤 정한 분석이라 사후(post hoc) 분석이라고 밝힌다. p값은 내지 않는다.
#
# 이 지표의 약점: 제시문형 과제에서는 지시가 뜬 뒤에도 표시할 곳까지 본문을 이어 쓴다. 그 시간이 조건과
# 상관없이 더해지므로 비율이 1 쪽으로 줄어든다. 그래서 크기는 비교하지 않고 방향만 본다. 같은 이유로
# 동등성(0.80~1.25) 판정도 하지 않는다 (비율이 1 쪽으로 줄면 동등해 보이기 쉬워진다).
# 그 시간이 얼마나 되는지 보이려고 "지시 → 시작점" 간격(초)도 같이 낸다.

CUE_TIME = "time_cue_to_correct"


def with_cue_time(prepared: pd.DataFrame) -> pd.DataFrame:
    """주 분석에 쓴 단계에만 두 열을 붙인다: 지시 기준 로그 시간(log_t_cue)과 지시 → 시작점 간격(초).

    간격이 음수일 수 있다: 지시가 뜨기 전에 본문 쓰기를 멈췄으면 시작점(마지막 본문 획 끝)이 지시보다 앞선다.
    """
    out = prepared.copy()
    cue_time = out[CUE_TIME].where(out["used_for_time"] & (out[CUE_TIME] > 0))
    out["log_t_cue"] = np.log(cue_time)
    out["cue_gap_s"] = ((out["t_prev_ink_end"] - out["t_cue"]) / 1000).where(out["used_for_time"])
    return out


def geo_means_note(w: pd.DataFrame) -> str:
    """로그 시간 넓은 표 → "C1 4.16 s · C2 5.65 s · C3 4.42 s" (참가자 로그 평균의 평균을 되돌린 기하평균)."""
    return " · ".join(f"{c} {np.exp(w[c].mean()) / 1000:.2f} s" for c in stats.CONDITION_ORDER if c in w)


def start_point_sensitivity(prepared: pd.DataFrame) -> pd.DataFrame:
    """#10 결과 표: H1·H2 단계마다 세 쌍의 시간 비율 95% 구간을 두 시작점으로, 그리고 지시 → 시작점 간격.

    행 묶음 (가설마다):
    - 본래 지표 (마지막 본문 획 끝 → 정답 첫 획): #7 과 같은 값. 나란히 읽으려고 다시 적는다
    - 지시 기준 (지시 → 정답 첫 획): 같은 단계, 같은 참가자
    - 지시 → 시작점 간격 (초): 참가자 평균의 차이. 이 간격이 C2·C3 에서 길면 시작점이 밀렸다는 뜻일 수 있다.
      다만 본문을 이어 쓴 시간이 대부분이라 차이가 커도 그것만으로 실패한 시도라고 말할 수는 없다
    """
    data = with_cue_time(prepared)
    # 지시 기준 시간이 없는 단계가 있으면 "같은 단계"가 깨진다. 정답 획은 지시 뒤에만 생기므로 0 이어야 한다.
    missing = int((data["used_for_time"] & data["log_t_cue"].isna()).sum())
    if missing:
        raise ValueError(f"주 분석 단계 중 {missing}개에 지시 기준 시간이 없다. build_steps 를 확인한다.")
    rows = []
    for hypothesis, step_type in (("H1", "switch_size"), ("H2", "size_only")):
        primary = complete_wide(stats.cell_means(data, step_type, "log_t"), "log_t")
        cue = complete_wide(stats.cell_means(data, step_type, "log_t_cue"), "log_t_cue")
        gap = complete_wide(stats.cell_means(data, step_type, "cue_gap_s"), "cue_gap_s")
        for label, w in (("시간 비율: 본래 지표 (본문 끝 →)", primary), ("시간 비율: 지시 기준 (지시 →)", cue)):
            note = f"기하평균 {geo_means_note(w)}"
            for a, b in H1_PAIRS:
                row = ratio_row(hypothesis, w, a, b, 0.95, "양측 95%", note)
                row["measure"] = label
                rows.append(row)
        note = "참가자 평균 " + " · ".join(f"{c} {gap[c].mean():.2f} s" for c in stats.CONDITION_ORDER if c in gap)
        for a, b in H1_PAIRS:
            iv = paired_interval(gap[a], gap[b], 0.95)
            rows.append({"hypothesis": hypothesis, "contrast": f"{a}−{b}", "measure": "지시 → 시작점 간격 차이 (초)",
                         "interval": "양측 95%", "n": iv["n"], "estimate": iv["estimate"],
                         "ci_low": iv["ci_low"], "ci_high": iv["ci_high"], "bound_low": np.nan,
                         "bound_high": np.nan, "meets_bound": pd.NA, "note": note})
    return pd.DataFrame(rows, columns=INTERVAL_COLUMNS)


# ---------- 실행 ----------

def main(root: str, out_dir: str | None = None) -> int:
    out = Path(out_dir) if out_dir else Path(__file__).resolve().parent / "output"
    out.mkdir(parents=True, exist_ok=True)
    prepared = load_prepared(root)
    print(f"참가자 {prepared['participant'].nunique()}명, 본과제 {len(prepared)}단계")

    tables = {
        "보조_정밀도_구간.csv": ("#7 정밀도: 조건 차이의 신뢰구간", contrast_intervals(prepared)),
        "보조_오류_분해.csv": ("#6 (a)(b) 오류 쪼개기: 종류 × 조건, 참가자별 분포", error_breakdown(prepared)),
        "보조_오류_단계종류별.csv": ("#6 (a)(b) 보조: 단계 종류별 합계", errors_by_step_type(prepared)),
        "보조_시작점_민감도.csv": ("#10 시작점 민감도 (사후 분석)", start_point_sensitivity(prepared)),
    }
    with pd.option_context("display.width", 200, "display.max_columns", None, "display.max_colwidth", 60):
        for name, (title, table) in tables.items():
            print(f"\n[{title}]")
            print(table.round(4).to_string(index=False))
            table.to_csv(out / name, index=False)
    print(f"\n표 저장: {out}")
    return 0


if __name__ == "__main__":
    # analyze.py 와 같은 이유로 0으로 나누기 경고만 끈다 (값이 모두 같은 칸).
    warnings.filterwarnings("ignore", category=RuntimeWarning)
    # 출력을 파일·파이프로 보내면 Windows 기본 인코딩(cp949)이 쓰여서 '−'(빼기 기호) 같은 글자에서 멈춘다.
    # 그런 글자만 '?'로 바꿔 찍고 계속한다. CSV 파일은 영향이 없다 (UTF-8 로 저장).
    sys.stdout.reconfigure(errors="replace")
    if len(sys.argv) not in (2, 3):
        sys.exit("사용법: python supplementary.py <데이터 폴더> [출력 폴더]")
    sys.exit(main(sys.argv[1], sys.argv[2] if len(sys.argv) == 3 else None))
