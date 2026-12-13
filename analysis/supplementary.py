"""최종 리포트용 보조 분석 (docs/analysis-results.md 5장). 담당: 정원준.

모두 **탐색적 분석**이다. 가설 검정(H1~H5, stats.py)은 바꾸지 않는다. 그 결과를 읽는 데 필요한
구간·분해·그림만 만들고, 새 p값은 내지 않는다.

사용법 (analysis 폴더에서):
    ..\\.venv\\Scripts\\python supplementary.py ..\\data\\raw [출력 폴더, 기본값 analysis/output]

지금 들어 있는 것:
- #7 정밀도: 조건 차이의 신뢰구간 (contrast_intervals)
- #6 (a)(b) 오류 쪼개기: 오답 획을 펜·굵기로, 제스처를 결과별로 나누고 참가자별 분포를 본다 (error_breakdown)
- #10 시작점 민감도: 전환 시간을 "지시가 뜬 때"부터 다시 잰다 (start_point_sensitivity)
- #5 학습: 조건 안 제시문 순번·세션 안 조건 위치별 전환 시간 표와 그림 (learning_table, fig_learning)
- #6 (c)(d') 손 위치: 정답 전 왼손이 닿은 채 그은 이전 상태 획(실패한 시도 후보)과, 제스처 때 오른손(쓰는 손) 접촉
  (hand_stroke_breakdown, gesture_contact_breakdown)
- #12 검정 요약표: 계획한 H1~H5 검정 전부 + 민감도 세 가지(이상치 포함, 앞선 본문 획 없는 단계 제외,
  far-out 참가자 제외)의 p 와 결론이 같은지 (hypothesis_summary). 같은 검정을 데이터만 바꿔 다시 돌린 것이고,
  새 검정은 더하지 않는다
"""
from __future__ import annotations

import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
import pingouin as pg
from scipy import stats as sps

import figures   # 그림 색·글꼴·크기 규칙을 리포트 그림(fig1~4)과 맞추려고 가져온다
import matplotlib.pyplot as plt   # figures 를 먼저 가져와야 창 없는 백엔드(Agg)가 정해진다
import stats
from build_steps import build_steps, same_state
from logdata import canvas_pen_downs, load_dataset
from validate_log import validate


# ---------- 공통: analyze.py 와 같은 단계 표 ----------

def load_everything(root: str) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """analyze.py 와 같은 순서로 준비한다. (원시 이벤트, 단계 표, 설문 표)를 돌려준다.

    순서: 로그 점검 → 단계 표(build_steps) → 제외·이상치 표시(stats.prepare) → 25% 규칙으로 참가자 제외.
    가설 검정과 같은 단계, 같은 참가자를 써야 여기서 낸 구간이 검정 결과와 맞는다.
    원시 이벤트는 손 위치 분석(#6 c·d')에만, 설문 표는 검정 요약표(#12)의 H5 에만 쓴다.
    """
    data = load_dataset(root)
    errors, _ = validate(data)
    if errors:
        raise SystemExit(f"로그 점검 오류 {len(errors)}건. validate_log.py 로 먼저 확인한다.")
    prepared = stats.prepare(build_steps(data.events, data.scripts, data.sessions))
    dropped = set(stats.participants_to_drop(prepared)["participant"])
    questionnaire = data.questionnaire[~data.questionnaire["participant"].isin(dropped)] \
        if len(data.questionnaire) else data.questionnaire
    return data.events, prepared[~prepared["participant"].isin(dropped)], questionnaire


def load_all(root: str) -> tuple[pd.DataFrame, pd.DataFrame]:
    """(원시 이벤트, 단계 표). 설문이 필요 없을 때 (load_everything 의 앞 두 값)."""
    events, prepared, _ = load_everything(root)
    return events, prepared


def load_prepared(root: str) -> pd.DataFrame:
    """단계 표만 필요할 때 (load_all 의 두 번째 값)."""
    return load_all(root)[1]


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

    cue 열 (12/13 추가): 지시 단계(cued)와 본문 복귀 단계(return)를 나눈다. step_type 은 펜·굵기가 바뀌는지로만
    정해져서 본문 복귀도 굵기만·펜만 단계에 섞여 있다. 그래서 "굵기만 단계에서 몇 번 틀렸나"의 분모(n_steps)를
    지시 단계로만 잡으려면 이 열이 필요하다. 단계 표에 task_type 이 없으면(테스트용 가짜 표) 모두 cued 로 본다.
    """
    use = error_steps(prepared).assign(n_steps=1)
    is_return = use["task_type"].eq("return") if "task_type" in use.columns else False
    use["cue"] = np.where(is_return, "return", "cued")
    return use.groupby(["condition", "step_type", "cue"])[BY_STEP_TYPE_COLUMNS].sum().astype(int).reset_index()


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


# ---------- #5 학습: 연습 부족인가 기법 문제인가 ----------
#
# 왜 하는가: C3 가 느리고 부하가 큰 것이 "아직 덜 익숙해서"인지 보려는 것이다. 순서 효과(3장 보조)가 커서
# 새 기법인 C3 가 연습 부족의 손해를 더 봤을 수 있다는 대안 설명이 있다. 검정은 하지 않고 표와 그림만 낸다.
# (two-way 를 쓰지 않는다는 방침, 분석 계획 1장)
#
# 두 가지로 본다. H1(펜+굵기)·H2(굵기만) 단계를 따로 본다.
# 1) 조건 안 제시문 순번(1~5): 같은 순번에서 C3/C1·C2/C1 비율이 뒤로 갈수록 1에 가까워지나 (따라잡나).
#    - 학습 곡선이 아니다. 아래 주의처럼 순번마다 과제 구성이 달라서, 순번에 따른 시간 변화(기울기)는 해석하지 않는다.
#    - 같은 사람의 값이라 그림에서 참가자마다 선으로 잇는다.
#    - 순번은 제외 규칙을 적용하기 "전"에, 실제로 한 본과제 블록의 순서로 정한다. 그래서 어떤 제시문의 단계가
#      모두 이상치로 빠져도 그 칸은 비어 있을 뿐, 뒤 제시문이 앞으로 당겨지지 않는다.
#    - 주의: 세 제시문 세트(A·B·C)는 같은 순번에 같은 구성의 단계가 있다. 그래서 펜+굵기 단계는 2~4번째 제시문에만,
#      굵기만 단계는 1·2·4·5번째에만 있다. 순번 사이의 변화에는 연습과 함께 "그 제시문에 어떤 과제가 있었나"가
#      섞인다. 반면 같은 순번에서 조건끼리 비교하는 것은 공정하다 (세트가 조건에 고르게 배정됨).
#      그래서 순번마다 C2/C1·C3/C1 비율(같은 사람끼리)도 같이 낸다. C3 가 연습으로 따라잡는다면 이 비율이 줄어야 한다.
# 2) 세션 안 조건 위치(첫째·둘째·셋째): 그 조건을 몇 번째로 했나. 위치마다 4명이고, 위치가 다르면 다른 사람이다.
#    그래서 그림에서 잇지 않는다. 셋째로 한 사람은 앞 조건에서 익힌 것(예: C2 의 Tune)을 가져왔을 수 있다.

LEARNING_STEPS = [("H1", "switch_size"), ("H2", "size_only")]
LEARNING_COLUMNS = ["hypothesis", "view", "level", "condition", "n", "geo_mean_s", "ratio_to_C1", "ratio_n"]


def with_prompt_index(prepared: pd.DataFrame) -> pd.DataFrame:
    """조건 안에서 몇 번째 본과제 제시문인지(prompt_index, 1~5)를 붙인다.

    prepared 는 제외 규칙을 표시만 했지 행을 지우지 않은 본과제 단계 표다. 그래서 여기서 매기는 순번은
    "실제로 한 본과제 블록"의 순서이고, 이상치나 timeout 으로 빠진 단계가 있어도 바뀌지 않는다.
    """
    out = prepared.copy()
    out["block_no"] = pd.to_numeric(out["block"])
    blocks = out[["participant", "condition", "block_no"]].drop_duplicates()
    blocks["prompt_index"] = (blocks.groupby(["participant", "condition"])["block_no"]
                              .rank(method="dense").astype(int))
    return out.merge(blocks, on=["participant", "condition", "block_no"], how="left")


def learning_cells(prepared: pd.DataFrame, step_type: str, by: str) -> pd.DataFrame:
    """참가자 × 조건 × (제시문 순번 또는 조건 위치)마다 로그 전환 시간 평균.

    단계 고르는 규칙은 가설 검정(stats.cell_means)과 같다: 본문 복귀 단계를 빼고, 시간 분석에 쓴 단계만.
    참가자도 검정과 같다 (세 조건 모두 값이 있는 사람).
    """
    data = with_prompt_index(prepared)
    _, dropped = stats.complete_cases(stats.cell_means(prepared, step_type), "log_t")
    use = data[(data["task_type"] != "return") & (data["step_type"] == step_type) & data["used_for_time"]
               & ~data["participant"].isin(dropped)]
    cells = use.groupby(["participant", "condition", by], as_index=False)["log_t"].mean()
    cells[by] = cells[by].astype(int)
    return cells


def learning_table(prepared: pd.DataFrame) -> pd.DataFrame:
    """#5 결과 표. 칸마다 사람 수(n)와 기하평균(초).

    제시문 순번 줄에는 C1 대비 비율도 적는다: 그 순번에 두 조건 값이 다 있는 사람끼리 로그 차이를 평균해
    되돌린 값이다 (ratio_n 이 그 사람 수). 조건 위치 줄은 위치마다 다른 사람이라 같은 사람끼리 비교할 수 없어 비운다.
    """
    rows = []
    for hypothesis, step_type in LEARNING_STEPS:
        for view, by in (("제시문 순번", "prompt_index"), ("조건 위치", "order_index")):
            cells = learning_cells(prepared, step_type, by)
            wide = cells.pivot_table(index="participant", columns=["condition", by], values="log_t")
            for level in sorted(cells[by].unique()):
                for condition in stats.CONDITION_ORDER:
                    if (condition, level) not in wide.columns:
                        continue
                    values = wide[(condition, level)].dropna()
                    row = {"hypothesis": hypothesis, "view": view, "level": int(level), "condition": condition,
                           "n": len(values), "geo_mean_s": float(np.exp(values.mean()) / 1000),
                           "ratio_to_C1": np.nan, "ratio_n": np.nan}
                    if view == "제시문 순번" and condition != "C1" and ("C1", level) in wide.columns:
                        d = (wide[(condition, level)] - wide[("C1", level)]).dropna()
                        if len(d):
                            row.update(ratio_to_C1=float(np.exp(d.mean())), ratio_n=len(d))
                    rows.append(row)
    return pd.DataFrame(rows, columns=LEARNING_COLUMNS)


# 그림 (리포트용, fig1~4 와 같은 색·글꼴). 두 단 너비에 맞춘 크기다. 6쪽에 안 들어가면 문장으로만 쓴다.
LEARNING_FIG_MM = (180, 100)
SECOND_TICKS = [1, 1.5, 2, 3, 4, 6, 8, 12, 16, 24, 32]    # 로그 축 눈금 (초)
POSITION_DODGE = {"C1": -0.22, "C2": 0.0, "C3": 0.22}     # 위치 칸 안에서 조건끼리 겹치지 않게 옆으로


def _log_seconds_axis(ax, low: float, high: float) -> None:
    """y 축: 로그 눈금, 글자는 초. 기하평균을 쓰므로 배율(예: 2배)이 어디서나 같은 길이로 보인다."""
    ax.set_yscale("log")
    ticks = [t for t in SECOND_TICKS if low <= t <= high]
    ax.set_yticks(ticks, [f"{t:g}" for t in ticks])
    ax.yaxis.set_minor_locator(plt.NullLocator())
    ax.set_ylim(low, high)
    ax.yaxis.grid(True, color=figures.GRID, lw=0.6)
    ax.set_axisbelow(True)


EMPTY_PROMPT = "#f0f0f0"   # 해당 단계가 없는 제시문 칸의 바탕 (격자보다 옅게)


def _prompt_panel(ax, cells: pd.DataFrame, condition: str, empty: list[int]) -> None:
    """한 조건의 제시문 순번 1~5. 회색 = 참가자(같은 사람끼리 이음), 색 = 기하평균.

    값이 없는 순번은 비워 두고 선도 끊는다 (NaN 에서 선이 끊긴다). 이유는 두 가지다.
    - 그 제시문에 그 종류의 단계가 아예 없다 (empty). 세 세트 모두 같은 순번에 같은 구성이라 설계상 빈 칸이다:
      펜+굵기 단계는 2~4번째에만, 굵기만 단계는 1·2·4·5번째에만 있다. 이 칸은 회색 바탕으로 칠해 표시한다.
    - 그 사람의 그 제시문 단계가 이상치 등으로 모두 빠졌다. 이 경우 그 사람의 선만 끊긴다.
    """
    levels = np.arange(1, 6)
    for level in empty:
        ax.axvspan(level - 0.4, level + 0.4, color=EMPTY_PROMPT, lw=0, zorder=0)
    own = cells[cells["condition"] == condition]
    wide = own.pivot(index="participant", columns="prompt_index", values="log_t").reindex(columns=levels)
    for _, row in wide.iterrows():
        ax.plot(levels, np.exp(row.to_numpy()) / 1000, color=figures.PERSON, lw=0.5, marker="o", ms=1.8,
                mew=0, zorder=1)
    mean = np.exp(wide.mean()) / 1000          # 칸마다 있는 사람만으로 기하평균
    ax.plot(levels, mean.to_numpy(), color=figures.COLORS[condition], lw=1.6, marker="o", ms=4.5,
            mec="white", mew=1.0, zorder=3)
    ax.set_xticks(levels)
    ax.set_xlim(0.6, 5.4)


def _position_panel(ax, cells: pd.DataFrame) -> None:
    """조건 위치 1~3. 위치마다 조건별로 회색 점 4개(참가자)와 색 점(기하평균). 다른 사람이라 잇지 않는다."""
    for condition in stats.CONDITION_ORDER:
        own = cells[cells["condition"] == condition]
        x = own["order_index"] + POSITION_DODGE[condition]
        ax.plot(x, np.exp(own["log_t"]) / 1000, ls="none", color=figures.PERSON, marker="o", ms=1.8, mew=0,
                zorder=1)
        mean = own.groupby("order_index")["log_t"].mean()
        ax.plot(mean.index + POSITION_DODGE[condition], np.exp(mean.to_numpy()) / 1000, ls="none",
                color=figures.COLORS[condition], marker="o", ms=4.5, mec="white", mew=1.0, zorder=3,
                label=condition)
    ax.set_xticks([1, 2, 3], ["1st", "2nd", "3rd"])
    ax.set_xlim(0.5, 3.5)


def fig_learning(prepared: pd.DataFrame, out: Path, name: str = "fig5_learning") -> list[Path]:
    """#5 그림. 위 줄 H1(펜+굵기), 아래 줄 H2(굵기만). 왼쪽 세 칸은 조건 안 제시문 순번, 오른쪽 칸은 조건 위치.

    값 표(CSV)는 learning_table 과 같은 내용이다. 참가자 번호 없이 점·선만 있어서 그림(PNG)은 docs/figures/ 에
    복사해 커밋한다 (12/7 사용자 결정). 다시 만들면 그 사본도 바꾼다.
    """
    figures._setup_style()
    width, height = (v / 25.4 for v in LEARNING_FIG_MM)
    fig, axes = plt.subplots(2, 4, figsize=(width, height), constrained_layout=True,
                             gridspec_kw={"width_ratios": [1, 1, 1, 1.15]})
    row_labels = {"H1": "Pen + size steps (H1)\nswitching time (s)", "H2": "Size-only steps (H2)\nswitching time (s)"}
    for r, (hypothesis, step_type) in enumerate(LEARNING_STEPS):
        prompt_cells = learning_cells(prepared, step_type, "prompt_index")
        # 어느 조건, 어느 참가자에게도 값이 없는 순번 = 그 종류의 단계가 없는 제시문
        empty = [level for level in range(1, 6) if level not in set(prompt_cells["prompt_index"])]
        position_cells = learning_cells(prepared, step_type, "order_index")
        values = np.exp(pd.concat([prompt_cells["log_t"], position_cells["log_t"]])) / 1000
        # 한 줄 안의 네 칸은 같은 y 범위 (칸끼리 높이를 비교할 수 있게)
        low, high = 0.85 * float(values.min()), 1.15 * float(values.max())
        for c, condition in enumerate(stats.CONDITION_ORDER):
            ax = axes[r, c]
            _prompt_panel(ax, prompt_cells, condition, empty)
            _log_seconds_axis(ax, low, high)
            if r == 0:   # 조건 이름은 위 줄에만 (아래 줄은 같은 열이라 반복하지 않는다)
                ax.set_title(figures.TICKS[condition].replace("\n", " "), fontsize=figures.FONT_PT,
                             color=figures.INK, pad=3)
            if c == 0:
                ax.set_ylabel(row_labels[hypothesis])
            else:
                ax.tick_params(labelleft=False)
            if r == 1:
                ax.set_xlabel("Main prompt within condition")
        ax = axes[r, 3]
        _position_panel(ax, position_cells)
        _log_seconds_axis(ax, low, high)
        ax.tick_params(labelleft=False)
        if r == 0:
            ax.set_title("Condition order in session", fontsize=figures.FONT_PT, color=figures.INK, pad=3)
            ax.legend(ncols=3, loc="upper center", frameon=False, fontsize=figures.FONT_PT - 1, handletextpad=0.2,
                      columnspacing=0.8, borderaxespad=0.2)
        else:
            ax.set_xlabel("Position (4 participants each)")
    # suptitle 은 constrained_layout 이 자리를 잡아 줘서 잘리지 않는다 (fig.text 는 잘릴 수 있다)
    fig.suptitle("Gray = participants (lines join the same person); colored = geometric mean. "
                 "Shaded = prompt with no steps of this type (same layout in every passage set).", x=0.01, ha="left", color=figures.INK_2,
                 fontsize=figures.FONT_PT - 1)
    return figures._save(fig, learning_table(prepared).set_index(["hypothesis", "view", "level", "condition"]),
                         out, name)


# ---------- #6 (c)(d') 손 위치: 실패한 시도 후보와 쓰는 손 접촉 ----------
#
# 왜 하는가: 손바닥 거르기를 쓰지 않았다(프로토타입 palm_px=0, Windows "펜을 사용하는 동안 터치 입력 무시"도 꺼짐,
# docs/device-setup.md). 그래서 펜을 쥔 오른손의 손목·손바닥이 화면에 닿아도 터치로 들어왔고, 인식기는 닿아 있는
# 접촉을 모두 손가락으로 센다. 로그에는 터치 위치(x, y)가 있으므로, 접촉이 어느 손인지 위치로 가른다.
#
# 손 가르는 규칙: 펜 끝보다 왼쪽(x 가 작음)에 닿은 터치 = 왼손(제스처 손가락), 오른쪽 = 오른손(쓰는 손).
# - 참가자는 모두 오른손잡이다. 접촉 크기(width·height)는 모든 터치가 같은 값이라 쓸 수 없다.
# - 근거 (12/7 점검): C1 은 제스처가 없으므로 닿은 것은 모두 쓰는 손인데, 펜 다운 때 닿아 있던 터치의 1% 만 펜 왼쪽
#   이었다. 인식된 제스처의 터치는 C2 91%, C3 75% 가 펜 왼쪽이었다. C3 에서 펜 오른쪽이던 터치는 위치가 C1 의 쓰는 손
#   접촉과 같았다 (펜보다 아래로 500 px 넘게, 화면 가운데~오른쪽). 즉 규칙이 틀린 게 아니라 실제로 쓰는 손이 닿아 있었다.
# - 한계: 펜이 화면 왼쪽 끝에 있으면 왼손 손가락도 펜 오른쪽이 될 수 있다. 드물지만 있다.
# - 데이터를 본 뒤 정한 규칙이라 사후 규칙이라고 밝힌다. 그래서 위치를 보지 않은 집계(A)도 같이 낸다.
#
# (c) 실패한 시도 후보: 지시가 뜬 뒤 ~ 정답 첫 획 전에 "이전 상태"로 그은 획 중, 펜을 댈 때 왼손이 닿아 있던 것.
#     C2·C3 에서는 왼손을 대고 펜을 댔는데 제스처가 인식되지 않아 본문 획이 된 경우일 수 있다 (손가락이 아직 멈추지
#     않았거나 움직였을 때). 이런 획은 지금 본문 획으로 처리되어 오류(H4)에도 전환 시간에도 들어가지 않는다 (#10).
#     C1 에는 제스처가 없으므로, C1 의 값은 "제스처와 상관없이 왼손이 닿아 있던" 기준선이다.
# (d') 제스처 때 쓰는 손 접촉: 제스처의 손가락 수가 정해진 순간(C3 는 슬롯이 정해진 순간)에 닿아 있던 접촉을
#     왼손·오른손으로 나눈다. C3 에서 슬롯 = 왼손 + 오른손 접촉 수이면, 쓰는 손 접촉이 손가락으로 세어진 것이다.
#     오른손 접촉만 있고 왼손이 없으면, 쓰는 손만으로 제스처가 시작된 것이다.
# (d) 늦게 닿은 손가락 (12/13 추가, 사후 분석): 인식기는 ARMED 에 들어가는 순간(첫 손가락이 120 ms 멈춘 때) 화면에
#     닿아 있는 접촉 수로 슬롯을 정하고, 그 뒤에 닿은 손가락은 무시한다(recognition.js setState). 하프 리포트에
#     "여러 손가락이 닿는 시차 처리"를 고치겠다고 적었지만 고치지 않았다. 그래서 손가락을 하나씩 내려놓으면 펜이 덜
#     세어질 수 있다. 왼손만 닿아 있었는데 펜이 틀린 C3 단계가 "사람이 손가락 수를 잘못 댄 것"인지 "인식기가 너무 일찍
#     센 것"인지 가르려고, 제스처마다 슬롯이 정해진 뒤 왼손 손가락이 더 닿았는지 본다.
#     - 펜 전: 슬롯이 정해진 뒤 ~ 펜을 대기 전(발동하지 않았으면 제스처 끝까지)에 왼손 접촉이 동시에 더 많아졌다.
#       인식기가 센 뒤에 손가락이 도착한 경우다.
#     - 펜 뒤: 펜을 댄 뒤 그 펜을 떼기 전(Tune 드래그 중)에 왼손 접촉이 더 많아졌다. 손가락보다 펜이 먼저 내려온
#       경우다. 인식기가 펜을 댈 때 다시 세더라도 펜이 틀렸을 것이다. 펜을 뗀 뒤에 더 닿은 손가락은 틀린 펜을
#       보고 고치려던 것일 수 있어서 넣지 않는다.
#     - 둘 다 아니면 화면에 닿은 손가락 수 그대로 세어진 것이다. 이때 펜이 틀렸다면 닿은 수 자체가 목표와 달랐다.
#       손가락이 화면에 등록되지 않은 경우는 로그에 남지 않아서 사람의 실수와 가를 수 없다.
#
# 단계·참가자는 H4 와 같다 (error_steps). 새 p값은 내지 않는다.

TOUCH_END_EVENTS = ("pointerup", "pointercancel")


def _touch_spans(block: pd.DataFrame) -> list[tuple[float, float, float]]:
    """터치마다 (닿은 시각, 뗀 시각, 닿은 곳의 x). 떼지 않았으면 뗀 시각 = inf.

    build_steps._touch_starts 와 같은 짝짓기에 x 만 더했다. x 는 닿은 순간의 값을 쓴다
    (멈춰 있는 손가락·손바닥은 거의 움직이지 않는다).
    """
    is_touch = block["pointer_type"].fillna("").eq("touch")
    touches = block[is_touch & block["event"].isin(("pointerdown",) + TOUCH_END_EVENTS)]
    open_: dict[float, tuple[float, float]] = {}
    spans = []
    for row in touches.itertuples():
        if row.event == "pointerdown":
            open_[row.pointer_id] = (row.t_event, row.x)
        elif row.pointer_id in open_:
            t0, x = open_.pop(row.pointer_id)
            spans.append((t0, row.t_event, x))
    spans += [(t0, np.inf, x) for t0, x in open_.values()]
    return spans


def contacts_at(spans: list[tuple[float, float, float]], t: float, pen_x: float) -> tuple[int, int]:
    """시각 t 에 닿아 있던 터치 수를 (펜 왼쪽 = 왼손, 펜 오른쪽 = 오른손)으로 나눠 센다."""
    xs = [x for t0, t1, x in spans if t0 <= t < t1]
    if pd.isna(pen_x):
        return 0, 0
    left = sum(1 for x in xs if x < pen_x)
    return left, len(xs) - left


def left_counts_between(spans: list[tuple[float, float, float]], t_from: float, t_to: float,
                        pen_x: float) -> tuple[int, float]:
    """#6 (d) t_from ~ t_to 사이에 동시에 닿아 있던 왼손(펜 왼쪽) 접촉의 최대 수와, 그 사이 새로 닿은 첫 왼손 접촉의 시각.

    t_from 은 슬롯이 정해진 순간(ARMED 진입)이다. 인식기는 이 순간의 접촉 수로 슬롯을 정하고, 뒤에 닿은 손가락은
    슬롯을 바꾸지 않는다. 그래서 최대 수가 t_from 때보다 크면 "인식기가 센 뒤에 손가락이 더 닿았다"는 뜻이다.
    접촉 수는 닿는 순간에만 늘어나므로, t_from 과 새로 닿은 시각들에서만 세면 최대값을 놓치지 않는다.
    새로 닿은 접촉이 없으면 시각은 nan. 펜 위치를 모르면 (0, nan).
    """
    if pd.isna(pen_x):
        return 0, np.nan
    landed = sorted(t0 for t0, _, x in spans if x < pen_x and t_from < t0 <= t_to)
    most = max(contacts_at(spans, t, pen_x)[0] for t in [t_from] + landed)
    return most, (landed[0] if landed else np.nan)


def _pen_strokes(block: pd.DataFrame) -> pd.DataFrame:
    """획 시작(ink_start)마다 시각·단계·펜 상태와, 그 획을 시작한 펜 다운의 x.

    ink_start 줄에는 위치가 없어서, 바로 앞(seq 기준)의 필기 영역 펜 다운에서 x 를 가져온다.
    펜 다운 바로 뒤에 획이 시작되므로 이 짝이 맞다 (제스처로 먹힌 펜 다운은 획이 없어 짝이 생기지 않는다).
    """
    ink = block.loc[block["event"] == "ink_start", ["seq", "t_event", "step_id", "slot", "size"]]
    pens = block.loc[canvas_pen_downs(block), ["seq", "x"]].rename(columns={"x": "pen_x"})
    if ink.empty:
        return ink.assign(pen_x=pd.Series(dtype=float))
    return pd.merge_asof(ink.sort_values("seq"), pens.sort_values("seq"), on="seq", direction="backward")


def _numeric_keys(frame: pd.DataFrame) -> pd.DataFrame:
    out = frame.copy()
    for key in ("block", "step_id"):
        out[key] = pd.to_numeric(out[key], errors="coerce")
    return out


def hand_strokes(events: pd.DataFrame, prepared: pd.DataFrame) -> pd.DataFrame:
    """#6 (c) 단계마다: 지시 뒤 ~ 정답 첫 획 전의 이전 상태 획 수와, 그중 손이 닿아 있던 획 수(A: 위치 무관, B: 왼손).

    정답 획이 없으면(timeout·skipped) 단계 끝까지 본다. 이전 상태 = 단계 표의 prev_slot·prev_size
    (build_steps 와 같은 규칙. 앞 단계를 못 끝냈으면 그때의 펜 상태).
    """
    steps = _numeric_keys(error_steps(prepared))
    events = _numeric_keys(events[events["event"] != "pointermove"])
    rows = []
    for (session_id, block_no), block in events.groupby(["session_id", "block"], sort=False):
        own = steps[(steps["session_id"] == session_id) & (steps["block"] == block_no)]
        if own.empty:
            continue
        block = block.sort_values("seq")
        spans = _touch_spans(block)
        strokes = _pen_strokes(block)
        for step in own.itertuples():
            horizon = step.t_first_correct if pd.notna(step.t_first_correct) else (
                step.t_end if pd.notna(step.t_end) else np.inf)
            window = strokes[(strokes["step_id"] == step.step_id) & (strokes["t_event"] > step.t_cue)
                             & (strokes["t_event"] < horizon)]
            prev_state = (step.prev_slot, step.prev_size)
            n_prev = n_any = n_left = 0
            for s in window.itertuples():
                if not same_state(s.slot, s.size, prev_state):
                    continue
                n_prev += 1
                left, right = contacts_at(spans, s.t_event, s.pen_x)
                n_any += int(left + right > 0)
                n_left += int(left > 0)
            rows.append({"session_id": session_id, "block": block_no, "step_id": step.step_id,
                         "participant": step.participant, "condition": step.condition,
                         "step_type": step.step_type, "task_type": step.task_type,
                         "used_for_time": bool(step.used_for_time),
                         "n_prev_strokes": n_prev, "n_prev_any_touch": n_any, "n_prev_left_touch": n_left})
    return pd.DataFrame(rows)


# (단계 표의 열 이름, 리포트용 이름, 세는 단위)
HAND_STROKE_MEASURES = [
    ("n_prev_strokes", "지시 뒤 ~ 정답 전, 이전 상태로 그은 획 (전체)", "획"),
    ("n_prev_any_touch", "그중 손이 닿아 있던 획 (A: 위치 무관)", "획"),
    ("n_prev_left_touch", "그중 펜 왼쪽에 손이 닿아 있던 획 (B: 왼손)", "획"),
    ("step_prev_left", "B 획이 있었던 단계", "단계"),
    ("time_step", "H1·H2 시간 분석 단계 (분모)", "단계"),
    ("time_step_prev_left", "그중 B 획이 있었던 단계 (#10 과 연결)", "단계"),
]


def hand_stroke_breakdown(events: pd.DataFrame, prepared: pd.DataFrame) -> pd.DataFrame:
    """#6 (c) 결과 표. 형식은 error_breakdown 과 같다 (합계, 낸 사람, 참가자별 중앙값·범위, 한 사람의 몫)."""
    per_step = hand_strokes(events, prepared)
    per_step["step_prev_left"] = (per_step["n_prev_left_touch"] > 0).astype(int)
    timed = per_step["used_for_time"] & per_step["step_type"].isin(["switch_size", "size_only"]) & (
        per_step["task_type"] != "return")
    per_step["time_step"] = timed.astype(int)
    per_step["time_step_prev_left"] = (timed & (per_step["n_prev_left_touch"] > 0)).astype(int)
    columns = [c for c, _, _ in HAND_STROKE_MEASURES]
    per = per_step.groupby(["condition", "participant"])[columns].sum()
    rows = []
    for column, label, unit in HAND_STROKE_MEASURES:
        for condition in stats.CONDITION_ORDER:
            if condition in per.index.get_level_values("condition"):
                rows.append({"measure": label, "unit": unit, "condition": condition,
                             **spread(per.loc[condition, column])})
    return pd.DataFrame(rows, columns=BREAKDOWN_COLUMNS)


def gesture_contacts(events: pd.DataFrame, prepared: pd.DataFrame) -> pd.DataFrame:
    """#6 (d') 제스처(인식기가 IDLE 을 떠났다가 돌아올 때까지)마다, 손가락 수가 정해진 순간의 왼손·오른손 접촉 수.

    - 정해진 순간 (t_set): 제스처 안에서 마지막으로 슬롯이 바뀐 때(slot_change, source=gesture) 또는 ARMED 에
      들어간 때. 펜을 대서 발동(activation)했다면 그 앞까지만 본다. 인식기는 이 순간의 손가락 수로 슬롯을 정한다.
    - 펜 위치: 발동한 펜 다운의 x. 발동하지 않았으면 그 앞의 마지막 펜 다운 x (없으면 뒤의 첫 펜 다운).
    - 제스처의 결과(used·reverted·unchanged·rest)는 build_steps._gesture_episodes 와 같은 시작 시각으로 붙인다.
    - #6 (d) 열: n_left_max_pen = 슬롯이 정해진 뒤 ~ 펜을 댈 때(발동 안 했으면 제스처 끝)까지 동시에 닿은 왼손 접촉의
      최대 수, n_left_max = 그 펜을 뗄 때(gesture_commit)까지의 최대 수 (발동 안 했으면 n_left_max_pen 과 같음),
      late_ms = 슬롯이 정해진 뒤 처음 새로 닿은 왼손 접촉이 몇 ms 늦었나(펜을 댈 때까지만 봄, 없으면 nan).
      제스처 끝 = 인식기가 IDLE 로 돌아온 때 (끝나지 않았으면 블록 끝).
    """
    from build_steps import _gesture_episodes, _strokes   # 단계 표와 같은 제스처 분류를 쓴다

    steps = _numeric_keys(error_steps(prepared))
    events = _numeric_keys(events[(events["event"] != "pointermove") & events["condition"].isin(["C2", "C3"])])
    rows = []
    for (session_id, block_no), block in events.groupby(["session_id", "block"], sort=False):
        own = steps[(steps["session_id"] == session_id) & (steps["block"] == block_no)]
        if own.empty:
            continue
        block = block.sort_values("seq")
        spans = _touch_spans(block)
        pens = block.loc[canvas_pen_downs(block), ["t_event", "x"]]
        kinds = _gesture_episodes(block, _strokes(block))
        kind_at = dict(zip(zip(kinds["step_id"], kinds["t_start"]), kinds["kind"]))
        rec, episode = "IDLE", None
        block_end = block["t_event"].max()
        commits = block.loc[block["event"] == "gesture_commit", "t_event"]   # Tune 중 펜을 뗀 때

        def close(ep, t_end):
            activated = pd.notna(ep["t_activation"])
            t_ref = ep["t_activation"] if activated else ep["t_set"]
            before = pens[pens["t_event"] <= t_ref]
            after = pens[pens["t_event"] > t_ref]
            pen_x = before["x"].iloc[-1] if len(before) else (after["x"].iloc[0] if len(after) else np.nan)
            left, right = contacts_at(spans, ep["t_set"], pen_x)
            # (d) 슬롯이 정해진 뒤 왼손 손가락이 더 닿았나: 펜을 댈 때까지 / 그 펜을 뗄 때까지.
            # 펜을 뗀 뒤에 더 닿은 손가락은 틀린 펜을 보고 고치려던 것일 수 있어서 세지 않는다.
            t_pen = ep["t_activation"] if activated else t_end
            ups = commits[commits > ep["t_activation"]] if activated else commits[:0]
            t_lift = min(ups.min(), t_end) if len(ups) else t_end
            most_pen, first_late = left_counts_between(spans, ep["t_set"], t_pen, pen_x)
            most_all, _ = left_counts_between(spans, ep["t_set"], t_lift, pen_x)
            rows.append({"session_id": session_id, "block": block_no, "step_id": ep["step_id"],
                         "participant": block["participant"].iloc[0], "condition": block["condition"].iloc[0],
                         "kind": kind_at.get((ep["step_id"], ep["t_start"]), "unknown"),
                         "t_set": ep["t_set"], "activated": activated, "slot": ep["slot"],
                         "n_left": left, "n_right": right, "n_left_max_pen": most_pen, "n_left_max": most_all,
                         "late_ms": first_late - ep["t_set"]})

        for row in block.itertuples():
            gesture_slot = row.event == "slot_change" and row.source == "gesture"
            entering = row.event == "rec_state" and row.rec_state != "IDLE" and rec == "IDLE"
            if episode is None and (gesture_slot or entering or row.event == "activation"):
                episode = {"step_id": row.step_id, "t_start": row.t_event, "t_set": row.t_event,
                           "slot": row.slot, "t_activation": np.nan}
            if episode is not None and pd.isna(episode["t_activation"]) and (gesture_slot or entering):
                episode["t_set"], episode["slot"] = row.t_event, row.slot
            if episode is not None and row.event == "activation" and pd.isna(episode["t_activation"]):
                episode["t_activation"] = row.t_event
            if row.event == "rec_state":
                rec = row.rec_state
                if episode is not None and rec == "IDLE":
                    close(episode, row.t_event)
                    episode = None
        if episode is not None:
            close(episode, block_end)
    out = pd.DataFrame(rows)
    if out.empty:
        return out
    # 위 단계 표(H4 와 같은 참가자)에 있는 참가자만
    return out[out["participant"].isin(steps["participant"])].reset_index(drop=True)


def _contact_flags(g: pd.DataFrame) -> pd.DataFrame:
    """제스처마다 접촉 구성 0/1 열. counted_right: C3 에서 슬롯 = 왼손 + 오른손 접촉 수 (쓰는 손이 손가락으로 세어짐)."""
    out = g.copy()
    out["gesture"] = 1
    out["left_only"] = ((out["n_left"] > 0) & (out["n_right"] == 0)).astype(int)
    out["left_and_right"] = ((out["n_left"] > 0) & (out["n_right"] > 0)).astype(int)
    out["right_only"] = ((out["n_left"] == 0) & (out["n_right"] > 0)).astype(int)
    out["counted_right"] = ((out["condition"] == "C3") & (out["n_right"] > 0)
                            & (out["slot"] == out["n_left"] + out["n_right"])).astype(int)
    # #6 (d) C3 에서만: 슬롯이 정해진 뒤 왼손 손가락이 더 닿았나 (펜 전 / 펜 뒤. 펜 전이면 펜 뒤로 세지 않는다)
    c3 = out["condition"] == "C3"
    late_before = c3 & (out["n_left_max_pen"] > out["n_left"])
    out["late_before_pen"] = late_before.astype(int)
    out["late_after_pen"] = (c3 & ~late_before & (out["n_left_max"] > out["n_left"])).astype(int)
    return out


# C3 에서만 세는 열 (C2 는 손가락 수로 펜을 정하지 않는다)
C3_ONLY_MEASURES = {"counted_right", "late_before_pen", "late_after_pen"}

GESTURE_CONTACT_MEASURES = [
    ("gesture", "제스처 (전체, 쉬기 포함)", "제스처"),
    ("left_only", "왼손 접촉만", "제스처"),
    ("left_and_right", "왼손 + 오른손(쓰는 손) 접촉", "제스처"),
    ("right_only", "오른손 접촉만 (왼손 없음)", "제스처"),
    ("counted_right", "C3: 오른손 접촉이 손가락 수에 들어감 (슬롯 = 왼손 + 오른손)", "제스처"),
    ("late_before_pen", "C3 (d): 슬롯이 정해진 뒤 펜을 대기 전에 왼손 손가락이 더 닿음", "제스처"),
    ("late_after_pen", "C3 (d): 펜을 댄 뒤 떼기 전에 왼손 손가락이 더 닿음", "제스처"),
]


def c3_wrong_pen_sources(events: pd.DataFrame, prepared: pd.DataFrame, gestures: pd.DataFrame) -> pd.DataFrame:
    """C3 에서 펜이 틀린 획이 있었던 단계마다, 첫 번째 틀린 획 바로 앞의 제스처가 어떤 접촉으로 슬롯을 정했나.

    - 틀린 획: 목표와 슬롯이 다르고, 이전 상태 획(본문)도 아닌 획 (build_steps 의 n_wrong_slot 과 같은 정의)
    - slot_matches: 틀린 획의 슬롯 = 그 제스처가 정한 슬롯 (그 제스처 때문에 펜이 바뀌었다는 뜻)
    - counted_right: 그 제스처에서 쓰는 손 접촉이 손가락 수에 들어갔다 (슬롯 = 왼손 + 오른손 접촉 수)
    - (d) late_before_pen·late_after_pen: 그 제스처에서 슬롯이 정해진 뒤 왼손 손가락이 더 닿았다 (_contact_flags)
    - (d) wrong_slot·n_left_max: 그 제스처가 정한 슬롯과, 펜을 뗄 때까지 동시에 닿은 왼손 접촉의 최대 수
    - cue: 지시 단계(cued)인지 본문 복귀(return)인지 (errors_by_step_type 과 같은 구분)
    단계 안에 앞선 제스처가 없으면 그 제스처에서 온 값은 False 또는 nan 이다.
    """
    steps = _numeric_keys(error_steps(prepared))
    wrong = steps[(steps["condition"] == "C3") & (steps["n_wrong_slot"] > 0)]
    events = _numeric_keys(events[events["event"] != "pointermove"])
    rows = []
    for step in wrong.itertuples():
        block = events[(events["session_id"] == step.session_id) & (events["block"] == step.block)]
        strokes = _pen_strokes(block.sort_values("seq"))
        own = strokes[strokes["step_id"] == step.step_id]
        prev_state = (step.prev_slot, step.prev_size)
        bad = own[[(s.slot != step.target_slot) and not same_state(s.slot, s.size, prev_state)
                   for s in own.itertuples()]]
        t_bad = bad["t_event"].min()
        before = gestures[(gestures["session_id"] == step.session_id) & (gestures["block"] == step.block)
                          & (gestures["step_id"] == step.step_id) & (gestures["t_set"] < t_bad)]
        last = before.iloc[-1] if len(before) else None
        has = last is not None
        rows.append({"participant": step.participant, "step_type": step.step_type,
                     "cue": "return" if getattr(step, "task_type", None) == "return" else "cued",
                     "target_slot": step.target_slot, "n_wrong_strokes": len(bad),
                     "has_gesture": has,
                     "slot_matches": bool(has and last["slot"] in set(bad["slot"])),
                     "counted_right": bool(has and last["counted_right"] == 1),
                     "left_only": bool(has and last["left_only"] == 1),
                     "late_before_pen": bool(has and last["late_before_pen"] == 1),
                     "late_after_pen": bool(has and last["late_after_pen"] == 1),
                     "wrong_slot": last["slot"] if has else np.nan,
                     "n_left": last["n_left"] if has else np.nan,
                     "n_left_max": last["n_left_max"] if has else np.nan})
    return pd.DataFrame(rows)


def gesture_contact_breakdown(events: pd.DataFrame, prepared: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """#6 (d') 결과 표 두 개.

    1) 조건 × 접촉 구성: 합계, 낸 사람, 참가자별 중앙값·범위, 한 사람의 몫 (error_breakdown 과 같은 형식)
    2) 조건 × 제스처 결과(kind) × 접촉 구성 합계, 그리고 마지막 줄들에 C3 펜 오답 단계의 원인
       (첫 틀린 획 바로 앞의 제스처가 그 슬롯을 정했나, 그 제스처에서 쓰는 손이 손가락으로 세어졌나)
    """
    g = _contact_flags(gesture_contacts(events, prepared))
    columns = [c for c, _, _ in GESTURE_CONTACT_MEASURES]
    per = g.groupby(["condition", "participant"])[columns].sum()
    # 제스처가 한 번도 없던 참가자도 0 으로 넣는다 (분포의 중앙값·범위가 사람 수 기준이 되게)
    people = error_steps(prepared)["participant"].unique()
    rows = []
    for column, label, unit in GESTURE_CONTACT_MEASURES:
        for condition in ("C2", "C3"):
            if column in C3_ONLY_MEASURES and condition != "C3":
                continue
            values = (per.loc[condition, column] if condition in per.index.get_level_values("condition")
                      else pd.Series(dtype=float)).reindex(people, fill_value=0)
            rows.append({"measure": label, "unit": unit, "condition": condition, **spread(values)})
    summary = pd.DataFrame(rows, columns=BREAKDOWN_COLUMNS)

    by_kind = g.groupby(["condition", "kind"])[columns].sum().reset_index()
    sources = c3_wrong_pen_sources(events, prepared, g)
    link = pd.DataFrame([
        {"condition": "C3", "kind": "펜 오답 단계 (전체)", "gesture": len(sources)},
        {"condition": "C3", "kind": "└ 틀린 펜 = 바로 앞 제스처가 정한 슬롯", "gesture": int(sources["slot_matches"].sum())},
        {"condition": "C3", "kind": "└ 그 제스처에서 쓰는 손이 손가락으로 세어짐", "gesture": int(sources["counted_right"].sum())},
        {"condition": "C3", "kind": "  (그런 단계를 낸 사람 수)",
         "gesture": int(sources.loc[sources["counted_right"], "participant"].nunique())},
        {"condition": "C3", "kind": "└ 그 제스처는 왼손 접촉만", "gesture": int(sources["left_only"].sum())},
    ])
    # (d) 왼손만인 단계를 늦게 닿은 손가락으로 다시 나눈다
    left = sources[sources["left_only"]]
    stable = left[~left["late_before_pen"] & ~left["late_after_pen"]]
    size_cued = sources[(sources["step_type"] == "size_only") & (sources["cue"] == "cued")]
    link_d = pd.DataFrame([
        {"condition": "C3", "kind": "  (d) └ 펜을 대기 전에 왼손 손가락이 더 닿음 (인식기가 먼저 셈)",
         "gesture": int(left["late_before_pen"].sum())},
        {"condition": "C3", "kind": "  (d) └ 펜을 댄 뒤 떼기 전에 왼손 손가락이 더 닿음 (펜이 먼저 내려옴)",
         "gesture": int(left["late_after_pen"].sum())},
        {"condition": "C3", "kind": "  (d) └ 더 닿은 손가락 없음 (닿은 수 그대로 세어짐)", "gesture": len(stable)},
        {"condition": "C3", "kind": "  (d)     그중 목표보다 많이 댐", "gesture": int((stable["wrong_slot"] > stable["target_slot"]).sum())},
        {"condition": "C3", "kind": "  (d)     그중 목표보다 적게 댐", "gesture": int((stable["wrong_slot"] < stable["target_slot"]).sum())},
        {"condition": "C3", "kind": "펜 오답 단계 중 굵기만 지시 단계 (복귀 제외)", "gesture": len(size_cued)},
        {"condition": "C3", "kind": "  (그런 단계를 낸 사람 수)", "gesture": int(size_cued["participant"].nunique())},
        {"condition": "C3", "kind": "  └ 틀린 슬롯이 목표보다 큼", "gesture": int((size_cued["wrong_slot"] > size_cued["target_slot"]).sum())},
    ])
    return summary, pd.concat([by_kind, link, link_d], ignore_index=True)


# ---------- 실행 ----------

# ---------- #12 검정 요약표와 민감도 (12/7 데모데이 피드백 후속) ----------
#
# 왜 하는가: 계획한 검정(H1~H5)을 표 하나로 모아 리포트 결과 표로 쓰고, 결론이 분석 선택에 따라
# 바뀌는지를 옆 열에 같이 적는다. "의미 있는 결과"는 p 하나가 아니라 민감도에서도 버티는지로 본다.
#
# 지키는 것:
# - 유의한 것만 고르지 않는다. 계획한 검정은 결과와 상관없이 모두 넣는다.
# - 새 검정을 더하지 않는다. stats.h1~h5 를 그대로 다시 부르고, 넣는 데이터만 바꾼다.
#   (예외: Wilcoxon 효과크기로 순위 이연 상관 r_rb 를 같이 적는다. pingouin 쌍 비교 표의 hedges g 는
#    순위 검정에 맞지 않아서다. p값은 stats 출력 그대로다.)
# - 주 결과는 계획한 분석이다. 민감도 결과가 더 좋게 나와도 주 결과로 바꾸지 않는다.
#
# 민감도 세 가지 (값이 없는 칸 = 그 가설에는 해당하지 않음):
# - with_outliers: 단계 이상치(중앙값 ± 3 MAD)를 빼지 않고 시간을 분석한다. H1·H2 만 해당한다
#   (이상치 규칙은 시간에만 쓴다). 제외 규칙 때문에 결과가 생긴 게 아닌지 본다.
#   참고: 이상치는 참가자 × 조건 × 단계 종류 × 과제 종류 묶음 안에서 판정하는데, 펜+굵기 단계는 묶음마다 1~2개다.
#   값이 2개면 둘 다 중앙값에서 MAD 만큼 떨어져 있어 3 MAD 밖으로 나갈 수 없고, 1개면 MAD 가 0 이라 판정하지 않는다.
#   그래서 실제 데이터에서 H1 은 빠진 단계가 없어 이 민감도의 p 가 주 분석과 같다.
# - no_fallback: 앞선 본문 획이 없는 단계를 뺀다. 분석 계획 6장에 정한 민감도로, analyze.py 의 민감도_* 와 같다. H1·H2.
# - no_far_out: 그 검정에 쓴 참가자 × 조건 값에서 Tukey far-out(figures.far_out) 인 참가자를 뺀다.
#   데이터를 본 뒤 정한 사후 점검이다(결과 문서 9.2). far-out 이 없는 지표는 빈칸.
# consistent: 값이 있는 민감도 모두에서 "p < .05 인가"가 주 분석과 같으면 True.

ALPHA = 0.05
SENSITIVITIES = ["with_outliers", "no_fallback", "no_far_out"]
TIME_METRICS = {"H1 time", "H2 time"}   # with_outliers·no_fallback 이 바꾸는 지표
SUMMARY_COLUMNS = ["hypothesis", "role", "metric", "test", "contrast", "n", "stat_label", "statistic", "p", "p_kind",
                   "effect_name", "effect", "estimate_name", "estimate", "ci_low", "ci_high",
                   *[f"p_{s}" for s in SENSITIVITIES], "n_no_far_out", "consistent", "note"]


def with_outliers(prepared: pd.DataFrame) -> pd.DataFrame:
    """민감도: 단계 이상치를 빼지 않는다. 시간을 잴 수 있는 단계(time_ok)는 모두 시간 분석에 쓴다."""
    out = prepared.copy()
    out["used_for_time"] = out["time_ok"]
    return out


def _row(hypothesis: str, role: str, metric: str, test: str, contrast: str, n: int, stat_label: str,
         statistic: float, p: float, p_kind: str, effect_name: str = "", effect: float = np.nan,
         estimate_name: str = "", estimate: float = np.nan, ci_low: float = np.nan, ci_high: float = np.nan,
         note: str = "") -> dict:
    return {"hypothesis": hypothesis, "role": role, "metric": metric, "test": test, "contrast": contrast, "n": n,
            "stat_label": stat_label, "statistic": float(statistic), "p": float(p), "p_kind": p_kind,
            "effect_name": effect_name, "effect": float(effect), "estimate_name": estimate_name,
            "estimate": float(estimate), "ci_low": float(ci_low), "ci_high": float(ci_high), "note": note}


def _anova_rows(hyp: str, metric: str, result: dict, n: int) -> list[dict]:
    """RM-ANOVA 한 줄. 참가자가 조건 수 이하라 건너뛴 경우(stats._rm_anova 가 문자열을 돌려줌)는 넣지 않는다."""
    a = result.get("anova")
    if not isinstance(a, pd.DataFrame):
        return []
    a0 = a.iloc[0]
    note = f"GG 보정 p = {a0['p_GG_corr']:.3f}" if "p_GG_corr" in a0 else ""
    return [_row(hyp, "주", metric, "RM-ANOVA", "전체", n, f"F({int(a0['ddof1'])}, {int(a0['ddof2'])})",
                 a0["F"], a0["p_unc"], "p", "η²G", a0["ng2"], note=note)]


def _friedman_row(hyp: str, role: str, metric: str, table: pd.DataFrame, n: int) -> dict:
    f0 = table.iloc[0]
    return _row(hyp, role, metric, "Friedman", "전체", n, f"χ²({int(f0['ddof1'])})", f0["Q"], f0["p_unc"], "p",
                "Kendall W", f0["W"])


def _wilcoxon_rows(hyp: str, role: str, metric: str, pairs: pd.DataFrame, w: pd.DataFrame, n: int) -> list[dict]:
    """Wilcoxon 쌍 비교 (Holm). 효과크기 r_rb 는 A − B 가 클수록 양수 (pingouin wilcoxon 의 RBC)."""
    rows = []
    for _, t in pairs.iterrows():
        try:
            rbc = pg.wilcoxon(w[t["A"]], w[t["B"]])["RBC"].iloc[0]
        except ValueError:   # 두 조건 값이 모든 사람에서 같으면(예: 오류 0) scipy 가 계산을 거부한다
            rbc = np.nan
        rows.append(_row(hyp, role, metric, "Wilcoxon", f"{t['A']}–{t['B']}", n, "W", t["W_val"], t["p_corr"],
                         "Holm", "r_rb", rbc))
    return rows


def _time_rows(hyp: str, step_type: str, prepared: pd.DataFrame) -> list[dict]:
    """H1·H2 공통: RM-ANOVA(주) + Friedman(확인) + 쌍 비교. 쌍 비교에는 시간 비율과 95% 구간(보정 전)을 붙인다."""
    metric = f"{hyp} time"
    result = stats.h1(prepared) if hyp == "H1" else stats.h2(prepared)
    w = complete_wide(stats.cell_means(prepared, step_type), "log_t")
    n = len(w)
    rows = _anova_rows(hyp, metric, result, n)
    rows.append(_friedman_row(hyp, "확인", metric, result["friedman"], n))

    def ratio(a: str, b: str, level: float = 0.95) -> dict:
        iv = paired_interval(w[b], w[a], level)   # 비율 B/A: "B 가 A 의 몇 배 걸렸나"
        return {"estimate_name": f"{b}/{a} 시간 비율", "estimate": np.exp(iv["estimate"]),
                "ci_low": np.exp(iv["ci_low"]), "ci_high": np.exp(iv["ci_high"])}

    if hyp == "H1":
        # 세 쌍 대응 t, Holm 은 세 쌍에 걸쳐 (stats.h1)
        for _, t in result["pairs"].iterrows():
            rows.append(_row(hyp, "주", metric, "대응 t", f"{t['A']}–{t['B']}", n, f"t({t['dof']:g})", t["T"],
                             t["p_corr"], "Holm", "Hedges g", t["hedges"], **ratio(t["A"], t["B"]),
                             note="비율 구간은 Holm 보정 전 95%"))
    else:
        # 계획한 두 쌍(C1–C2, C1–C3)만, Holm 은 두 쌍에 걸쳐 (stats.h2 의 pairs_h2)
        for _, t in result["pairs_h2"].iterrows():
            rows.append(_row(hyp, "주", metric, "대응 t", f"{t['A']}–{t['B']}", n, f"t({t['dof']:g})", t["T"],
                             t["p_holm"], "Holm (계획한 2쌍)", "Hedges g", t["hedges"], **ratio(t["A"], t["B"]),
                             note="비율 구간은 Holm 보정 전 95%"))
        tost = result["tost"].iloc[0]
        rows.append(_row(hyp, "주", metric, "TOST 동등성", "C2–C3", n, "", np.nan, tost["pval"],
                         "p (작아야 동등)", **ratio("C3", "C2", 0.90), note="90% 구간이 0.80~1.25 안이어야 동등"))
    rows += _wilcoxon_rows(hyp, "확인", metric, result["pairs_np"], w, n)
    return rows


def _h3_rows(prepared: pd.DataFrame) -> list[dict]:
    """H3: 비열등성(주, |log2 오차|) + 첫 시도 성공률 Friedman(확인)."""
    result = stats.h3(prepared)
    cells = stats.first_attempt_cells(prepared)
    w_err = complete_wide(cells, "abs_log2_err")
    w_first = complete_wide(cells, "first_correct")
    noninf = result["noninferiority"].iloc[0]
    p_col = "p_val" if "p_val" in noninf.index else "p-val"
    iv = paired_interval(w_err["C3"], w_err["C1"], 0.90)   # 양측 90% 의 위쪽 끝 = 단측 95% 상한
    rows = [_row("H3", "주", "H3 error", "비열등성 t (단측)", "C3–C1", len(w_err), f"t({noninf['dof']:g})",
                 noninf["T"], noninf[p_col], "p (작아야 비열등)", estimate_name="C3 − C1 |log2 오차|",
                 estimate=iv["estimate"], ci_low=np.nan, ci_high=iv["ci_high"],
                 note=f"단측 95% 상한, 마진 {stats.NONINF_MARGIN:.3f}"),
            _friedman_row("H3", "확인", "H3 first", result["friedman_first_correct"], len(w_first))]
    return rows


def _h4_rows(prepared: pd.DataFrame) -> list[dict]:
    """H4: Friedman + Wilcoxon (둘 다 주 검정, 분석 계획 5장)."""
    result = stats.h4(prepared)
    w = complete_wide(stats.error_cells(prepared), "errors_per_100")
    n = len(w)
    return [_friedman_row("H4", "주", "H4 errors", result["friedman"], n),
            *_wilcoxon_rows("H4", "주", "H4 errors", result["pairs_np"], w, n)]


def _h5_rows(questionnaire: pd.DataFrame) -> list[dict]:
    """H5: Raw TLX, 선호 순위 각각 Friedman + Wilcoxon (주). 설문이 없으면 빈 목록."""
    result = stats.h5(questionnaire)
    if not result:
        return []
    tlx_cells, rank_cells = stats.questionnaire_cells(questionnaire)
    rows = []
    for key, metric, cells, dv in (("tlx", "H5 TLX", tlx_cells, "tlx_raw"),
                                   ("rank", "H5 rank", rank_cells, "preference_rank")):
        cells = cells.assign(**{dv: pd.to_numeric(cells[dv], errors="coerce")})
        w = complete_wide(cells, dv)
        rows.append(_friedman_row("H5", "주", metric, result[key]["friedman"], len(w)))
        rows += _wilcoxon_rows("H5", "주", metric, result[key]["pairs_np"], w, len(w))
    return rows


def hypothesis_rows(prepared: pd.DataFrame, questionnaire: pd.DataFrame) -> pd.DataFrame:
    """계획한 검정 전부를 한 줄씩 (주 분석 또는 민감도 데이터 하나에 대해)."""
    rows = (_time_rows("H1", "switch_size", prepared) + _time_rows("H2", "size_only", prepared)
            + _h3_rows(prepared) + _h4_rows(prepared) + _h5_rows(questionnaire))
    return pd.DataFrame(rows)


def metric_wides(prepared: pd.DataFrame, questionnaire: pd.DataFrame) -> dict[str, pd.DataFrame]:
    """검정마다 쓰는 참가자 × 조건 값 (far-out 을 찾는 데 쓴다). 키는 hypothesis_rows 의 metric 과 같다."""
    cells = stats.first_attempt_cells(prepared)
    wides = {"H1 time": complete_wide(stats.cell_means(prepared, "switch_size"), "log_t"),
             "H2 time": complete_wide(stats.cell_means(prepared, "size_only"), "log_t"),
             "H3 error": complete_wide(cells, "abs_log2_err"),
             "H3 first": complete_wide(cells, "first_correct"),
             "H4 errors": complete_wide(stats.error_cells(prepared), "errors_per_100")}
    if len(questionnaire):
        tlx, rank = stats.questionnaire_cells(questionnaire)
        wides["H5 TLX"] = complete_wide(tlx, "tlx_raw")
        wides["H5 rank"] = complete_wide(rank.assign(preference_rank=pd.to_numeric(rank["preference_rank"])),
                                         "preference_rank")
    return wides


def far_out_participants(wide: pd.DataFrame) -> list[str]:
    """어느 조건에서든 Tukey far-out 인 참가자 (figures.far_out 과 같은 기준: Q1 − 3 IQR, Q3 + 3 IQR)."""
    flagged = wide.apply(figures.far_out)
    return sorted(flagged.index[flagged.any(axis=1)])


def hypothesis_summary(prepared: pd.DataFrame, questionnaire: pd.DataFrame) -> pd.DataFrame:
    """#12 검정 요약표: 주 분석 한 줄마다 민감도 세 가지의 p 를 옆에 붙이고, 결론이 같은지(consistent) 표시한다."""
    key = ["hypothesis", "metric", "test", "contrast"]
    main = hypothesis_rows(prepared, questionnaire)

    def p_from(table: pd.DataFrame, metrics: set[str]) -> pd.Series:
        """다른 데이터로 다시 돌린 표에서 metrics 에 해당하는 줄의 p 만 주 표의 줄 순서대로 가져온다."""
        part = table[table["metric"].isin(metrics)].set_index(key)["p"]
        return main.set_index(key).index.map(lambda k: part.get(k, np.nan)).to_numpy(dtype=float)

    main["p_with_outliers"] = p_from(hypothesis_rows(with_outliers(prepared), questionnaire), TIME_METRICS)
    main["p_no_fallback"] = p_from(hypothesis_rows(stats.without_fallback(prepared), questionnaire), TIME_METRICS)

    # far-out: 지표마다 그 지표에서 걸린 참가자만 빼고 다시 돌린다 (설문 지표면 설문에서, 아니면 단계 표에서 뺀다)
    main["p_no_far_out"] = np.nan
    main["n_no_far_out"] = np.nan
    for metric, wide in metric_wides(prepared, questionnaire).items():
        drop = far_out_participants(wide)
        if not drop:
            continue
        rerun = hypothesis_rows(prepared[~prepared["participant"].isin(drop)],
                          questionnaire[~questionnaire["participant"].isin(drop)] if len(questionnaire) else questionnaire)
        mask = (main["metric"] == metric).to_numpy()
        main.loc[mask, "p_no_far_out"] = p_from(rerun, {metric})[mask]
        main.loc[mask, "n_no_far_out"] = len(wide) - len(drop)

    significant = main["p"] < ALPHA
    sens = main[[f"p_{s}" for s in SENSITIVITIES]]
    same = sens.lt(ALPHA).eq(significant, axis=0) | sens.isna()
    # 해당하는 민감도가 하나도 없는 줄(H5 등)은 "같다"가 아니라 "확인 안 함"(빈칸)으로 둔다
    main["consistent"] = same.all(axis=1).astype("boolean").mask(sens.isna().all(axis=1))
    return main.reindex(columns=SUMMARY_COLUMNS)


def main(root: str, out_dir: str | None = None) -> int:
    out = Path(out_dir) if out_dir else Path(__file__).resolve().parent / "output"
    out.mkdir(parents=True, exist_ok=True)
    events, prepared, questionnaire = load_everything(root)
    print(f"참가자 {prepared['participant'].nunique()}명, 본과제 {len(prepared)}단계")
    contact_summary, contact_by_kind = gesture_contact_breakdown(events, prepared)

    tables = {
        "보조_정밀도_구간.csv": ("#7 정밀도: 조건 차이의 신뢰구간", contrast_intervals(prepared)),
        "보조_오류_분해.csv": ("#6 (a)(b) 오류 쪼개기: 종류 × 조건, 참가자별 분포", error_breakdown(prepared)),
        "보조_오류_단계종류별.csv": ("#6 (a)(b) 보조: 단계 종류(지시·복귀)별 합계", errors_by_step_type(prepared)),
        "보조_시작점_민감도.csv": ("#10 시작점 민감도 (사후 분석)", start_point_sensitivity(prepared)),
        "보조_학습.csv": ("#5 학습: 제시문 순번·조건 위치별 기하평균", learning_table(prepared)),
        "보조_손위치_이전상태획.csv": ("#6 (c) 정답 전 이전 상태 획과 손 접촉 (A 위치 무관, B 왼손)",
                                    hand_stroke_breakdown(events, prepared)),
        "보조_손위치_제스처접촉.csv": ("#6 (d')(d) 제스처 때 왼손·오른손 접촉과 늦게 닿은 손가락", contact_summary),
        "보조_손위치_제스처접촉_결과별.csv": ("#6 (d')(d) 제스처 결과별 접촉 구성 + C3 펜 오답 단계와 늦게 닿은 손가락",
                                       contact_by_kind),
        "보조_검정요약.csv": ("#12 검정 요약표 + 민감도 (이상치 포함, 앞선 본문 획 없는 단계 제외, far-out 제외)",
                           hypothesis_summary(prepared, questionnaire)),
    }
    with pd.option_context("display.width", 200, "display.max_columns", None, "display.max_colwidth", 60):
        for name, (title, table) in tables.items():
            print(f"\n[{title}]")
            print(table.round(4).to_string(index=False))
            table.to_csv(out / name, index=False)
    print(f"\n표 저장: {out}")
    fig_dir = out / "figures"   # figures.py 의 fig1~4 와 같은 폴더
    fig_dir.mkdir(parents=True, exist_ok=True)
    made = fig_learning(prepared, fig_dir)
    print(f"그림 저장: {made[0]}")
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
