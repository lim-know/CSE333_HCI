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


if __name__ == "__main__":
    unittest.main()
