"""포스터(Notebook B안) Results 칸의 작은 그래프 4개 + 빨간 펜 손글씨 메모. 담당: 정원준.

12/3 제출한 포스터(Figma "A3 Poster — Notebook (B)")의 그래프를 이 스크립트로 만들었다.
figures.py 의 계산·그리기 함수를 그대로 쓰고 크기·글자·메모만 포스터에 맞게 바꾼다.
그래서 점·평균·신뢰구간 값은 figures.py, stats.py 의 검정과 같다.

사용법 (analysis 폴더에서):
    python poster_figs.py <데이터 폴더> [출력 폴더, 기본값 analysis/output/poster_figs]

- 크기: 포스터 그래프 칸(237×146 pt) 안의 225×100 pt 자리에 맞췄다.
- 메모 글꼴: Caveat (구글 글꼴, Figma 기본 제공). PC에 없으면 PNG 에서는 기본 글꼴로 바뀐다.
  SVG 는 글자를 글자로 남기므로(svg.fonttype=none) Figma 에 넣으면 Caveat 으로 보인다.
- 메모 위치(점에서 얼마나 떨어뜨릴지)는 12명 데이터를 보고 손으로 잡은 값이다.
  데이터가 바뀌면 메모가 점·선과 겹치지 않는지 눈으로 확인한다.
- 출력: poster_fig1~4 의 SVG(Figma 용)와 PNG(300 dpi). 참가자별 값이 들어가므로 커밋하지 않는다
  (analysis/output/ 은 .gitignore 에 있다). 값 표(CSV)가 필요하면 figures.py 결과를 쓴다.

그림 (포스터 Results 칸 순서):
    poster_fig1  H1 펜+굵기 단계 전환 시간. C2 에 고리 + "Tune alone: slowest", C3 에 "≈ toolbar!"
    poster_fig2  H2 굵기만 단계 전환 시간. "no reliable difference (p = .07)"
    poster_fig3  (a) 첫 시도 성공률 "as accurate"  (b) 펜 다운 100회당 오류, C3 에 고리 + "more slips"
    poster_fig4  (a) Raw NASA-TLX "most effort"  (b) 선호 순위 "n/12 ranked it last"
메모 문구는 12명 결과(docs/analysis-results.md)를 그대로 옮긴 것이다. 결과가 바뀌면 문구도 고친다.
"""
from __future__ import annotations

import sys
import warnings
from pathlib import Path

import matplotlib

matplotlib.use("Agg")   # 창 없이 파일로만 그린다
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib import transforms  # noqa: E402

import figures  # noqa: E402
import stats  # noqa: E402

RED = "#E65060"       # 빨간 펜 (포스터 여백선과 같은 색)
HAND = "Caveat"       # 손글씨 글꼴

# figures.py 의 설정을 포스터용으로 잠깐 바꾼다 (main 이 끝나면 되돌린다)
POSTER_SETTINGS = {
    "FIG_MM": (225 / 2.835, 100 / 2.835),   # 225×100 pt → mm (1 mm = 2.835 pt)
    "FONT_PT": 6.0,                          # 칸이 작아서 figures.py 의 7 pt 보다 한 단계 작게
    "TICKS": {"C1": "C1 slider", "C2": "C2 Tune", "C3": "C3 Count&Tune"},   # 한 줄로 짧게
}
SHORT_TICKS = {"C1": "C1", "C2": "C2", "C3": "C3"}   # 두 칸짜리 그림(fig3)은 칸이 좁아서 더 짧게


def loop(ax, x, y, w=0.17, h=0.11, seed=0):
    """데이터 점 (x, y) 둘레에 손으로 그린 듯한 고리. w·h 는 인치 단위 반지름.

    시작과 끝이 살짝 어긋나고(+0.6 rad 더 돎), 반지름이 조금씩 흔들리게 해서 펜으로 그린 느낌을 낸다.
    seed 를 고정해 매번 같은 모양이 나온다.
    """
    rng = np.random.default_rng(seed)
    t = np.linspace(0.15, 2 * np.pi + 0.6, 80)
    r = 1 + 0.06 * np.sin(3 * t + rng.uniform(0, 6)) + np.linspace(0, 0.12, t.size)
    px, py = w * r * np.cos(t), h * r * np.sin(t)
    # 인치 단위 모양을 데이터 좌표 (x, y) 에 붙인다 → 축 범위가 달라도 고리 크기는 같다
    tr = ax.figure.dpi_scale_trans + transforms.ScaledTranslation(x, y, ax.transData)
    ax.plot(px, py, transform=tr, color=RED, lw=0.9, solid_capstyle="round", clip_on=False, zorder=6)


def note(ax, text, xy, offset, rad=0.25, size=8.5, arrow=True, ha="left"):
    """빨간 손글씨 메모. xy = 가리킬 데이터 점, offset = 글자 위치(점에서 pt 단위), rad = 화살표 휘는 정도."""
    kw = dict(arrowprops=dict(arrowstyle="-|>", color=RED, lw=0.7, mutation_scale=5,
                              connectionstyle=f"arc3,rad={rad}", shrinkA=1, shrinkB=4)) if arrow else {}
    a = ax.annotate(text, xy=xy, xytext=offset, textcoords="offset points", fontfamily=HAND, fontsize=size,
                    color=RED, ha=ha, va="center", annotation_clip=False, zorder=7, **kw)
    a.set_in_layout(False)   # 메모 때문에 그래프 크기가 줄어들지 않게


def _save(fig, out: Path, name: str) -> list[Path]:
    paths = [out / f"{name}.svg", out / f"{name}.png"]
    fig.savefig(paths[0])
    fig.savefig(paths[1], dpi=300)
    plt.close(fig)
    return paths


def draw(prepared, questionnaire, out: Path) -> list[Path]:
    made: list[Path] = []

    # fig1 H1: 펜+굵기 단계
    wide = figures._wide(stats.cell_means(prepared, "switch_size"), "log_t")
    fig, (ax,) = figures._figure()
    figures._dot_panel(ax, wide, figures._seconds, "Switching time (s)", "lower = faster", "{:.1f} s")
    m = np.exp(wide.mean()) / 1000   # 조건별 기하평균(초) = 그림의 색 점 위치
    loop(ax, 1, m["C2"], seed=1)
    note(ax, "Tune alone: slowest", (1, m["C2"]), (-62, 22), rad=-0.3)
    note(ax, "≈ toolbar!", (2, m["C3"]), (-40, -20), rad=0.3)
    made += _save(fig, out, "poster_fig1")

    # fig2 H2: 굵기만 단계
    wide = figures._wide(stats.cell_means(prepared, "size_only"), "log_t")
    fig, (ax,) = figures._figure()
    figures._dot_panel(ax, wide, figures._seconds, "Switching time (s)", "lower = faster", "{:.1f} s")
    ax.text(0.5, 0.93, "no reliable difference (p = .07)", transform=ax.transAxes, ha="center", va="top",
            fontfamily=HAND, fontsize=8.5, color=RED, zorder=7)
    made += _save(fig, out, "poster_fig2")

    # fig3 H3 + H4 (두 칸이라 축 이름을 C1·C2·C3 로 짧게)
    figures.TICKS = SHORT_TICKS
    first = figures._wide(stats.first_attempt_cells(prepared), "first_correct")
    errors = figures._wide(stats.error_cells(prepared), "errors_per_100")
    fig, (a, b) = figures._figure(2)
    figures._dot_panel(a, first, lambda v: 100 * v, "First-try success (%)", "higher = better", "{:.0f}%",
                       ylim=(0, 105))
    figures._dot_panel(b, errors, lambda v: v, "Errors / 100 pen-downs", "lower = better", "{:.1f}")
    note(a, "as accurate", (2, 100 * first["C3"].mean()), (-58, -26), rad=0.3)
    em = errors.mean()
    loop(b, 2, em["C3"], w=0.13, h=0.09, seed=3)
    note(b, "more slips", (2, em["C3"]), (-46, 26), rad=-0.3)
    made += _save(fig, out, "poster_fig3")

    # fig4 H5: TLX + 선호 순위
    if questionnaire.empty:
        print("questionnaire.csv 가 없어 poster_fig4 는 건너뜀")
        return made
    tlx_cells, rank_cells = stats.questionnaire_cells(questionnaire)
    tlx = figures._wide(tlx_cells, "tlx_raw")
    rank, _ = stats.complete_cases(rank_cells, "preference_rank")
    fig, (a, b) = figures._figure(2)
    figures._dot_panel(a, tlx, lambda v: v, "Raw NASA-TLX", "lower = less load", "{:.0f}", ylim=(0, 100))
    figures._rank_panel(b, rank)
    b.set_xlabel("")
    note(a, "most effort", (2, tlx["C3"].mean()), (-44, 24), rad=-0.3)
    # C3 를 3위로 꼽은 사람 수. 순위 막대에서 C3 줄은 y = 0, 3위 구간 가운데를 화살표로 가리킨다
    last = int((rank[rank["condition"] == "C3"]["preference_rank"] == 3).sum())
    n = rank["participant"].nunique()
    b.annotate(f"{last}/{n} ranked it last", xy=(n - last / 2, 0), xytext=(-30, -16), textcoords="offset points",
               ha="center", va="top", fontfamily=HAND, fontsize=8.5, color=RED, annotation_clip=False,
               arrowprops=dict(arrowstyle="-|>", color=RED, lw=0.7, mutation_scale=5, shrinkB=6)).set_in_layout(False)
    made += _save(fig, out, "poster_fig4")
    return made


def main(root: str, out_dir: str | None = None) -> int:
    out = Path(out_dir) if out_dir else Path(__file__).resolve().parent / "output" / "poster_figs"
    out.mkdir(parents=True, exist_ok=True)
    loaded = figures.load_prepared(root)   # analyze.py·figures.py 와 같은 준비 과정 (점검 → 단계 표 → 제외)
    if loaded is None:
        return 1
    prepared, questionnaire = loaded

    saved = {name: getattr(figures, name) for name in POSTER_SETTINGS}
    try:
        for name, value in POSTER_SETTINGS.items():
            setattr(figures, name, value)
        figures._setup_style()
        plt.rcParams["svg.fonttype"] = "none"
        made = draw(prepared, questionnaire, out)
    finally:
        # 같은 프로세스에서 figures.py 를 다시 써도 포스터 설정이 남지 않게 되돌린다
        for name, value in saved.items():
            setattr(figures, name, value)
    print(f"참가자 {prepared['participant'].nunique()}명으로 포스터 그림 {len(made) // 2}개를 만듦 → {out}")
    return 0


if __name__ == "__main__":
    warnings.filterwarnings("ignore")   # 글꼴 없음(Caveat)·값이 모두 같은 칸 경고는 결과에 영향이 없다
    if len(sys.argv) not in (2, 3):
        sys.exit("사용법: python poster_figs.py <데이터 폴더> [출력 폴더]")
    sys.exit(main(sys.argv[1], sys.argv[2] if len(sys.argv) == 3 else None))
