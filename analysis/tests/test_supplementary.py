"""보조 분석(supplementary.py) 테스트. 실행: analysis 폴더에서 python -m unittest discover -s tests

구간이 가설 검정과 짝이 맞는지(같은 판정을 내리는지)를 주로 본다.
"""
import sys
import unittest
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
import pingouin as pg
from scipy import stats as sps

ANALYSIS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ANALYSIS))

import stats  # noqa: E402
import supplementary as sup  # noqa: E402

SAMPLE = ANALYSIS.parent / "data" / "sample"
warnings.filterwarnings("ignore", category=RuntimeWarning)
PARTICIPANTS = [f"P{i:02d}" for i in range(1, 13)]


def time_frame(step_type: str, c1, c2, c3) -> pd.DataFrame:
    """가짜 단계 표 (참가자 × 조건마다 단계 하나). c1·c2·c3 는 참가자별 시간(ms) 배열."""
    rows = []
    for i, p in enumerate(PARTICIPANTS[:len(c1)]):
        for cond, values in (("C1", c1), ("C2", c2), ("C3", c3)):
            rows.append({"participant": p, "condition": cond, "step_type": step_type, "task_type": "word",
                         "used_for_time": True, "log_t": float(np.log(values[i]))})
    return pd.DataFrame(rows)


def error_frame(c1, c2, c3) -> pd.DataFrame:
    """가짜 단계 표 (H3용). c1·c2·c3 는 참가자별 |log2 굵기 오차|."""
    rows = []
    for i, p in enumerate(PARTICIPANTS[:len(c1)]):
        for cond, values in (("C1", c1), ("C2", c2), ("C3", c3)):
            rows.append({"participant": p, "condition": cond, "step_type": "size_only", "task_type": "word",
                         "needs_change": True, "first_size_log2_err": float(values[i]),
                         "first_correct": bool(values[i] < 0.1)})
    return pd.DataFrame(rows)


class PairedIntervalTest(unittest.TestCase):
    def test_matches_scipy_and_pingouin_paired_t(self):
        """scipy 대응 t 구간과 정확히 같고, pingouin 출력과는 반올림 범위 안에서 같다.

        pingouin 0.7.0 은 구간을 소수 둘째 자리로 반올림해서 내보낸다. 그래서 리포트용 구간은
        pingouin 출력을 옮겨 쓰지 않고 이 파일에서 직접 계산한다.
        """
        rng = np.random.default_rng(1)
        x = pd.Series(rng.normal(0, 1, 12))
        y = x + rng.normal(0.2, 0.3, 12)
        for level, column in ((0.95, "CI95"), (0.90, "CI90")):
            ours = sup.paired_interval(x, y, level)
            exact = sps.ttest_rel(x, y).confidence_interval(confidence_level=level)
            self.assertAlmostEqual(ours["ci_low"], exact.low, places=10)
            self.assertAlmostEqual(ours["ci_high"], exact.high, places=10)
            rounded = pg.ttest(x, y, paired=True, confidence=level)[column].iloc[0]
            self.assertAlmostEqual(ours["ci_low"], rounded[0], delta=0.005)
            self.assertAlmostEqual(ours["ci_high"], rounded[1], delta=0.005)


class ContrastIntervalTest(unittest.TestCase):
    def test_ratio_reads_as_a_over_b(self):
        """C3 가 모든 사람에게서 C1 의 2배 걸리면 C3/C1 ≈ 2, C2 = C1 이면 C2/C1 ≈ 1."""
        rng = np.random.default_rng(2)
        c1 = rng.uniform(2000, 5000, 12)
        frame = time_frame("switch_size", c1, c1 * np.exp(rng.normal(0, 0.01, 12)),
                           2 * c1 * np.exp(rng.normal(0, 0.01, 12)))
        rows = {r["contrast"]: r for r in sup.h1_intervals(frame)}
        self.assertAlmostEqual(rows["C3/C1"]["estimate"], 2, delta=0.02)
        self.assertAlmostEqual(rows["C3/C2"]["estimate"], 2, delta=0.02)
        self.assertAlmostEqual(rows["C2/C1"]["estimate"], 1, delta=0.02)
        self.assertLess(rows["C3/C1"]["ci_low"], rows["C3/C1"]["estimate"])
        self.assertGreater(rows["C3/C1"]["ci_high"], rows["C3/C1"]["estimate"])

    def test_equivalence_interval_gives_the_same_verdict_as_tost(self):
        """90% 구간이 0.80~1.25 안 ⇔ stats.h2 의 TOST p < .05 (같은 질문을 두 방식으로 본 것)."""
        rng = np.random.default_rng(3)
        c1 = rng.uniform(2000, 5000, 12)
        c2 = c1 * np.exp(rng.normal(0, 0.1, 12))
        for c3, expected in ((c2 * np.exp(rng.normal(0, 0.03, 12)), True),     # 거의 같음 → 동등
                             (c2 * 1.5 * np.exp(rng.normal(0, 0.1, 12)), False)):  # 1.5배 → 동등 아님
            frame = time_frame("size_only", c1, c2, c3)
            row = sup.h2_intervals(frame)[-1]
            self.assertEqual(row["contrast"], "C2/C3")
            self.assertEqual(row["meets_bound"], expected)
            tost_p = stats.h2(frame)["tost"]["pval"].iloc[0]
            self.assertEqual(row["meets_bound"], tost_p < 0.05)

    def test_noninferiority_bound_gives_the_same_verdict_as_h3(self):
        """단측 95% 상한 < 마진 ⇔ stats.h3 의 단측 t 검정 p < .05. 상한은 h3 출력 구간 + 마진과 같다."""
        rng = np.random.default_rng(4)
        c1 = np.abs(rng.normal(0.03, 0.02, 12))
        for c3, expected in ((c1 + np.abs(rng.normal(0.02, 0.02, 12)), True),   # 조금 나쁨 → 비열등
                             (c1 + np.abs(rng.normal(0.30, 0.05, 12)), False)):  # 많이 나쁨 → 아님
            frame = error_frame(c1, c1, c3)
            row = sup.h3_interval(frame)[0]
            self.assertEqual(row["meets_bound"], expected)
            h3 = stats.h3(frame)["noninferiority"]
            self.assertEqual(row["meets_bound"], h3["p_val"].iloc[0] < 0.05)
            # stats.h3 와 같은 검정("C3 − 마진" vs C1, 단측)의 구간에 마진을 다시 더하면 우리 상한과 같아야 한다.
            # 정확한 비교는 scipy 로, pingouin 출력(반올림됨)과는 반올림 범위 안에서 본다.
            w = sup.complete_wide(stats.first_attempt_cells(frame), "abs_log2_err")
            shifted = sps.ttest_rel(w["C3"] - stats.NONINF_MARGIN, w["C1"], alternative="less")
            self.assertAlmostEqual(row["ci_high"], shifted.confidence_interval(0.95).high + stats.NONINF_MARGIN,
                                   places=10)
            self.assertAlmostEqual(row["ci_high"], h3["CI95"].iloc[0][1] + stats.NONINF_MARGIN, delta=0.005)

    def test_participants_missing_a_condition_are_left_out(self):
        """검정(complete_cases)과 같은 참가자를 쓴다: 세 조건 중 하나라도 빠진 사람은 뺀다."""
        rng = np.random.default_rng(5)
        c1 = rng.uniform(2000, 5000, 12)
        frame = time_frame("switch_size", c1, c1 * 1.2, c1 * 1.1)
        frame = frame[~((frame["participant"] == "P12") & (frame["condition"] == "C3"))]
        self.assertTrue(all(r["n"] == 11 for r in sup.h1_intervals(frame)))

    def test_runs_on_sample(self):
        table = sup.contrast_intervals(sup.load_prepared(SAMPLE))
        self.assertEqual(table["hypothesis"].tolist(), ["H1"] * 3 + ["H2"] * 3 + ["H3"])
        self.assertEqual(table["contrast"].tolist(),
                         ["C2/C1", "C3/C1", "C3/C2", "C2/C1", "C3/C1", "C2/C3", "C3−C1"])
        self.assertTrue((table["n"] == 4).all())


# ---------- #6 (a)(b) 오류 쪼개기 ----------

ERROR_COUNTS = ["n_wrong_slot", "n_wrong_size", "n_gesture_used", "n_gesture_reverted", "n_gesture_unchanged",
                "n_penless_slot_change"]


def count_frame(n_participants: int = 4, steps_per_cell: int = 3) -> pd.DataFrame:
    """가짜 단계 표 (오류용). 처음엔 오류 0, 펜 다운 100. 테스트마다 필요한 칸만 바꾼다."""
    rows = []
    for p in PARTICIPANTS[:n_participants]:
        for cond in ("C1", "C2", "C3"):
            for step in range(steps_per_cell):
                rows.append({"participant": p, "condition": cond, "step_id": step, "step_type": "size_only",
                             "outcome": "completed", "n_pen_downs": 100, **dict.fromkeys(ERROR_COUNTS, 0)})
    frame = pd.DataFrame(rows)
    frame["n_wrong_strokes"] = 0
    return frame


def set_counts(frame: pd.DataFrame, participant: str, condition: str, step: int, **counts) -> None:
    """한 단계의 개수를 바꾼다. 오답 획 전체는 펜 + 굵기의 합으로 맞춘다 (build_steps 와 같은 관계)."""
    at = (frame["participant"] == participant) & (frame["condition"] == condition) & (frame["step_id"] == step)
    for column, value in counts.items():
        frame.loc[at, column] = value
    frame.loc[at, "n_wrong_strokes"] = frame.loc[at, "n_wrong_slot"] + frame.loc[at, "n_wrong_size"]


def breakdown_row(table: pd.DataFrame, label_start: str, condition: str) -> pd.Series:
    rows = table[table["measure"].str.startswith(label_start) & (table["condition"] == condition)]
    assert len(rows) == 1, (label_start, condition, len(rows))
    return rows.iloc[0]


class ErrorBreakdownTest(unittest.TestCase):
    def test_strokes_and_steps_count_one_slip_differently(self):
        """한 단계에서 틀린 펜으로 획 20개를 그으면: 획은 20, 단계는 1. 한 사람이 전부 냈으니 몫은 1."""
        frame = count_frame()
        set_counts(frame, "P01", "C2", 0, n_wrong_slot=20)
        table = sup.error_breakdown(frame)
        strokes = breakdown_row(table, "오답 획: 펜이 틀림", "C2")
        steps = breakdown_row(table, "펜이 틀린 획이 있었던 단계", "C2")
        self.assertEqual(strokes["total"], 20)
        self.assertEqual(steps["total"], 1)
        self.assertEqual(strokes["participants_with_any"], 1)
        self.assertEqual(strokes["top1_share"], 1.0)
        self.assertEqual(strokes["median"], 0)
        self.assertEqual(strokes["max"], 20)
        # 오류가 하나도 없는 조건은 몫을 비운다 (0으로 나누지 않음)
        self.assertTrue(np.isnan(breakdown_row(table, "오답 획: 펜이 틀림", "C1")["top1_share"]))

    def test_spread_across_participants(self):
        """참가자별 값 [2, 4, 6, 0] → 합계 12, 낸 사람 3, 중앙값 3, 범위 0~6, 가장 많은 사람 몫 0.5."""
        frame = count_frame()
        for p, n in zip(PARTICIPANTS[:4], (2, 4, 6, 0)):
            if n:
                set_counts(frame, p, "C3", 1, n_gesture_unchanged=n)
        row = breakdown_row(sup.error_breakdown(frame), "제스처: 펜을 댔지만", "C3")
        self.assertEqual((row["total"], row["participants_with_any"], row["median"], row["min"], row["max"]),
                         (12, 3, 3, 0, 6))
        self.assertAlmostEqual(row["top1_share"], 0.5)
        self.assertEqual(row["n_participants"], 4)

    def test_rate_rows_match_h4(self):
        """H4 지표 줄은 stats.error_cells 의 참가자별 값과 같다 (같은 단계, 같은 분모)."""
        frame = count_frame()
        set_counts(frame, "P01", "C3", 0, n_wrong_size=3)
        set_counts(frame, "P02", "C3", 2, n_gesture_reverted=2)
        table = sup.error_breakdown(frame)
        row = breakdown_row(table, "H4 지표", "C3")
        cells = stats.error_cells(frame)
        expected = cells.loc[cells["condition"] == "C3", "errors_per_100"]
        self.assertAlmostEqual(row["median"], expected.median())
        self.assertAlmostEqual(row["max"], expected.max())       # 3 / 300 × 100 = 1.0
        self.assertAlmostEqual(row["max"], 1.0)
        self.assertEqual(row["participants_with_any"], 2)
        self.assertTrue(np.isnan(row["total"]))

    def test_not_reached_steps_are_left_out_like_h4(self):
        """지시가 나오지 않은 단계는 H4 처럼 뺀다. timeout 단계는 넣는다."""
        frame = count_frame()
        set_counts(frame, "P01", "C2", 0, n_wrong_size=5)
        set_counts(frame, "P02", "C2", 0, n_wrong_size=7)
        frame.loc[(frame["participant"] == "P01") & (frame["step_id"] == 0), "outcome"] = "not_reached"
        frame.loc[(frame["participant"] == "P02") & (frame["step_id"] == 0), "outcome"] = "timeout"
        row = breakdown_row(sup.error_breakdown(frame), "오답 획: 펜은 맞고", "C2")
        self.assertEqual(row["total"], 7)

    def test_by_step_type_adds_up(self):
        """단계 종류별 표의 합은 조건 전체 합계와 같다."""
        frame = count_frame()
        frame.loc[frame["step_id"] == 2, "step_type"] = "switch_size"
        set_counts(frame, "P01", "C3", 0, n_wrong_slot=4)
        set_counts(frame, "P03", "C3", 2, n_wrong_slot=1, n_gesture_unchanged=2)
        by_type = sup.errors_by_step_type(frame)
        c3 = by_type[by_type["condition"] == "C3"].set_index("step_type")
        self.assertEqual(c3.loc["size_only", "n_wrong_slot"], 4)
        self.assertEqual(c3.loc["switch_size", "n_wrong_slot"], 1)
        self.assertEqual(c3["step_wrong_slot"].sum(), 2)
        self.assertEqual(c3["n_steps"].sum(), 4 * 3)
        total = breakdown_row(sup.error_breakdown(frame), "오답 획: 펜이 틀림", "C3")["total"]
        self.assertEqual(c3["n_wrong_slot"].sum(), total)

    def test_by_step_type_splits_return_steps(self):
        """본문 복귀 단계는 같은 step_type 이어도 cue = return 으로 따로 센다 (지시 단계 분모를 따로 내려고)."""
        frame = count_frame()
        frame["task_type"] = "word"
        frame.loc[frame["step_id"] == 2, "task_type"] = "return"
        set_counts(frame, "P01", "C3", 0, n_wrong_slot=1)
        set_counts(frame, "P02", "C3", 2, n_wrong_slot=1)
        c3 = sup.errors_by_step_type(frame).query("condition == 'C3'").set_index("cue")
        self.assertEqual((c3.loc["cued", "n_steps"], c3.loc["return", "n_steps"]), (4 * 2, 4))
        self.assertEqual((c3.loc["cued", "step_wrong_slot"], c3.loc["return", "step_wrong_slot"]), (1, 1))

    def test_sample_totals_match_h4_components(self):
        """가짜 데이터 전체에서: 합계가 stats.h4 의 components 표와 같고, 펜 없는 되돌림 ⊂ 되돌림."""
        prepared = sup.load_prepared(SAMPLE)
        table = sup.error_breakdown(prepared)
        components = stats.h4(prepared)["components"]
        for label, column in (("오답 획 (전체)", "n_wrong_strokes"), ("제스처: 상태가 바뀐 뒤", "n_gesture_reverted"),
                              ("제스처: 펜을 댔지만", "n_gesture_unchanged")):
            for cond in ("C1", "C2", "C3"):
                self.assertEqual(breakdown_row(table, label, cond)["total"], components.loc[cond, column])
        steps = sup.error_steps(prepared)
        self.assertTrue((steps["n_penless_slot_change"] <= steps["n_gesture_reverted"]).all())
        self.assertTrue((steps["n_wrong_strokes"] == steps["n_wrong_slot"] + steps["n_wrong_size"]).all())


# ---------- #10 시작점 민감도 ----------

def start_frame(prim_c1, prim_c2, prim_c3, gap_ms) -> pd.DataFrame:
    """가짜 단계 표 (시작점용). prim_* 는 본래 지표 시간(ms), gap_ms 는 지시 → 시작점 간격(모든 칸 같음)."""
    rows = []
    for step_type in ("switch_size", "size_only"):
        for i, p in enumerate(PARTICIPANTS[:len(prim_c1)]):
            for cond, values in (("C1", prim_c1), ("C2", prim_c2), ("C3", prim_c3)):
                t_cue = 1000.0
                t_prev = t_cue + gap_ms
                rows.append({"participant": p, "condition": cond, "step_type": step_type, "task_type": "word",
                             "used_for_time": True, "log_t": float(np.log(values[i])),
                             "t_cue": t_cue, "t_prev_ink_end": t_prev,
                             "time_cue_to_correct": float(values[i]) + gap_ms})
    return pd.DataFrame(rows)


class StartPointTest(unittest.TestCase):
    def rows(self, table, measure_start, hypothesis="H1"):
        part = table[table["measure"].str.startswith(measure_start) & (table["hypothesis"] == hypothesis)]
        return part.set_index("contrast")

    def test_zero_gap_gives_the_same_ratios(self):
        """시작점이 지시와 같으면(간격 0) 두 지표의 비율이 같다."""
        rng = np.random.default_rng(6)
        c1 = rng.uniform(2000, 5000, 12)
        table = sup.start_point_sensitivity(start_frame(c1, c1 * 1.4, c1 * 1.1, 0.0))
        primary, cue = self.rows(table, "시간 비율: 본래"), self.rows(table, "시간 비율: 지시")
        for contrast in ("C2/C1", "C3/C1", "C3/C2"):
            self.assertAlmostEqual(primary.loc[contrast, "estimate"], cue.loc[contrast, "estimate"], places=10)
        self.assertAlmostEqual(self.rows(table, "지시 → 시작점").loc["C2−C1", "estimate"], 0)

    def test_added_writing_time_pulls_ratios_toward_one(self):
        """모든 조건에 같은 간격(본문 이어 쓰기)이 더해지면 비율이 1 쪽으로 줄어든다 (방향은 그대로)."""
        rng = np.random.default_rng(7)
        c1 = rng.uniform(2000, 5000, 12)
        table = sup.start_point_sensitivity(start_frame(c1, c1 * 1.4, c1 * 1.1, 10000.0))
        primary, cue = self.rows(table, "시간 비율: 본래"), self.rows(table, "시간 비율: 지시")
        self.assertAlmostEqual(primary.loc["C2/C1", "estimate"], 1.4, places=6)
        self.assertGreater(cue.loc["C2/C1", "estimate"], 1)
        self.assertLess(cue.loc["C2/C1", "estimate"], 1.4)

    def test_hidden_failed_attempt_shows_up_in_cue_measure(self):
        """C3 에서만 시작점이 2초 밀렸다면(실패한 시도가 빠짐), 지시 기준 C3/C1 이 본래 지표보다 커진다."""
        rng = np.random.default_rng(8)
        c1 = rng.uniform(2000, 5000, 12)
        frame = start_frame(c1, c1, c1, 0.0)
        c3 = frame["condition"] == "C3"
        frame.loc[c3, "t_prev_ink_end"] += 2000
        frame.loc[c3, "time_cue_to_correct"] += 2000
        table = sup.start_point_sensitivity(frame)
        self.assertAlmostEqual(self.rows(table, "시간 비율: 본래").loc["C3/C1", "estimate"], 1, places=6)
        self.assertGreater(self.rows(table, "시간 비율: 지시").loc["C3/C1", "estimate"], 1.3)
        self.assertAlmostEqual(self.rows(table, "지시 → 시작점").loc["C3−C1", "estimate"], 2.0)

    def test_steps_outside_the_main_analysis_are_ignored(self):
        """주 분석에서 뺀 단계(이상치 등)는 지시 기준에서도 뺀다: 그 단계 값을 아무리 바꿔도 결과가 같다."""
        rng = np.random.default_rng(9)
        c1 = rng.uniform(2000, 5000, 12)
        frame = start_frame(c1, c1 * 1.4, c1 * 1.1, 3000.0)
        extra = frame.iloc[[0]].assign(used_for_time=False, time_cue_to_correct=999999.0, t_prev_ink_end=999999.0)
        before = sup.start_point_sensitivity(frame)
        after = sup.start_point_sensitivity(pd.concat([frame, extra], ignore_index=True))
        pd.testing.assert_frame_equal(before, after)

    def test_missing_cue_time_stops_instead_of_using_fewer_steps(self):
        """주 분석 단계인데 지시 기준 시간이 없으면, 조용히 단계 수를 줄이지 않고 멈춘다."""
        frame = start_frame([3000] * 4, [3000] * 4, [3000] * 4, 0.0)
        frame.loc[0, "time_cue_to_correct"] = np.nan
        with self.assertRaises(ValueError):
            sup.start_point_sensitivity(frame)

    def test_runs_on_sample(self):
        table = sup.start_point_sensitivity(sup.load_prepared(SAMPLE))
        self.assertEqual(len(table), 2 * 9)
        self.assertEqual(table["hypothesis"].tolist(), ["H1"] * 9 + ["H2"] * 9)
        # 본래 지표 줄은 #7 표의 H1 세 쌍과 같은 값이다
        primary = table[table["measure"].str.startswith("시간 비율: 본래") & (table["hypothesis"] == "H1")]
        contrast = sup.contrast_intervals(sup.load_prepared(SAMPLE))
        np.testing.assert_allclose(primary["estimate"].to_numpy(),
                                   contrast[contrast["hypothesis"] == "H1"]["estimate"].to_numpy())


# ---------- #5 학습 ----------

ORDERS = ["C1-C2-C3", "C1-C3-C2", "C2-C1-C3", "C2-C3-C1", "C3-C1-C2", "C3-C2-C1"]


def learning_frame(n_participants: int = 12, c3_factor: float = 1.0) -> pd.DataFrame:
    """가짜 단계 표 (학습용). 참가자마다 역균형 순서로 세 조건, 조건마다 본과제 블록 5개, 블록마다 굵기만 단계 1개.

    블록 번호는 실제처럼 조건 사이에 연습 블록 자리를 비워 둔다 (예: 2~6, 8~12, 14~18).
    시간 = 3초 × (C3 면 c3_factor), 사람마다 조금씩 다르게.
    """
    rng = np.random.default_rng(10)
    rows = []
    for i, p in enumerate(PARTICIPANTS[:n_participants]):
        order = ORDERS[i % 6].split("-")
        person = np.exp(rng.normal(0, 0.1))
        for position, cond in enumerate(order, start=1):
            for k in range(5):
                block = 2 + (position - 1) * 6 + k
                t = 3000 * person * (c3_factor if cond == "C3" else 1.0)
                rows.append({"participant": p, "condition": cond, "order_index": position, "block": str(block),
                             "step_type": "size_only", "task_type": "word", "used_for_time": True,
                             "log_t": float(np.log(t))})
    return pd.DataFrame(rows)


class LearningTest(unittest.TestCase):
    def test_prompt_index_counts_blocks_within_condition(self):
        """블록 14~18 → 순번 1~5. 블록 번호가 문자열이어도 숫자 순서로 센다 ('10' 이 '9' 보다 뒤)."""
        frame = sup.with_prompt_index(learning_frame())
        p01 = frame[frame["participant"] == "P01"].sort_values("block_no")
        self.assertEqual(p01.groupby("condition")["prompt_index"].apply(list).tolist(), [[1, 2, 3, 4, 5]] * 3)
        third = p01[p01["order_index"] == 3]
        self.assertEqual(third["block_no"].tolist(), [14, 15, 16, 17, 18])
        self.assertEqual(third["prompt_index"].tolist(), [1, 2, 3, 4, 5])

    def test_excluded_prompt_stays_blank_and_later_prompts_keep_their_number(self):
        """2번째 제시문 단계가 모두 빠져도 3번째는 3번째다 (앞으로 당기지 않는다)."""
        frame = sup.with_prompt_index(learning_frame())
        second = frame["prompt_index"] == 2
        frame = learning_frame()
        frame.loc[second.to_numpy(), "used_for_time"] = False
        cells = sup.learning_cells(frame, "size_only", "prompt_index")
        self.assertEqual(sorted(cells["prompt_index"].unique()), [1, 3, 4, 5])
        table = sup.learning_table(frame)
        prompts = table[(table["hypothesis"] == "H2") & (table["view"] == "제시문 순번")]
        self.assertEqual(sorted(prompts["level"].unique()), [1, 3, 4, 5])

    def test_ratio_to_c1_is_paired_and_positions_have_four_people(self):
        """C3 가 모든 사람에게서 1.5배면 순번마다 C3/C1 = 1.5. 12명 역균형이면 위치마다 4명이고 비율은 비운다."""
        table = sup.learning_table(learning_frame(c3_factor=1.5))
        h2 = table[table["hypothesis"] == "H2"]
        prompts = h2[(h2["view"] == "제시문 순번") & (h2["condition"] == "C3")]
        np.testing.assert_allclose(prompts["ratio_to_C1"], 1.5)
        self.assertTrue((prompts["ratio_n"] == 12).all())
        positions = h2[h2["view"] == "조건 위치"]
        self.assertTrue((positions["n"] == 4).all())
        self.assertTrue(positions["ratio_to_C1"].isna().all())
        self.assertTrue(table[table["hypothesis"] == "H1"].empty)   # 가짜 데이터에 펜+굵기 단계가 없음

    def test_same_participants_as_the_hypothesis_test(self):
        """한 조건이라도 빠진 참가자는 검정(complete_cases)처럼 뺀다."""
        frame = learning_frame()
        frame = frame[~((frame["participant"] == "P12") & (frame["condition"] == "C2"))]
        cells = sup.learning_cells(frame, "size_only", "order_index")
        self.assertNotIn("P12", set(cells["participant"]))

    def test_figure_from_sample(self):
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            made = sup.fig_learning(sup.load_prepared(SAMPLE), Path(tmp))
            self.assertEqual([p.suffix for p in made], [".png", ".svg", ".csv"])
            self.assertTrue(all(p.exists() and p.stat().st_size > 0 for p in made))


# ---------- #6 (c)(d') 손 위치 ----------

EVENT_COLUMNS = ["session_id", "participant", "block", "condition", "phase", "step_id", "seq", "t_event", "event",
                 "source", "pointer_type", "pointer_id", "x", "y", "slot", "size", "rec_state"]


class EventLog:
    """가짜 원시 이벤트를 시각 순서대로 쌓는다 (seq 는 자동)."""

    def __init__(self, condition: str, block: int):
        self.condition, self.block, self.rows = condition, block, []

    def add(self, t, event, **fields):
        row = dict.fromkeys(EVENT_COLUMNS, pd.NA)
        row.update(session_id="P01-1", participant="P01", block=self.block, condition=self.condition, phase="main",
                   step_id=1, seq=len(self.rows) + 1, t_event=float(t), event=event, **fields)
        self.rows.append(row)
        return self

    def touch(self, t_down, t_up, pid, x):
        return self.add(t_down, "pointerdown", source="canvas", pointer_type="touch", pointer_id=pid, x=x, y=800.0) \
                   .add(t_up, "pointerup", source="canvas", pointer_type="touch", pointer_id=pid, x=x, y=800.0)

    def stroke(self, t, slot, size, pen_x=300.0):
        return self.add(t, "pointerdown", source="canvas", pointer_type="pen", pointer_id=1, x=pen_x, y=300.0) \
                   .add(t + 1, "ink_start", source="pen", slot=slot, size=size) \
                   .add(t + 30, "ink_end", source="pen", slot=slot, size=size) \
                   .add(t + 31, "pointerup", source="canvas", pointer_type="pen", pointer_id=1, x=pen_x, y=300.0)

    def frame(self) -> pd.DataFrame:
        # 터치 down/up 을 한꺼번에 넣었으므로 시각 순서로 다시 번호를 매긴다
        out = pd.DataFrame(self.rows).sort_values(["t_event", "seq"]).reset_index(drop=True)
        out["seq"] = np.arange(1, len(out) + 1)
        return out


def step_rows(target_slot=1, target_size=2.0, n_wrong_slot=0, t_first_correct=np.nan) -> pd.DataFrame:
    """가짜 단계 표: P01 의 C1·C2·C3 블록(1·2·3)마다 단계 하나. 이전 상태는 (1, 1.0), 지시는 t = 100."""
    rows = []
    for block, cond in ((1, "C1"), (2, "C2"), (3, "C3")):
        rows.append({"session_id": "P01-1", "participant": "P01", "block": block, "step_id": 1, "condition": cond,
                     "outcome": "completed", "step_type": "size_only", "task_type": "word", "used_for_time": True,
                     "t_cue": 100.0, "t_first_correct": t_first_correct, "t_end": 5000.0,
                     "prev_slot": 1, "prev_size": 1.0, "target_slot": target_slot, "target_size": target_size,
                     "n_wrong_slot": n_wrong_slot if cond == "C3" else 0, "n_wrong_size": 0,
                     "n_wrong_strokes": n_wrong_slot if cond == "C3" else 0, "n_pen_downs": 10,
                     "n_gesture_reverted": 0, "n_gesture_unchanged": 0, "n_penless_slot_change": 0})
    return pd.DataFrame(rows)


class HandPositionTest(unittest.TestCase):
    def test_contacts_split_by_side_of_the_pen(self):
        spans = [(0.0, 100.0, 50.0), (0.0, 100.0, 700.0), (0.0, np.inf, 120.0)]
        self.assertEqual(sup.contacts_at(spans, 50.0, 300.0), (2, 1))     # x 50·120 은 왼쪽, 700 은 오른쪽
        self.assertEqual(sup.contacts_at(spans, 150.0, 300.0), (1, 0))    # 앞의 둘은 뗐고, 하나는 아직 닿아 있음
        self.assertEqual(sup.contacts_at(spans, 50.0, np.nan), (0, 0))    # 펜 위치를 모르면 세지 않는다

    def test_prev_state_strokes_before_the_correct_one(self):
        """지시 뒤 ~ 정답 전 이전 상태 획만 센다. 왼손이 닿은 획은 B, 쓰는 손만 닿은 획은 A 에만 들어간다."""
        log = EventLog("C2", 2)
        log.touch(40, 60, 9, 50.0).stroke(50, 1, 1.0)            # 지시 전: 세지 않음
        log.touch(150, 400, 10, 50.0).stroke(200, 1, 1.0)        # 왼손 + 이전 상태 → A·B
        log.touch(500, 900, 11, 700.0).stroke(600, 1, 1.0)       # 쓰는 손만 + 이전 상태 → A
        log.stroke(800, 1, 1.5)                                  # 이전 상태도 정답도 아님 → 세지 않음 (오답 쪽)
        log.stroke(1000, 1, 2.0)                                 # 정답 첫 획 (t = 1001)
        log.touch(1050, 1200, 12, 50.0).stroke(1100, 1, 1.0)     # 정답 뒤: 세지 않음
        result = sup.hand_strokes(log.frame(), step_rows(t_first_correct=1001.0))
        row = result.iloc[0]
        self.assertEqual((row["n_prev_strokes"], row["n_prev_any_touch"], row["n_prev_left_touch"]), (2, 2, 1))

    def c3_log(self) -> pd.DataFrame:
        """C3: 왼손 둘 + 쓰는 손 하나로 슬롯 3 → 펜 대서 발동 → 슬롯 3 으로 씀. 이어서 쓰는 손만으로 슬롯 1 (펜 안 댐)."""
        log = EventLog("C3", 3)
        log.touch(100, 500, 20, 50.0).touch(100, 500, 21, 80.0).touch(100, 500, 22, 700.0)
        log.add(220, "slot_change", source="gesture", slot=3, size=1.0)
        log.add(220.1, "rec_state", source="gesture", slot=3, size=1.0, rec_state="ARMED")
        log.add(400, "pointerdown", source="canvas", pointer_type="pen", pointer_id=1, x=300.0, y=300.0)
        log.add(401, "activation", source="gesture", slot=3, size=1.0, rec_state="ARMED")
        log.add(401.1, "rec_state", source="gesture", slot=3, size=1.0, rec_state="TUNING")
        log.add(450, "pointerup", source="canvas", pointer_type="pen", pointer_id=1, x=300.0, y=300.0)
        log.add(900, "rec_state", source="gesture", slot=3, size=1.0, rec_state="IDLE")
        log.stroke(950, 3, 1.0)                                  # 슬롯 3 으로 씀 (목표가 2 면 펜 오답)
        log.touch(1000, 1300, 30, 700.0)
        log.add(1130, "slot_change", source="gesture", slot=1, size=1.0)
        log.add(1130.1, "rec_state", source="gesture", slot=1, size=1.0, rec_state="ARMED")
        log.add(1301, "rec_state", source="gesture", slot=1, size=1.0, rec_state="IDLE")
        return log.frame()

    def test_writing_hand_counted_as_a_finger(self):
        g = sup._contact_flags(sup.gesture_contacts(self.c3_log(), step_rows(target_slot=2, n_wrong_slot=1)))
        self.assertEqual(len(g), 2)
        first, second = g.iloc[0], g.iloc[1]
        self.assertEqual((first["n_left"], first["n_right"], first["slot"]), (2, 1, 3))
        self.assertEqual((first["left_and_right"], first["counted_right"], bool(first["activated"])), (1, 1, True))
        self.assertEqual((second["right_only"], second["counted_right"], bool(second["activated"])), (1, 1, False))
        self.assertFalse((g["kind"] == "unknown").any())

    def test_wrong_pen_traced_to_the_gesture_before_it(self):
        """목표 슬롯 2 인데 슬롯 3 으로 썼다 → 바로 앞 제스처가 슬롯 3 을 정했고, 그때 쓰는 손이 세어졌다."""
        events, steps = self.c3_log(), step_rows(target_slot=2, n_wrong_slot=1)
        g = sup._contact_flags(sup.gesture_contacts(events, steps))
        sources = sup.c3_wrong_pen_sources(events, steps, g)
        self.assertEqual(len(sources), 1)
        self.assertTrue(sources.iloc[0]["slot_matches"])
        self.assertTrue(sources.iloc[0]["counted_right"])
        self.assertFalse(sources.iloc[0]["left_only"])
        # 손가락 셋이 한꺼번에 닿았으므로 늦게 닿은 손가락은 없다
        self.assertFalse(sources.iloc[0]["late_before_pen"] or sources.iloc[0]["late_after_pen"])

    # ---------- #6 (d) 늦게 닿은 손가락 ----------

    def test_left_counts_between(self):
        """왼손 접촉: 0~500 (x 50), 300~500 (x 80), 600~700 (x 60). 오른쪽(x 700)은 세지 않는다."""
        spans = [(0.0, 500.0, 50.0), (300.0, 500.0, 80.0), (600.0, 700.0, 60.0), (350.0, 400.0, 700.0)]
        self.assertEqual(sup.left_counts_between(spans, 100.0, 400.0, 300.0), (2, 300.0))
        most, first = sup.left_counts_between(spans, 100.0, 250.0, 300.0)
        self.assertEqual(most, 1)
        self.assertTrue(np.isnan(first))
        # 하나가 떨어지고 다른 하나가 닿으면 새로 닿았어도 동시에 닿은 최대 수는 늘지 않는다
        self.assertEqual(sup.left_counts_between(spans, 550.0, 650.0, 300.0), (1, 600.0))
        self.assertEqual(sup.left_counts_between(spans, 100.0, 400.0, np.nan)[0], 0)

    @staticmethod
    def late_log(second_at: float, pen_at: float) -> pd.DataFrame:
        """C3: 왼손 하나로 슬롯 1 (ARMED t = 220.1). 둘째 왼손 손가락이 second_at 에 닿는다.
        펜은 pen_at 에 대서 발동하고 450 에 뗀다. 그 뒤 슬롯 1 로 씀 → 목표가 2 면 펜 오답."""
        log = EventLog("C3", 3)
        log.touch(100, 900, 20, 50.0).touch(second_at, 900, 21, 80.0)
        log.add(220, "slot_change", source="gesture", slot=1, size=1.0)
        log.add(220.1, "rec_state", source="gesture", slot=1, size=1.0, rec_state="ARMED")
        log.add(pen_at, "pointerdown", source="canvas", pointer_type="pen", pointer_id=1, x=300.0, y=300.0)
        log.add(pen_at + 1, "activation", source="gesture", slot=1, size=1.0, rec_state="ARMED")
        log.add(pen_at + 1.1, "rec_state", source="gesture", slot=1, size=1.0, rec_state="TUNING")
        log.add(450, "gesture_commit", source="gesture", slot=1, size=2.0)
        log.add(450, "pointerup", source="canvas", pointer_type="pen", pointer_id=1, x=300.0, y=300.0)
        log.add(900, "rec_state", source="gesture", slot=1, size=2.0, rec_state="IDLE")
        log.stroke(950, 1, 2.0)
        return log.frame()

    def late_result(self, second_at: float, pen_at: float) -> tuple[pd.Series, pd.Series]:
        events, steps = self.late_log(second_at, pen_at), step_rows(target_slot=2, n_wrong_slot=1)
        g = sup._contact_flags(sup.gesture_contacts(events, steps))
        self.assertEqual(len(g), 1)
        sources = sup.c3_wrong_pen_sources(events, steps, g)
        self.assertEqual(len(sources), 1)
        return g.iloc[0], sources.iloc[0]

    def test_finger_landing_after_the_count_before_the_pen(self):
        """둘째 손가락이 ARMED 뒤(300), 펜 전(400)에 닿음 → 인식기가 먼저 셈. 목표 2 = 결국 닿은 수."""
        gesture, source = self.late_result(second_at=300, pen_at=400)
        self.assertEqual((gesture["n_left"], gesture["n_left_max_pen"], gesture["slot"]), (1, 2, 1))
        self.assertEqual((gesture["late_before_pen"], gesture["late_after_pen"]), (1, 0))
        self.assertAlmostEqual(gesture["late_ms"], 300 - 220.1)
        self.assertTrue(source["left_only"] and source["late_before_pen"])
        self.assertEqual((source["wrong_slot"], source["target_slot"], source["n_left_max"]), (1, 2, 2))

    def test_finger_landing_after_the_pen(self):
        """펜(250)이 둘째 손가락(320)보다 먼저 내려옴, 펜을 떼기(450) 전 → 펜 뒤로 센다."""
        gesture, source = self.late_result(second_at=320, pen_at=250)
        self.assertEqual((gesture["n_left_max_pen"], gesture["n_left_max"]), (1, 2))
        self.assertEqual((gesture["late_before_pen"], gesture["late_after_pen"]), (0, 1))
        self.assertTrue(np.isnan(gesture["late_ms"]))
        self.assertTrue(source["late_after_pen"] and not source["late_before_pen"])

    def test_finger_added_after_the_pen_lifts_is_not_late(self):
        """펜을 뗀 뒤(500)에 더한 손가락은 틀린 펜을 고치려던 것일 수 있어서 세지 않는다."""
        gesture, source = self.late_result(second_at=500, pen_at=250)
        self.assertEqual((gesture["late_before_pen"], gesture["late_after_pen"]), (0, 0))
        self.assertFalse(source["late_before_pen"] or source["late_after_pen"])

    def test_runs_on_sample(self):
        events, prepared = sup.load_all(SAMPLE)
        strokes = sup.hand_stroke_breakdown(events, prepared)
        self.assertEqual(set(strokes["condition"]), {"C1", "C2", "C3"})
        summary, by_kind = sup.gesture_contact_breakdown(events, prepared)
        self.assertEqual(set(summary["condition"]), {"C2", "C3"})
        # 접촉 구성 셋(왼손만·둘 다·오른손만)은 전체 제스처를 넘을 수 없다
        totals = summary.pivot(index="condition", columns="measure", values="total")
        parts = totals[["왼손 접촉만", "왼손 + 오른손(쓰는 손) 접촉", "오른손 접촉만 (왼손 없음)"]].sum(axis=1)
        self.assertTrue((parts <= totals["제스처 (전체, 쉬기 포함)"]).all())


class HypothesisSummaryTest(unittest.TestCase):
    """#12 검정 요약표: stats.py 검정 값을 그대로 옮기는지, 민감도가 해당 가설에만 붙는지."""

    @classmethod
    def setUpClass(cls):
        _, cls.prepared, cls.questionnaire = sup.load_everything(SAMPLE)
        cls.table = sup.hypothesis_summary(cls.prepared, cls.questionnaire)

    def test_with_outliers_uses_every_timed_step(self):
        frame = pd.DataFrame({"time_ok": [True, True, False], "is_outlier": [False, True, False],
                              "used_for_time": [True, False, False]})
        self.assertEqual(sup.with_outliers(frame)["used_for_time"].tolist(), [True, True, False])

    def test_main_p_values_are_the_planned_tests(self):
        rows = self.table.set_index(["hypothesis", "test", "contrast"])
        h1 = stats.h1(self.prepared)
        self.assertAlmostEqual(rows.loc[("H1", "RM-ANOVA", "전체"), "p"], h1["anova"]["p_unc"].iloc[0])
        h4 = stats.h4(self.prepared)
        self.assertAlmostEqual(rows.loc[("H4", "Friedman", "전체"), "p"], h4["friedman"]["p_unc"].iloc[0])
        c13 = h4["pairs_np"].query("A == 'C1' and B == 'C3'")["p_corr"].iloc[0]
        self.assertAlmostEqual(rows.loc[("H4", "Wilcoxon", "C1–C3"), "p"], c13)

    def test_every_planned_test_is_listed(self):
        # 유의한 것만 고르지 않는다: 계획한 검정이 결과와 상관없이 모두 한 줄씩 있어야 한다
        counts = self.table.groupby("hypothesis").size().to_dict()
        self.assertEqual(counts["H1"], 8)   # ANOVA, Friedman, t 3쌍, Wilcoxon 3쌍
        self.assertEqual(counts["H2"], 8)   # ANOVA, Friedman, t 2쌍, TOST, Wilcoxon 3쌍
        self.assertEqual(counts["H3"], 2)
        self.assertEqual(counts["H4"], 4)
        if len(self.questionnaire):
            self.assertEqual(counts["H5"], 8)

    def test_time_sensitivities_only_on_time_rows(self):
        time_rows = self.table["metric"].isin(sup.TIME_METRICS)
        for column in ("p_with_outliers", "p_no_fallback"):
            self.assertTrue(self.table.loc[~time_rows, column].isna().all(), column)
            self.assertTrue(self.table.loc[time_rows, column].notna().all(), column)

    def test_consistent_compares_significance_and_stays_blank_without_checks(self):
        table = self.table
        checked = table[[f"p_{s}" for s in sup.SENSITIVITIES]].notna().any(axis=1)
        self.assertTrue(table.loc[~checked, "consistent"].isna().all())
        for _, row in table[checked].iterrows():
            others = [row[f"p_{s}"] for s in sup.SENSITIVITIES if pd.notna(row[f"p_{s}"])]
            expected = all((p < sup.ALPHA) == (row["p"] < sup.ALPHA) for p in others)
            self.assertEqual(bool(row["consistent"]), expected)

    def test_far_out_participants_are_found_per_metric(self):
        wide = pd.DataFrame({"C1": [0.1, 0.2, 0.3, 0.2, 0.25, 0.15],
                             "C2": [0.3, 0.4, 0.35, 12.0, 0.45, 0.5],
                             "C3": [0.5, 0.6, 0.55, 0.65, 0.7, 0.6]},
                            index=["P01", "P02", "P03", "P04", "P05", "P06"])
        self.assertEqual(sup.far_out_participants(wide), ["P04"])


if __name__ == "__main__":
    unittest.main()
