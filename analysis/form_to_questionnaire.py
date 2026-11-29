"""구글 폼 설문 응답(CSV)을 분석용 questionnaire.csv 로 바꾼다.

폼은 tools/questionnaire-form.gs 로 만든다. 참가자는 조건이 끝날 때마다 한 번씩, 모두 세 번 낸다.
폼은 조건 이름을 묻지 않고 "방금 끝난 방법이 몇 번째인지"만 묻는다. 조건은 그 세션의 조건 순서로 찾는다:
1. 데이터 폴더의 sessions.csv 에 그 참가자의 condition_order 가 있으면 그것 (실제로 쓴 순서)
2. 없으면 참가자 번호로 배정표(validate_log.ORDERS)에서 찾는다

NASA-TLX 는 폼에서 0~10 으로 받으므로 10을 곱해 0~100 으로 맞춘다 (분석 계획 5장).
만족도 5문항은 0~10 그대로 둔다 (보조 기술통계). 선호 순위는 1~3 (1 = 가장 선호).
서술형 답은 숫자가 아니라서 comments.csv (participant, item, text) 로 따로 쓴다.

사용법:
    1. 구글 폼 → 응답 → 점 세 개 → "응답 다운로드(.csv)" (zip 이면 풀기)
    2. python form_to_questionnaire.py <응답.csv> [--data ../data/raw]
       → <데이터 폴더>/questionnaire.csv 와 comments.csv 를 새로 쓴다 (응답 CSV 전체로 매번 다시 만든다)

P00(테스트)는 뺀다. 같은 참가자·같은 순번이 두 번 있으면 나중 응답을 쓰고 주의를 띄운다.
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

import pandas as pd

from logdata import PREFERENCE_ITEM, QUESTIONNAIRE_COLUMNS, SATISFACTION_ITEMS, TLX_ITEMS
from validate_log import expected_order

# 폼 문항 제목 → 분석 항목 (questionnaire-form.gs 의 TLX 와 같은 순서·제목)
TLX_TITLES = dict(zip(["정신적 요구", "신체적 요구", "시간적 요구", "수행", "노력", "좌절감"], TLX_ITEMS))
TLX_SCALE = 10                          # 폼 0~10 → 0~100
# 11/29 강민진이 폼에서 "수행" 척도를 0 = 실패, 10 = 완벽으로 뒤집었다 (다른 문항처럼 왼쪽이 낮음).
# 원래 NASA-TLX 수행은 0 = 완벽이고 모든 문항이 "높을수록 부하"라서, 이 문항만 10 - 값 으로 되돌린다.
TLX_REVERSED = {"수행"}
SATISFACTION_TITLES = dict(zip([
    "이 조작 방식은 사용하기 쉬웠다.",
    "이 조작 방식은 배우기 쉬웠다.",
    "펜 설정을 바꾸는 동안 필기 흐름이 잘 유지되었다.",
    "원하는 펜 종류와 굵기를 정확하게 설정할 수 있었다.",
    "실제 필기에서도 이 조작 방식을 사용하고 싶다.",
], SATISFACTION_ITEMS))
# 서술형 (세 번째 응답에만 있음) → comments.csv 의 item
OPEN_TITLES = {
    "가장 사용하기 편했던 필기 방식과 그 이유": "most_comfortable",
    "가장 불편했던 필기 방식과 그 이유": "least_comfortable",
    "실험적인 부분에서 부족한 점이 있다면 적어주세요.": "experiment_feedback",
}
COMMENT_COLUMNS = ["participant", "item", "text"]
PARTICIPANT_TITLE = "참가자 번호"
# 11/29 강민진이 질문과 보기를 바꿨다 (원래 "방금 끝난 방법은 몇 번째인가요?" / "첫 번째"...).
ORDER_TITLE = "현재까지 몇 개의 실험을 수행하셨나요?"
# 보기는 띄어쓰기와 "(마지막)"을 지우고 비교한다 → 옛 보기("세 번째 (마지막)")도 읽힌다
ORDER_CHOICES = {"첫번째": 0, "두번째": 1, "세번째": 2}
PREFERENCE_TITLE = "선호 순위"
# 선호 순위 표의 행(방법 설명)에 들어 있는 말 → 조건
METHOD_KEYS = {"슬라이더": "C1", "손가락 굵기": "C2", "손가락 개수": "C3"}
RANKS = {"1위": 1, "2위": 2, "3위": 3}


def _order_key(value) -> str:
    """'세 번째 (마지막)' → '세번째'. 보기 문구가 조금 달라도 같은 순번으로 읽는다."""
    return re.sub(r"\s+", "", str(value).replace("(마지막)", ""))


def _preference_columns(columns: list[str]) -> dict[str, str]:
    """'선호 순위 [툴바 + 슬라이더 (...)]' 같은 열 → 조건."""
    out = {}
    for column in columns:
        match = re.fullmatch(rf"{PREFERENCE_TITLE} \[(.*)\]", column.strip())
        if not match:
            continue
        hits = [cond for key, cond in METHOD_KEYS.items() if key in match.group(1)]
        if len(hits) != 1:
            raise ValueError(f"선호 순위 열의 방법을 알 수 없음: {column}")
        out[column] = hits[0]
    return out


def session_orders(data_root: Path | None) -> dict[str, list[str]]:
    """sessions.csv 의 참가자별 실제 조건 순서. 없으면 빈 사전."""
    if data_root is None or not (data_root / "sessions.csv").exists():
        return {}
    sessions = pd.read_csv(data_root / "sessions.csv", dtype=str)
    return {row.participant.upper(): row.condition_order.split("-")
            for row in sessions.itertuples() if isinstance(row.condition_order, str)}


def convert(responses: pd.DataFrame, orders: dict[str, list[str]]
            ) -> tuple[pd.DataFrame, pd.DataFrame, list[str]]:
    """응답 표 → (questionnaire 긴 형식, 서술형 답, 주의 목록)."""
    warnings: list[str] = []
    comments: list[dict] = []
    required = [PARTICIPANT_TITLE, ORDER_TITLE, *TLX_TITLES, *SATISFACTION_TITLES]
    missing = [t for t in required if t not in responses.columns]
    if missing:
        raise ValueError(f"응답 CSV에 없는 열: {missing} (폼 문항 제목이 바뀌었으면 이 파일의 대응표를 고친다)")
    pref_columns = _preference_columns(list(responses.columns))

    rows = []
    seen: dict[tuple[str, int], int] = {}
    for index, r in responses.iterrows():
        participant = str(r[PARTICIPANT_TITLE]).strip().upper()
        if participant == "P00":
            continue
        position = ORDER_CHOICES.get(_order_key(r[ORDER_TITLE]))
        if position is None:
            warnings.append(f"{index + 2}행 {participant}: 순번 '{r[ORDER_TITLE]}'을 알 수 없음 → 뺌")
            continue
        order = orders.get(participant)
        if order is None:
            assigned = expected_order(participant)
            if assigned is None:
                warnings.append(f"{index + 2}행: 참가자 번호 '{participant}'를 알 수 없음 → 뺌")
                continue
            order = assigned[0].split("-")
            if orders:
                warnings.append(f"{participant}: sessions.csv에 없음 → 배정표 순서 {assigned[0]}로 봄")
        condition = order[position]
        key = (participant, position)
        if key in seen:
            warnings.append(f"{participant} {position + 1}번째 응답이 두 번 있음 → 나중 것({index + 2}행) 사용")
            rows = [row for row in rows if row["_key"] != key]
            comments = [c for c in comments if c["_key"] != key]
        seen[key] = index
        for title, item in TLX_TITLES.items():
            raw = float(r[title])
            if title in TLX_REVERSED:
                raw = 10 - raw
            rows.append({"participant": participant, "condition": condition, "item": item,
                         "value": raw * TLX_SCALE, "_key": key})
        for title, item in SATISFACTION_TITLES.items():
            rows.append({"participant": participant, "condition": condition, "item": item,
                         "value": float(r[title]), "_key": key})
        for title, item in OPEN_TITLES.items():
            text = r.get(title)
            if isinstance(text, str) and text.strip():
                comments.append({"participant": participant, "item": item, "text": text.strip(), "_key": key})
        ranks = {cond: RANKS.get(str(r[col]).strip()) for col, cond in pref_columns.items()}
        if position == 2:
            if sorted(v for v in ranks.values() if v is not None) != [1, 2, 3]:
                warnings.append(f"{participant}: 선호 순위가 1·2·3위로 하나씩이 아님 {ranks} → 순위 뺌")
            else:
                rows += [{"participant": participant, "condition": cond, "item": PREFERENCE_ITEM,
                          "value": float(rank), "_key": key} for cond, rank in ranks.items()]

    out = pd.DataFrame(rows, columns=[*QUESTIONNAIRE_COLUMNS, "_key"]).drop(columns="_key")
    for participant, group in out.groupby("participant"):
        got = set(group.loc[group["item"].isin(TLX_ITEMS), "condition"])
        if got != {"C1", "C2", "C3"}:
            warnings.append(f"{participant}: TLX가 있는 조건 {sorted(got)} (세 조건이 다 있어야 H5에 들어감)")
        if not (group["item"] == PREFERENCE_ITEM).any():
            warnings.append(f"{participant}: 선호 순위 없음")
    out = out.sort_values(["participant", "condition", "item"], ignore_index=True)
    notes = pd.DataFrame(comments, columns=[*COMMENT_COLUMNS, "_key"]).drop(columns="_key")
    return out, notes, warnings


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("responses", help="구글 폼에서 내려받은 응답 CSV")
    parser.add_argument("--data", default="../data/raw", help="데이터 폴더 (sessions.csv 를 읽고 questionnaire.csv 를 씀)")
    args = parser.parse_args(argv)

    root = Path(args.data)
    responses = pd.read_csv(args.responses, dtype=str, encoding="utf-8-sig")
    out, notes, warnings = convert(responses, session_orders(root))
    root.mkdir(parents=True, exist_ok=True)
    out.to_csv(root / "questionnaire.csv", index=False, lineterminator="\n")
    notes.to_csv(root / "comments.csv", index=False, lineterminator="\n")
    for message in warnings:
        print(f"[주의] {message}")
    print(f"questionnaire.csv: 참가자 {out['participant'].nunique()}명, {len(out)}행 → {root / 'questionnaire.csv'}")
    print(f"comments.csv: 서술형 답 {len(notes)}개 → {root / 'comments.csv'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
