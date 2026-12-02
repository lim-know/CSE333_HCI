"""포스터·보고서 그림 (분석 계획 8장). 담당: 정원준.

사용법:
    python figures.py <데이터 폴더> [출력 폴더, 기본값 analysis/output/figures]

analyze.py 와 같은 순서로 데이터를 준비한다: 로그 점검 → 단계 표 → 6장 제외·이상치 → 참가자 제외 규칙.
그림에 찍는 값은 stats.py 의 가설 검정과 같은 함수(cell_means, first_attempt_cells, error_cells,
questionnaire_cells)에서 나온다. 그래서 그림과 검정 결과가 어긋나지 않는다.

그림 (포스터 Results 칸 순서와 같다):
    fig1_h1_switch_time   펜+굵기 단계(switch_size)의 전환 시간 (H1)
    fig2_h2_size_time     굵기만 단계(size_only)의 전환 시간 (H2)
    fig3_errors           (a) 첫 시도 성공률 (H3 확인용)  (b) 펜 다운 100회당 오류 (H4)
    fig4_workload         (a) Raw NASA-TLX (H5)  (b) 선호 순위 분포 (H5)

그림마다 PNG(300 dpi, 인쇄용), SVG(Figma 에 넣을 때, 글자가 글자로 남음), 값 표 CSV 를 쓴다.
참가자별 값이 들어가므로 커밋하지 않는다 (analysis/output/ 은 .gitignore 에 있다).

표시 방식 (분석 계획 8장):
- 참가자 한 명 = 회색 점, 같은 사람의 세 조건을 선으로 잇는다 (반복측정이라 사람 안의 변화가 보이게).
- 조건 평균 = 색 점 + 95% 신뢰구간. 구간은 반복측정용 Cousineau–Morey 방식이다
  (참가자마다 자기 평균을 빼서 사람 간 차이를 없앤 뒤, k/(k-1) 보정. Morey, 2008).
  일반 신뢰구간보다 좁고, 조건끼리 비교하는 검정(대응 비교)과 맞는 구간이다.
- 시간은 로그에서 평균·구간을 구한 뒤 초로 되돌린다 (기하평균, 검정과 같은 척도).
- 색은 조건마다 고정 (C1 파랑, C2 주황, C3 청록). 색맹 구분 검사를 통과한 팔레트다.
  주황·청록은 흰 바탕 대비가 3:1 아래라서, 조건 이름을 축에 글자로 쓰고 값 표(CSV)를 같이 낸다.
"""
from __future__ import annotations

import sys
import warnings
from pathlib import Path

import matplotlib

matplotlib.use("Agg")   # 창 없이 파일로만 그린다
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib import font_manager  # noqa: E402
from scipy import stats as sps  # noqa: E402

import stats  # noqa: E402
from build_steps import build_steps  # noqa: E402
from logdata import load_dataset  # noqa: E402
from validate_log import validate  # noqa: E402

CONDITIONS = stats.CONDITION_ORDER
COLORS = {"C1": "#257de0", "C2": "#f47230", "C3": "#00b894"}
# 축에 쓰는 조건 이름 (포스터 USER STUDY 의 Conditions 와 같은 말)
TICKS = {"C1": "C1\nToolbar\n+ slider", "C2": "C2\nToolbar\n+ Tune", "C3": "C3\nCount\n& Tune"}
INK = "#191919"          # 본문 글자
INK_2 = "#666666"        # 보조 글자 (n, 방향 안내)
PERSON = "#b4b4b4"       # 참가자 점·선 (뒤로 물러나 보이게)
GRID = "#e6e6e6"
RANK_SHADES = ["#3a3a3a", "#8a8a8a", "#cdcdcd"]   # 1위·2위·3위 (순서라서 한 가지 색의 진하기로)

# 그림 크기 (mm). 포스터 Figma 의 그래프 칸이 가로로 넓어서 그 비율에 맞췄다. 칸이 바뀌면 여기만 고친다.
FIG_MM = (90, 55)
FONT_PT = 7.0            # A3 포스터에서 읽히는 최소 크기 근처. 줄이지 않는다
DPI = 300


def _setup_style() -> None:
    available = {f.name for f in font_manager.fontManager.ttflist}
    family = [name for name in ("Arial", "Helvetica", "DejaVu Sans") if name in available]
    plt.rcParams.update({
        "font.family": family or ["sans-serif"],
        "font.size": FONT_PT,
        "axes.edgecolor": GRID, "axes.labelcolor": INK, "axes.linewidth": 0.8,
        "xtick.color": INK, "ytick.color": INK_2, "xtick.labelsize": FONT_PT, "ytick.labelsize": FONT_PT - 0.5,
        "xtick.major.size": 0, "ytick.major.size": 0,
        "axes.spines.top": False, "axes.spines.right": False,
        "svg.fonttype": "none",     # SVG 안의 글자를 그림이 아닌 글자로 (Figma 에서 고칠 수 있게)
        "savefig.facecolor": "white",
    })


def _figure(ncols: int = 1):
    width, height = (v / 25.4 for v in FIG_MM)
    fig, axes = plt.subplots(1, ncols, figsize=(width, height), constrained_layout=True)
    return fig, (list(axes) if ncols > 1 else [axes])


def _save(fig, table: pd.DataFrame, out: Path, name: str) -> list[Path]:
    paths = [out / f"{name}.png", out / f"{name}.svg", out / f"{name}.csv"]
    fig.savefig(paths[0], dpi=DPI)
    fig.savefig(paths[1])
    plt.close(fig)
    table.round(4).to_csv(paths[2])
    return paths


# ---------- 계산 ----------

def within_ci(wide: pd.DataFrame, level: float = 0.95) -> tuple[pd.Series, pd.Series]:
    """조건별 평균과 반복측정 신뢰구간의 반폭 (Cousineau–Morey). wide: 행 = 참가자, 열 = 조건 (빈 칸 없음)."""
    n, k = wide.shape
    normalized = wide.sub(wide.mean(axis=1), axis=0) + wide.to_numpy().mean()
    sd = normalized.std(ddof=1) * np.sqrt(k / (k - 1))
    half = sps.t.ppf((1 + level) / 2, n - 1) * sd / np.sqrt(n) if n > 1 else sd * np.nan
    return wide.mean(), half


def _wide(cells: pd.DataFrame, dv: str) -> pd.DataFrame:
    """참가자 × 조건 표. 세 조건이 다 있는 참가자만 (검정의 complete_cases 와 같은 규칙)."""
    kept, _ = stats.complete_cases(cells, dv)
    return kept.pivot(index="participant", columns="condition", values=dv)[CONDITIONS]


# ---------- 그리기 ----------

def _dot_panel(ax, wide: pd.DataFrame, to_display, ylabel: str, hint: str, fmt: str,
               ylim: tuple[float | None, float | None] = (0, None)) -> pd.DataFrame:
    """참가자 점·선 + 조건 평균과 95% CI. 반환: 그린 값 표 (참가자 행 + mean·ci_low·ci_high 행)."""
    x = np.arange(len(CONDITIONS))
    shown = wide.apply(to_display)
    for _, row in shown.iterrows():
        ax.plot(x, row.to_numpy(), color=PERSON, lw=0.6, marker="o", ms=2.2, mew=0, zorder=1)

    mean, half = within_ci(wide)
    lo, mid, hi = to_display(mean - half), to_display(mean), to_display(mean + half)
    for i, c in enumerate(CONDITIONS):
        if np.isfinite(lo[c]) and np.isfinite(hi[c]):
            ax.plot([i, i], [lo[c], hi[c]], color=COLORS[c], lw=1.4, solid_capstyle="round", zorder=2)
        # 흰 테두리(2px 가량)로 참가자 선 위에서 떨어져 보이게
        ax.plot(i, mid[c], marker="o", ms=6.5, color=COLORS[c], mec="white", mew=1.2, zorder=3)
        ax.annotate(fmt.format(mid[c]), (i, mid[c]), xytext=(7, 0), textcoords="offset points",
                    va="center", ha="left", color=INK, fontsize=FONT_PT - 0.5, zorder=4,
                    bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none", alpha=0.85))   # 선 위에서도 읽히게

    ax.set_xticks(x, [TICKS[c] for c in CONDITIONS])
    ax.set_xlim(-0.5, len(CONDITIONS) - 0.3)
    # 위쪽 끝은 신뢰구간이 아니라 참가자 값에 맞춘다. 사람이 적으면 구간이 아주 길어서 점이 바닥에 눌리기 때문
    # (구간이 축 밖으로 나가면 잘린다. 12명이면 보통 데이터 범위 안에 든다)
    top = ylim[1] if ylim[1] is not None else 1.15 * float(np.nanmax([shown.to_numpy().max(), mid.max()]))
    ax.set_ylim(ylim[0], top)
    ax.set_ylabel(ylabel)
    ax.yaxis.grid(True, color=GRID, lw=0.6)
    ax.set_axisbelow(True)
    ax.text(0.0, 1.02, f"n = {len(wide)}  ·  {hint}", transform=ax.transAxes, ha="left", va="bottom",
            color=INK_2, fontsize=FONT_PT - 1)

    table = shown.copy()
    table.loc["mean"], table.loc["ci95_low"], table.loc["ci95_high"] = mid, lo, hi
    return table


def _seconds(log_ms):
    return np.exp(log_ms) / 1000


def fig_time(prepared: pd.DataFrame, step_type: str, out: Path, name: str) -> list[Path]:
    """H1(switch_size)·H2(size_only) 전환 시간. 검정과 같은 셀(참가자 × 조건 로그 평균)."""
    wide = _wide(stats.cell_means(prepared, step_type), "log_t")
    fig, (ax,) = _figure()
    table = _dot_panel(ax, wide, _seconds, "Switching time (s)", "geometric mean ± 95% CI, lower = faster",
                       "{:.1f} s")
    return _save(fig, table, out, name)


def fig_errors(prepared: pd.DataFrame, out: Path, name: str) -> list[Path]:
    """(a) 첫 시도 성공률 (H3 확인용 지표)  (b) 펜 다운 100회당 오답 획 + 의도치 않은 발동 (H4)."""
    first = _wide(stats.first_attempt_cells(prepared), "first_correct")
    errors = _wide(stats.error_cells(prepared), "errors_per_100")
    fig, (ax_a, ax_b) = _figure(2)
    a = _dot_panel(ax_a, first, lambda v: 100 * v, "First-attempt success (%)", "higher = better",
                   "{:.0f}%", ylim=(0, 105))
    b = _dot_panel(ax_b, errors, lambda v: v, "Errors per 100 pen-downs", "lower = better", "{:.1f}")
    table = pd.concat({"first_attempt_success_pct": a, "errors_per_100_pen_downs": b}, axis=1)
    return _save(fig, table, out, name)


def _rank_panel(ax, rank: pd.DataFrame) -> pd.DataFrame:
    """조건마다 1·2·3위를 받은 사람 수 (100% 누적 가로 막대). 맨 위가 C1."""
    counts = (rank.assign(preference_rank=rank["preference_rank"].astype(int))
              .pivot_table(index="condition", columns="preference_rank", values="participant", aggfunc="count")
              .reindex(index=CONDITIONS, columns=[1, 2, 3]).fillna(0).astype(int))
    n = counts.sum(axis=1).max()
    y = np.arange(len(CONDITIONS))[::-1]
    left = np.zeros(len(CONDITIONS))
    for r, shade in zip([1, 2, 3], RANK_SHADES):
        values = counts[r].to_numpy()
        ax.barh(y, values, left=left, height=0.62, color=shade, edgecolor="white", linewidth=1.0,
                label=["1st", "2nd", "3rd"][r - 1])
        for yi, v, start in zip(y, values, left):
            if v > 0:
                ax.text(start + v / 2, yi, str(v), ha="center", va="center", fontsize=FONT_PT - 0.5,
                        color="white" if r < 3 else INK)
        left += values
    # 조건 색 표시 (왼쪽 패널과 같은 색으로 같은 조건임을 잇는다)
    ax.scatter(np.full(len(y), -0.035 * n), y, s=14, c=[COLORS[c] for c in CONDITIONS], clip_on=False, zorder=3)
    ax.set_yticks(y, CONDITIONS)
    ax.tick_params(axis="y", pad=12)
    ax.set_xlim(0, n)
    ax.set_xticks([])
    ax.spines[["left", "bottom"]].set_visible(False)
    ax.legend(ncols=3, loc="lower left", bbox_to_anchor=(0, 1.0), frameon=False, fontsize=FONT_PT - 1,
              handlelength=1.0, handletextpad=0.4, columnspacing=0.8, borderaxespad=0.2)
    ax.set_xlabel("Preference ranking (participants)")
    counts.columns = ["rank1", "rank2", "rank3"]
    return counts


def fig_workload(questionnaire: pd.DataFrame, out: Path, name: str) -> list[Path]:
    """(a) Raw NASA-TLX 0~100 (H5)  (b) 선호 순위 분포 (H5)."""
    tlx_cells, rank_cells = stats.questionnaire_cells(questionnaire)
    tlx = _wide(tlx_cells, "tlx_raw")
    rank, _ = stats.complete_cases(rank_cells, "preference_rank")
    fig, (ax_a, ax_b) = _figure(2)
    a = _dot_panel(ax_a, tlx, lambda v: v, "Raw NASA-TLX (0–100)", "lower = less workload", "{:.0f}",
                   ylim=(0, 100))
    b = _rank_panel(ax_b, rank)
    table = pd.concat({"tlx_raw": a, "preference_rank_counts": b.T}, axis=1)
    return _save(fig, table, out, name)


# ---------- 실행 ----------

def load_prepared(root: str) -> tuple[pd.DataFrame, pd.DataFrame] | None:
    """analyze.py 와 같은 준비 과정. 로그 오류가 있으면 None."""
    data = load_dataset(root)
    errors, _ = validate(data)
    if errors:
        for message in errors:
            print(f"[오류] {message}")
        return None
    prepared = stats.prepare(build_steps(data.events, data.scripts, data.sessions))
    drop = stats.participants_to_drop(prepared)
    dropped = set(drop["participant"]) if len(drop) else set()
    if dropped:
        print(f"6장 규칙으로 뺀 참가자: {sorted(dropped)} (analyze.py 와 같음)")
    questionnaire = data.questionnaire[~data.questionnaire["participant"].isin(dropped)]
    return prepared[~prepared["participant"].isin(dropped)], questionnaire


def main(root: str, out_dir: str | None = None) -> int:
    out = Path(out_dir) if out_dir else Path(__file__).resolve().parent / "output" / "figures"
    out.mkdir(parents=True, exist_ok=True)
    loaded = load_prepared(root)
    if loaded is None:
        return 1
    prepared, questionnaire = loaded
    _setup_style()
    made = fig_time(prepared, "switch_size", out, "fig1_h1_switch_time")
    made += fig_time(prepared, "size_only", out, "fig2_h2_size_time")
    made += fig_errors(prepared, out, "fig3_errors")
    if questionnaire.empty:
        print("questionnaire.csv 가 없어 fig4(TLX·선호 순위)는 건너뜀")
    else:
        made += fig_workload(questionnaire, out, "fig4_workload")
    print(f"참가자 {prepared['participant'].nunique()}명으로 그림 {len(made) // 3}개를 만듦 → {out}")
    return 0


if __name__ == "__main__":
    warnings.filterwarnings("ignore", category=RuntimeWarning)   # analyze.py 와 같은 이유 (값이 모두 같은 칸)
    if len(sys.argv) not in (2, 3):
        sys.exit("사용법: python figures.py <데이터 폴더> [출력 폴더]")
    sys.exit(main(sys.argv[1], sys.argv[2] if len(sys.argv) == 3 else None))
