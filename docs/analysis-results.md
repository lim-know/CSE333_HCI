# 본실험 분석 정리 (12명) — 최종 리포트용

담당: 정원준. 기준: 12/7. 가설 검정 코드는 `main`과 같고(데이터 12/2 기준), 12/6에 다시 돌려 같은 값을 확인했다.

**진행 상태**
- 끝남: 분석 계획에 정한 검정(H1~H5)과 계획에 있던 보조 분석(순서 효과, 민감도, 시간 나누기). 12/2에 돌렸고, 포스터 숫자가 이것이다.
- 12/6 추가: 5장 7번(조건 차이의 신뢰구간)을 끝냈다. 코드는 `analysis/supplementary.py`이고, 숫자는 3장 H1~H3에 넣었다.
- 12/7 추가: 5장 6번 (a)(b)(c)(d')(오류 쪼개기, 손 위치), 10번(시작점 민감도), 5번(연습 효과)을 끝냈다. 같은 파일에 넣었고, 숫자는 3장 H1·H2·H4와 "보조 — 연습 효과"에 넣었다.
- 아직 안 함: 5장의 서술형 분석(9번). 임계값 민감도(8번)는 하지 않기로 했다(5장). 리포트용 Results 문장(6장은 초안)과 그림 배치도 아직이다.

- **방법과 그 이유**는 [분석 계획](analysis-plan.md)에 있다. 이 문서는 **결과, 리포트에 쓸 문장, 앞으로 할 분석, 자료 위치**를 모은 것이다.
- 최종 리포트 마감은 12/18(금)이다. 팀 논문은 참고문헌을 빼고 6쪽이며, 개인 보고서는 뒤에 붙인다.
- 이 저장소는 **공개**다. 그래서 참가자별 값, 서술형 원문, 드라이브·Figma 링크는 여기에 적지 않는다. 링크는 팀 카톡과 드라이브에서 찾는다.

조건 이름 (포스터와 같다)

| 조건 | 펜 고르기 | 굵기 바꾸기 |
|---|---|---|
| C1 | 툴바 | 툴바 슬라이더 |
| C2 | 툴바 | Tune (손가락 하나를 대고 펜을 드래그) |
| C3 | Count (손가락 1~3개 = 펜 슬롯) | Tune (같은 제스처로 이어서 펜 드래그) |

## 1. 한눈에 보기

| 가설 (제안서) | 결과 | 판정 |
|---|---|---|
| **H1** 펜+굵기 단계: C3가 C1·C2보다 빠르다 | C1 4.16 s, C2 5.65 s, C3 4.42 s. C2만 느리고, C1과 C3는 유의한 차이가 없다 | **일부 지지** (C3 < C2는 맞고, C3 < C1은 아님) |
| **H2** 굵기만 단계: C2 ≈ C3, 둘 다 C1보다 빠르다 | C1 3.07 s, C2 3.56 s, C3 4.22 s. 차이가 뚜렷하지 않고, 방향은 오히려 C1이 가장 빠르다. C2–C3 동등성도 보이지 못했다 | **지지 안 됨** |
| **H3** 첫 시도 굵기 오차: C3가 C1보다 나쁘지 않다 | 비열등성 성립 (p < .001). 첫 시도 성공률은 C1 96%, C2 88%, C3 90% | **지지** |
| **H4** 모드 오류: C3가 C1보다 많다 (예상한 비용) | 펜 다운 100회당 C1 0.13, C2 1.56, C3 0.78. C3 > C1 (Holm p = .018). C2 평균은 한 사람 때문에 높다(참가자 중앙값 0.05, 0.41, 0.65) | **지지** (예상한 대로 비용이 있다) |
| **H5** 작업 부하: C3가 낮고 더 선호된다 | Raw TLX C1 35, C2 37, C3 44 (p = .064). 선호 순위는 차이가 없고, 12명 중 7명이 C3를 꼴찌로 꼽았다 | **지지 안 됨** (방향은 반대) |
| 보조: 순서 효과 | 순서상 첫째 4.76 s → 둘째 3.94 s → 셋째 3.50 s (p = .005) | 학습 효과가 크다 |

한 줄 요약: **C3는 펜과 굵기를 같이 바꿀 때 Tune만 쓸 때(C2)보다 빠르고, 툴바(C1)와는 유의한 차이가 없다. 하지만 굵기만 바꿀 때는 이점이 없고, 모드 오류와 주관적 부하가 더 크다.**

**쓸 때 조심할 점:** "C3 ≈ C1"은 **차이를 찾지 못했다**는 뜻이지 같다는 뜻이 아니다. H1에는 동등성 검정을 계획하지 않았다. 95% 구간으로 보면 C3는 C1보다 4% 빠른 데서 18% 느린 데까지 걸쳐 있다(3장). 포스터에는 "≈ toolbar"라고 썼지만, 리포트 본문에는 "did not differ significantly"로 쓰고 구간을 같이 적는다.

## 2. 참가자·장비·데이터 (리포트 4·5절용)

| 항목 | 값 |
|---|---|
| 참가자 | 12명, 모두 오른손잡이, 모국어 한국어. 필기 언어는 한·영 섞어 씀 10명, 한국어만 2명 |
| 태블릿 필기 경험 | 중앙값 36개월 (0~120개월). 11명 응답, 1명 빈칸 |
| 나이·성별 | `participants.csv`에 없다. **리포트에 쓰려면 동의서·폼에서 확인해야 한다** (7장 할 일) |
| 실험일 | 11/29 2명, 11/30 7명, 12/1 2명, 12/2 1명 |
| 배정 | 조건 순서 6가지 × 2명으로 완전 역균형. 제시문 세트(A·B·C)도 돌려서, 조건마다 세트 A·B·C를 4명씩 받았다 |
| 장비 | Galaxy Book4 Pro 360 + S Pen 한 대. 화면 900 × 1440 CSS px, DPR 2 |
| 브라우저 | Chrome 158 10명, Edge 158 2명(P10·P11). 둘 다 Chromium 158 |
| 프로토타입 버전 | 12명 모두 build `exp-2026-11-29` (main 병합본). 단계 시간 제한 없음, 손바닥 거르기 꺼짐(`palm_px=0`) |
| Windows 펜 설정 | "펜을 사용하는 동안 터치 입력 무시" 꺼짐, 쓰는 손 오른쪽. 12/7 사후 확인 ([설정 화면과 정리](device-setup.md#본실험-장비-b의-펜-설정-127-사후-확인)) |
| 참가자 출신 | 팀원은 참가하지 않았고, 파일럿(팀원 포함) 데이터는 분석에 섞지 않았다. 다만 참가자는 **CSE333 수강생**이라 수업 중 우리 제안 발표에서 기법 구상을 들었을 수 있다. 분석 계획 2장의 기준("작동 방식을 미리 아는 사람은 넣지 않는다")과 어긋날 수 있으므로 리포트에 한계로 적는다. 프로토타입을 실험 전에 직접 써 본 사람은 없는지 진행자 확인이 필요하다 |
| 로그 점검 | 오류 0건. 주의 268건: 이벤트 시각(`t_event`) 역전 216, 연습 블록 단계표 없음 36(연습은 분석 안 함), pointercancel 14, 완료를 일찍 누른 블록 1, skipped 1 |
| 설문 | 12명 × 3조건. TLX 6문항(0~10을 ×10), 만족도 5문항(0~10), 선호 순위, 서술형 3문항 |

### 제외 (분석 계획 6장)

조건마다 본과제 단계는 296개다. 참가자 한 명이 조건 하나에서 25단계(세트 B는 24단계)를 하고, 세트 B를 받은 사람이 조건마다 4명이라 8 × 25 + 4 × 24 = 296이다.

| | C1 | C2 | C3 |
|---|---|---|---|
| 바꿀 게 없는 단계 (`no_change`) | 56 | 56 | 56 |
| 참가자가 일찍 완료 (`skipped`) | 0 | 1 | 0 |
| 지시가 나오지 않은 단계 (`not_reached`) | 0 | 2 | 0 |
| 이상치 (중앙값 ± 3 MAD) | 7 | 13 | 10 |
| 앞선 본문 획 없음 (포함, 민감도 분석) | 4 | 3 | 4 |
| **시간 분석에 쓴 단계** | **233** | **224** | **230** |

25% 규칙으로 빠진 참가자는 없고, 보충 모집도 없었다. 장비 문제로 뺄 블록도 없었다(`sessions.csv` notes가 12명 모두 비어 있음).

이상치를 판정하는 묶음은 참가자 × 조건 × 단계 종류 × 과제 종류(글씨·밑줄·동그라미·칠하기)다. 코드는 11/26부터 이렇게 했고, 분석 계획 6장의 문장만 12/6에 코드에 맞췄다. 리포트 방법 절에도 이 규칙대로 쓴다.

### 설문 보정 1건 (팀 확인 필요)

11/30 응답 2건에 참가자 번호가 P03으로 적혀 있었다. P03 응답 3건은 이미 순위까지 완결되어 있었다. 2건의 제출 간격(34분)이 P04 로그의 블록 1→18 시간(34.5분)과 맞아서 **P04 응답으로 보았다**. 분석용 사본에서 번호만 바꿨고 값은 그대로다. 구글 폼 원본은 그대로 두었다. 실험 진행자가 이 판단이 맞는지 확인해 주면 리포트에 한 줄로 적는다.

## 3. 가설별 결과 (숫자 전부)

시간은 참가자 × 조건마다 로그 평균을 낸 뒤 초로 되돌린 **기하평균**이다. 검정은 가설마다 조건 하나짜리 one-way다(분석 계획 1장).

### H1 — 펜 + 굵기 단계 (`switch_size`)

| | C1 | C2 | C3 |
|---|---|---|---|
| 기하평균 | 4.16 s | 5.65 s | 4.42 s |

- RM-ANOVA: F(2, 22) = 9.31, p = .001, η²G = .30. 구형성 검정 W = .66, p = .12로 구형성이 깨지지 않았다. GG 보정을 해도 p = .004다.
- 대응 t (Holm): C1–C2 p = .014 (g = 1.30), C2–C3 p = .029 (g = 1.03), C1–C3 p = .23 (g = 0.33)
- 확인용 Friedman: χ²(2) = 11.17, p = .004, W = .47. Wilcoxon(Holm) 결과도 같다: C1–C2 .015, C2–C3 .042, C1–C3 .30
- 민감도 분석(앞선 본문 획이 없는 단계를 뺌): F = 9.95, p < .001이고 결론이 같다
- 시간 비율과 95% 구간 (보조, Holm 보정 전, `supplementary.py`): C2/C1 = 1.36 [1.12, 1.64], C3/C1 = 1.06 [0.96, 1.18], C3/C2 = 0.78 [0.65, 0.94]. C3는 C2보다 22% 빨랐다. C1과 비교하면 4% 빠른 쪽에서 18% 느린 쪽까지 구간이 걸쳐 있어 "같다"고 말할 수 없다
- 시작점 민감도 (사후 분석, `supplementary.py`, 5장 10번): 지시가 뜬 때부터 재면 C2/C1 = 1.23 [0.99, 1.51], C3/C1 = 1.10 [0.91, 1.33], C3/C2 = 0.90 [0.79, 1.02]. 순서(C2가 가장 느리고 C3가 그 사이)는 같지만, 세 구간 모두 1을 포함한다.
  - 이 지표에는 지시 뒤에 본문을 이어 쓴 시간이 들어간다(기하평균 9.4~11.5 s, 본래 지표는 4.2~5.6 s). 모든 조건에 비슷한 시간이 더해지므로 비율이 1 쪽으로 줄어드는 것이 정상이다.
  - 그런데 C3/C1은 1.06에서 1.10으로 오히려 커졌다. 지시부터 시작점까지의 간격도 C2·C3가 C1보다 길었다(C2 − C1 = +1.6 s [−0.6, 3.7], C3 − C1 = +0.8 s [−0.7, 2.3]). 제스처 조건에서 시작점 앞에 빠진 시간(실패한 시도 등)이 있을 수 있다. 그렇다면 본래 지표는 C2·C3를 C1보다 조금 유리하게 잰다. 다만 간격은 대부분 본문을 쓴 시간이라 구간이 넓고, 이 차이만으로 실패한 시도라고 말할 수는 없다.
  - C2와 C3는 간격이 비슷했다(C3 − C2 = −0.8 s [−2.7, 1.2]). 그래서 Count의 효과를 보여 주는 C3/C2 비교는 이 문제의 영향을 덜 받는다.

### H2 — 굵기만 단계 (`size_only`)

| | C1 | C2 | C3 |
|---|---|---|---|
| 기하평균 | 3.07 s | 3.56 s | 4.22 s |

- RM-ANOVA: F(2, 22) = 3.09, p = .066, η²G = .18 (GG p = .078)
- 확인용 Friedman: χ²(2) = 6.00, p = .0498, W = .25. **모수와 비모수의 결론이 경계에서 갈린다.** 계획(1장 3번)대로 강한 결론을 내리지 않는다.
- 사후 비교는 Holm 보정 뒤 모두 n.s.: 계획한 두 비교 C1–C2 p = .15, C1–C3 p = .11. Wilcoxon도 모두 p ≥ .13
- C2–C3 동등성 TOST(시간 비율 0.80~1.25배, 즉 로그 차이 ±ln 1.25. "±25%"라고 쓰면 0.75~1.25로 읽힐 수 있어 비율로 적는다): p = .35로 **동등성을 보이지 못했다**. n = 12라 검정력이 낮다. "다르다"는 뜻은 아니다.
- 시간 비율과 구간 (보조, `supplementary.py`): C2/C3 = 0.84, 90% 구간 [0.66, 1.07]. TOST와 같은 구간이다. 아래쪽 끝이 0.80보다 작아서 동등성 범위를 벗어난다. 구간이 C2가 더 빠른 쪽으로 치우쳐 있다(C2가 C3보다 7% 넘게 느릴 가능성은 작다). 계획한 두 쌍의 95% 구간(Holm 보정 전): C2/C1 = 1.16 [0.94, 1.43], C3/C1 = 1.37 [0.99, 1.90]
- 민감도 분석(앞선 본문 획이 없는 단계를 뺌): 값이 위와 같다. 굵기만 단계에는 해당하는 단계가 없었다
- 방향이 예측과 반대다(C1이 가장 빠름). 4장의 시간 나누기를 보면, C1 슬라이더의 조작 시간이 아주 짧다.
- 시작점 민감도 (사후 분석): 지시가 뜬 때부터 재면 C2/C1 = 1.03 [0.85, 1.25], C3/C1 = 1.10 [0.87, 1.40], C3/C2 = 1.07 [0.89, 1.28]. 순서(C1이 가장 빠르고 C3가 가장 느림)는 같다. 굵기만 단계는 지시 뒤에 본문을 더 오래 이어 써서(지시 → 시작점 평균 22~24 s, 기하평균 15~17 s) 비율이 1에 가깝게 눌린다. 이 지표로는 비교하기 어렵다

### H3 — 첫 시도 굵기 오차 (`switch_size` + `size_only`)

| | C1 | C2 | C3 |
|---|---|---|---|
| 평균 \|log2(굵기/목표)\| | 0.034 | 0.136 | 0.051 |
| 첫 시도 성공률 | 96% | 88% | 90% |

- 비열등성(마진 log2 1.10 = 0.138, 단측 대응 t): t(11) = −5.10, p < .001 → **C3는 C1보다 허용 범위 이상 나쁘지 않다**
- 차이와 단측 95% 상한 (보조, `supplementary.py`): C3 − C1 = 0.017, 상한 0.059. 마진 0.138의 절반보다 작다. 굵기 배율로 바꾸면, C3의 첫 시도 오차가 C1보다 커 봐야 1.04배 정도다(마진은 1.10배). `stats.h3`의 출력 구간은 "C3 − 마진"으로 계산한 것이라 그대로 옮기면 안 되고, pingouin은 구간을 소수 둘째 자리로 반올림한다. 그래서 리포트 숫자는 `supplementary.py`의 값을 쓴다
- 첫 시도 성공률 Friedman: χ²(2) = 5.52, p = .063

### H4 — 모드 오류 (펜 다운 100회당 오답 획 + 되돌린 발동)

| | C1 | C2 | C3 |
|---|---|---|---|
| 100회당 평균 (SD) | 0.13 (0.17) | 1.56 (3.35) | 0.78 (0.83) |
| 오답 획 (합계) | 13 | 146 | 71 |
| 되돌린 발동 (H4에 씀) | 0 | 3 | 11 |
| 상태 그대로인 제스처 (따로 보고) | 0 | 40 | 35 |
| 펜 없는 슬롯 변경 | 0 | 0 | 3 |
| 필기 영역 펜 다운 | 10,661 | 11,036 | 10,951 |

- Friedman: χ²(2) = 6.05, p = .049, W = .25
- Wilcoxon (Holm): C1–C3 p = .018 (C3가 많음), C1–C2 p = .065, C2–C3 p = .97

**오류 쪼개기 (보조, 12/7, `supplementary.py`, 5장 6번 (a)(b))** — 기술통계만 내고 검정은 하지 않았다. 단계와 참가자는 H4와 같고, 합계도 위 표와 같다.

- **C2 평균(1.56)과 큰 SD는 한 사람 때문이다.** 참가자별 100회당 값의 중앙값은 C1 0.05, C2 0.41, C3 0.65이고, 범위는 C1 0~0.52, C2 0~12.0, C3 0~2.96이다. 한 번이라도 오류를 낸 사람은 6 / 10 / 9명이다. C2에서 가장 많이 낸 한 사람이 C2 오답 획의 58%, 펜이 틀린 획의 85%를 냈고, 100회당 값도 그 사람이 가장 높다. 그 사람을 빼면 C2 평균은 0.61이다(C3 0.78). 중앙값으로 보면 C2가 C3보다 낮다.
- **획 대신 단계로 세면 C2와 C3가 비슷하다.** 오답 획이 하나라도 있었던 단계는 C1 8 / 296, C2 25 / 294, C3 28 / 296이다. C2·C3 모두 C1의 약 3배다. 한 사람이 그런 단계를 가장 많이 낸 것은 C1 2개, C2 4개, C3 5개다. 단어 하나를 틀린 상태로 끝까지 쓰면 획이 여러 개 생기므로, 획 수는 실수 한 번을 여러 번 센다.

| | C1 | C2 | C3 |
|---|---|---|---|
| 펜이 틀린 오답 (획 / 단계 / 낸 사람) | 5 / 3 / 3 | 91 / 7 / 5 | 40 / 18 / 8 |
| 굵기만 틀린 오답 (획 / 단계 / 낸 사람) | 8 / 5 / 3 | 55 / 20 / 9 | 31 / 13 / 7 |
| 제스처: 바뀐 상태로 씀 (합계, 참가자 중앙값) | — | 224 (18) | 334 (27) |
| 제스처: 바뀐 뒤 되돌림 (합계 / 낸 사람) | — | 3 / 3 | 11 / 5 |
| 제스처: 펜을 댔지만 상태 그대로 (합계 / 낸 사람, 참가자 범위) | — | 40 / 12 (1~5) | 35 / 8 (0~19) |

- **무엇이 틀렸나:** C3는 펜이 틀린 경우가 많고(18단계, 8명), C2는 굵기만 틀린 경우가 많다(20단계, 9명).
- **C3에서 펜이 틀린 18단계 중 11단계는 굵기만 바꾸는 단계였다.** C3에서는 굵기만 바꿀 때도 지금 펜에 맞는 손가락 수를 대야 한다. 손가락 수가 틀리거나 다르게 인식되면 펜이 바뀐다. C2는 손가락 하나로 드래그하므로 굵기만 단계에서 펜이 바뀐 적이 없다(0단계). 이 11단계 중 4단계는 쓰는 손이 손가락으로 세어진 경우였고, 7단계는 왼손만 닿아 있었다(아래 "손 위치로 본 오류 원인"). 왼손만인 경우 사람이 잘못 댄 것인지 인식기가 잘못 센 것인지는 가릴 수 없다.
- **상태 그대로인 제스처**(펜을 댔지만 아무것도 바뀌지 않음, 펜 획 하나가 제스처로 먹혔을 수 있음)는 H4에 넣지 않았다(분석 계획 4.3). C2에서는 12명 모두 1~5번 있었고, 40건 중 29건이 펜만 바꾸는 단계에서 나왔다. C2는 펜을 툴바로 바꾸므로 그 단계에서는 제스처를 쓸 일이 없다. 의도하지 않은 발동이었을 수 있다. C3는 8명이고, 한 사람이 54%를 냈다. 35건 중 27건이 굵기만 단계였다.
- 펜 없이 슬롯이 바뀐 3건은 C3 되돌림 11건 안에 들어 있다(정의상 그렇다).
- 단계 종류별 합계는 `analysis/output/보조_오류_단계종류별.csv`에 있다.

**손 위치로 본 오류 원인 (보조, 12/7, `supplementary.py`, 5장 6번 (c)(d'))** — 기술통계만 냈다. 단계와 참가자는 H4와 같다.

손바닥 거르기를 쓰지 않았으므로(프로토타입 `palm_px=0`, Windows 설정도 꺼짐, 2장), 펜을 쥔 오른손(쓰는 손)이 화면에 닿아도 터치로 들어왔다. 인식기는 닿아 있는 접촉을 모두 손가락으로 센다. 접촉 크기는 모든 터치가 같은 값으로 기록돼 쓸 수 없어서, **위치로 손을 갈랐다: 펜 끝보다 왼쪽에 닿은 터치는 왼손(제스처 손가락), 오른쪽은 쓰는 손.** 데이터를 본 뒤 정한 규칙이라 사후 규칙이라고 밝힌다.

| 규칙 확인: 펜을 댈 때 닿아 있던 터치 | 펜 왼쪽 비율 |
|---|---|
| C1 (제스처가 없으니 모두 쓰는 손) | 1% |
| C2에서 인식된 제스처 | 91% |
| C3에서 인식된 제스처 | 75% |

C3에서 펜 오른쪽이던 터치는 C1의 쓰는 손 접촉과 같은 곳(펜보다 500 px 넘게 아래, 화면 가운데~오른쪽)에 있었다. 규칙이 틀린 게 아니라 실제로 쓰는 손이 닿아 있었다는 뜻이다. 다만 펜이 화면 왼쪽 끝에 있으면 왼손 손가락도 펜 오른쪽이 될 수 있다(드묾).

**(d') 제스처 때 쓰는 손 접촉** (손가락 수가 정해진 순간, C3는 슬롯이 정해진 순간 기준)

| | C2 | C3 |
|---|---|---|
| 제스처 (쉬기 포함) | 391 | 476 |
| 왼손 접촉만 | 348 | 351 |
| 왼손 + 쓰는 손 | 3 | 12 |
| 쓰는 손만 (왼손 없음) | 40 (10명) | 112 (10명, 한 사람이 54%) |
| 쓰는 손이 손가락 수에 들어감 (슬롯 = 왼손 + 쓰는 손 접촉 수) | — | **123 (26%, 11명, 한 사람이 51%)** |

- C3에서 쓰는 손이 손가락으로 세어진 제스처를 결과별로 보면: 되돌림 11건 중 **9건**, 상태 그대로 35건 중 23건, 쉬기 96건 중 47건, 정상 사용 334건 중 44건이다.
- C2에서는 쓰는 손만으로 시작된 제스처가 되돌림 3건 중 2건, 상태 그대로 40건 중 5건이었다. C2는 손가락 수로 펜을 고르지 않으므로 펜이 바뀌지는 않는다.
- **C3 펜 오답 18단계**는 모두, 첫 틀린 획 바로 앞의 제스처가 정한 슬롯으로 틀렸다. 그 제스처에서 쓰는 손이 손가락으로 세어진 경우가 **6단계(4명)**, 왼손만 닿아 있던 경우가 12단계다. 굵기만 단계의 펜 오답 11단계 중에서는 4단계가 쓰는 손, 7단계가 왼손만이다.

**(c) 실패한 시도 후보** (지시 뒤 ~ 정답 첫 획 전에 이전 상태로 그은 획 중, 펜을 댈 때 왼손이 닿아 있던 것. 왼손을 댔는데 제스처가 되지 않고 본문 획이 된 경우일 수 있다)

| | C1 | C2 | C3 |
|---|---|---|---|
| 지시 뒤 ~ 정답 전, 이전 상태로 그은 획 | 10,303 | 10,198 | 10,105 |
| 그중 왼손이 닿아 있던 획 | 5 (1명) | 39 (10명) | 28 (7명) |
| 그런 획이 있었던 단계 | 1 | 28 | 21 |
| **H1·H2 시간 분석 단계 중 그런 단계** | 1 / 150 | **19 / 146 (13%)** | **11 / 149 (7%)** |
| 참고: 위치를 보지 않고 손이 닿아 있던 획 | 360 | 46 | 55 |

- C1은 제스처가 없으므로 기준선이다(1단계).
- **#10과 연결:** 시작점 앞에서 빠졌을 수 있는 실패한 시도는 C2 시간 분석 단계의 13%, C3의 7%에 있었다. C2가 더 많다. 그래서 본래 지표는 C2를 C3보다 더 유리하게 잰다. 즉 "C3가 C2보다 빠르다"(H1)는 이 문제 때문에 생긴 결과가 아니고, 오히려 작게 잡힌 쪽이다. C1과 비교하면 C2·C3 모두 조금 유리하게 잡힌다. #10에서 지시 → 시작점 간격이 C2(+1.6 s)에서 C3(+0.8 s)보다 길었던 것과도 맞는다.
- 위치를 보지 않은 집계(마지막 줄)는 조건끼리 비교하지 않는다. C2·C3에서는 쓰는 손이 닿은 채 펜을 대면 인식기가 제스처로 받아 획이 생기지 않으므로(위 표의 "쓰는 손만" 제스처), 그런 획이 C1에만 많이 남는다.

**해석:**
- C3 오류의 일부는 Count라는 방식보다 **손바닥을 거르지 않은 구현** 때문이다. H4에 넣은 C3 되돌림 11건 중 9건, 펜 오답 18단계 중 6단계가 그렇다. 펜 끝 오른쪽 아래의 접촉을 무시하는 손바닥 거르기를 넣으면 줄일 수 있다.
- 나머지 펜 오답 12단계는 왼손만으로 슬롯이 틀렸다. 사람이 손가락 수를 잘못 댄 것인지, 인식기가 왼손 손가락을 잘못 센 것인지는 가릴 수 없다.
- 쓰는 손 접촉은 사람마다 크게 다르다(한 사람이 절반). 손을 놓는 자세 차이로 보인다.
- 표는 `analysis/output/보조_손위치_*.csv` 세 개에 있다.

### H5 — 작업 부하와 선호

| | C1 | C2 | C3 |
|---|---|---|---|
| Raw TLX (0~100) | 35.4 | 37.1 | 44.4 |
| 평균 순위 (1 = 가장 좋음) | 1.92 | 1.75 | 2.33 |
| 1위 / 2위 / 3위 인원 | 2 / 9 / 1 | 7 / 1 / 4 | 3 / 2 / 7 |

- TLX Friedman: χ²(2) = 5.49, p = .064, W = .23. Wilcoxon(Holm)으로 C1–C3 p = .08, C2–C3 p = .08, C1–C2 p = .58
- 순위 Friedman: χ²(2) = 2.17, p = .34
- 1위를 가장 많이 받은 건 C2(7명)이고, C3는 7명이 꼴찌로 꼽았다. 다만 C3를 1위로 꼽은 사람도 3명 있다.

TLX 문항별 평균 (높을수록 부하. 수행 문항은 폼의 방향을 뒤집어 맞춤)

| 문항 | C1 | C2 | C3 |
|---|---|---|---|
| 정신적 요구 | 20.8 | 24.2 | **49.2** |
| 신체적 요구 | 50.0 | 41.7 | 40.0 |
| 시간 압박 | 50.0 | 38.3 | 45.0 |
| 수행 (실패감) | 13.3 | 22.5 | 29.2 |
| 노력 | 48.3 | 54.2 | 59.2 |
| 좌절 | 30.0 | 41.7 | 44.2 |

C3의 부하는 주로 **정신적 요구**에서 온다(C1의 두 배 이상). 신체적 요구는 오히려 가장 낮다.

만족도 5문항 (0~10, 높을수록 좋음, 검정하지 않음)

| 문항 | C1 | C2 | C3 |
|---|---|---|---|
| 쉬움 | 8.0 | 7.3 | 5.9 |
| 배우기 쉬움 | 9.1 | 8.3 | 7.5 |
| 필기 흐름 유지 | 7.5 | 6.2 | 5.0 |
| 원하는 대로 정확히 설정 | 7.8 | 8.1 | 6.8 |
| 다시 쓸 의향 | 7.2 | 6.7 | 5.4 |

다섯 문항 모두 C3가 가장 낮다. 특히 "필기 흐름 유지"가 5.0인데, 이 기법이 내세운 장점과 반대 방향이라 Discussion에서 다뤄야 한다.

### 보조 — 순서 효과

조건과 상관없이 몇 번째로 했는지(표시 단계 전체, 기하평균): 첫째 4.76 s → 둘째 3.94 s → 셋째 3.50 s. F(2, 22) = 6.87, p = .005, η²G = .30.

역균형 덕분에 조건 비교에서는 상쇄된다. 하지만 학습 효과가 크다는 뜻이다. **새 기법(C3)이 연습 부족의 손해를 더 봤을 수 있다**는 대안 설명으로 Discussion에 쓴다.

### 보조 — 연습 효과: 같은 제시문에서 본 C1 대비 비율 (12/7, `supplementary.py`, 5장 5번)

**이 분석은 학습 곡선이 아니다.** 제시문 순번마다 들어 있는 과제가 달라서(아래 "그래프가 끊기는 이유"), 순번에 따라 시간이 오르내리는 것은 연습 때문인지 그 제시문의 과제 때문인지 가릴 수 없다. 그래서 선의 기울기는 해석하지 않는다. 대신 **같은 순번 안에서 조건끼리 비교한 비율**을 본다. 같은 순번이면 세 조건의 과제 구성이 같고, 제시문 세트도 조건에 고르게 배정되어 있어서 이 비교는 공정하다.

**비율 읽는 법**

- C3/C1 = 같은 사람이, 같은 순번의 제시문에서, C3로 걸린 시간 ÷ C1로 걸린 시간이다. 참가자마다 로그 시간 차이를 구해 평균한 뒤 되돌린 값이다(사람별 비율의 기하평균). 그 순번에 두 조건 값이 다 있는 사람만 쓴다.
- 1이면 두 조건이 같다. 1.12면 C3가 12% 더 걸렸고, 0.90이면 10% 덜 걸렸다.
- 질문은 "C3가 연습하면 C1을 따라잡나"이다. 따라잡는다면 뒤 순번으로 갈수록 C3/C1이 1에 가까워져야 한다.
- 검정은 하지 않았다. 단계와 참가자는 H1·H2 검정과 같다. 값은 `보조_학습.csv`에 있다.

| | 순번 | C2/C1 | C3/C1 |
|---|---|---|---|
| H1 펜+굵기 | 2 · 3 · 4번째 | 1.31 · 1.47 · 1.34 | 1.03 · 1.07 · 1.12 |
| H2 굵기만 | 1 · 2 · 4 · 5번째 | 1.12 · 1.00 · 1.28 · 1.15 | 1.21 · 1.39 · 1.79 · 1.35 |

- **C3/C1이 뒤 순번에서 1에 가까워지지 않았다.** 짧은 세션 안에서 C3가 C1을 따라잡는 모습은 없다.
- H2 2번째 제시문은 굵기만 단계가 동그라미 과제 하나뿐이다. 모두 완료됐지만 이상치로 빠진 것이 많아서(C1 3, C2 6, C3 2명) 비율을 낸 사람이 C2 4명, C3 8명뿐이다.

**세션 안 조건 위치 (위치마다 4명, 다른 사람)**

위치가 다르면 사람이 달라서 같은 사람끼리의 비율은 낼 수 없다. 기하평균만 적는다.

| 기하평균 (s) | 첫째 | 둘째 | 셋째 |
|---|---|---|---|
| H1 C1 | 4.28 | 4.76 | 3.54 |
| H1 C2 | 6.75 | 5.20 | 5.13 |
| H1 C3 | 4.99 | 4.08 | 4.26 |
| H2 C1 | 3.36 | 3.61 | 2.40 |
| H2 C2 | 4.31 | 3.11 | 3.37 |
| H2 C3 | 6.04 | 3.72 | 3.34 |

- 대체로 나중에 한 조건이 빨랐다(3장 "보조 — 순서 효과"와 같은 방향).
- 가장 크게 달라진 칸은 **굵기만 단계의 C3**다. 첫째로 했을 때 6.04 s, 셋째로 했을 때 3.34 s였다. C3를 셋째로 한 사람은 앞에서 C2를 해 봤으므로, C2에서 익힌 Tune을 가져왔을 수 있다(전이).
- 그래도 셋째 위치에서는 C1(2.40 s)이 가장 빨랐다. 4명씩이고 사람이 달라서 이 표로 결론을 내리지는 않는다.

**리포트에 쓸 해석:** 짧은 세션 안에서 C3가 C1을 따라잡는다는 증거는 없다. 조건 순서에 따른 이득은 C3(특히 굵기만)에서 컸을 수 있지만, 칸마다 4명이라 확인할 수 없다. 그래서 "연습 부족" 설명은 배제할 수도 확인할 수도 없다. 더 긴 연습이 필요하다는 한계와 향후 과제로 쓴다. "학습 곡선(learning curve)"이라는 말은 쓰지 않는다.

**그림** — 참가자 번호 없이 점과 선만 있어서 저장소에 올렸다(`docs/figures/fig5_learning.png`, 원본은 `analysis/output/figures/`). 리포트에 넣는다면 그림 설명에 "선의 기울기가 아니라 같은 순번 안의 조건 차이를 본다"를 꼭 적는다.

![위 H1(펜+굵기), 아래 H2(굵기만). 왼쪽 세 칸은 조건 안 제시문 순번, 오른쪽은 세션 안 조건 위치](figures/fig5_learning.png)

**그래프가 끊기는 이유:** 빠진 데이터가 아니라 제시문 설계 때문이다. 세 세트(A·B·C)는 같은 순번에 같은 구성의 단계가 들어 있다.

| 순번 | 단계 구성 (본문 복귀 제외) | H1 | H2 |
|---|---|---|---|
| 1번째 | 굵기만 3개 (글씨·동그라미·밑줄) | 없음 | 있음 |
| 2번째 | 펜+굵기 2개 (글씨·칠하기), 굵기만 1개 (동그라미) | 있음 | 있음 |
| 3번째 | 펜+굵기 2개 (글씨·밑줄), 펜만 1개 (칠하기) | 있음 | **없음** |
| 4번째 | 굵기만 1개 (글씨), 펜+굵기 1개 (밑줄), 펜만 1개 (칠하기) | 있음 | 있음 |
| 5번째 | 굵기만 3개 (글씨·밑줄·동그라미) | 없음 | 있음 |

- 그래서 H1 선은 2~4번째에만 있고, H2 선은 3번째에서 끊긴다. 그림에서는 이 칸을 회색 바탕으로 칠했다.
- 회색 선 하나가 따로 끊긴 곳은 그 사람의 그 제시문 단계가 이상치로 빠진 경우다.
- 그림 설명 문장 (영어 초안): *Pen-and-size steps occurred only in prompts 2–4 and size-only steps only in prompts 1, 2, 4, and 5 (the same layout in every passage set; shaded). Because the task mix also differs between prompts, the lines are not learning curves; compare conditions within a prompt.*

## 4. 시간 나누기 (보조, 단계 중앙값 ms)

전환 시간 = 반응(마지막 본문 획 끝 → 첫 조작) + 조작(첫 → 마지막 조작) + 획 시작(마지막 조작 → 정답 획). 단계 단위의 중앙값이라 검정은 하지 않는다.

| 단계 | 과제 | 조건 | 반응 | 조작 | 획 시작 | 전체 |
|---|---|---|---|---|---|---|
| 펜+굵기 | 글씨 표시 | C1 | 1357 | 928 | 984 | 3587 |
| | | C2 | 997 | **2339** | 870 | 5738 |
| | | C3 | 989 | 1562 | 959 | 3778 |
| 굵기만 | 글씨 표시 | C1 | 1014 | **311** | 905 | 2428 |
| | | C2 | 1004 | 1345 | 796 | 3411 |
| | | C3 | 901 | 1403 | 977 | 3311 |

- C2가 H1에서 느린 이유는 **조작** 시간이다. 툴바로 펜을 고른 뒤 Tune을 따로 해서 두 번 조작한다.
- H2에서 C1이 빠른 이유도 **조작** 시간이다(311 ms). 서술형 응답에 "슬라이더를 끌지 않고 원하는 지점을 바로 눌렀다"는 말이 있어서, 이 행동이 원인일 수 있다. Tune(드래그)은 조작에 1.3~1.4초가 든다.
- 나머지 과제(밑줄·동그라미·칠하기)와 `switch_only`·`return` 단계 값은 `analysis/output`의 보조 출력에 있다.

## 5. 앞으로 할 분석 (최종 리포트용)

우선순위 순이다. 1~4는 리포트 본문에 꼭 필요하고, 5~9는 피드백(Correctness·Discussibility)을 보강하는 데 쓴다. **9번(서술형)만 코드 없이 시트로 할 수 있다.**

| # | 분석 | 왜 | 방법 | 결과물 | 담당 |
|---|---|---|---|---|---|
| 1 | 5절 Results 본문 | 리포트 핵심 | 3장 숫자를 6장 영어 문장으로 | 본문 + 표 1개 (제외 표, 2장) | 정원준 |
| 2 | 리포트용 그림 | 포스터 그림은 손글씨 메모가 있어 논문에 맞지 않는다 | `figures.py` (90 × 55 mm, 7 pt, 반복측정 95% CI) | fig1~4. 6쪽에 다 들어가지 않으면 fig1·fig3을 우선 | 정원준 |
| 3 | 참가자 정보 채우기 | 재현성 (Correctness) | 나이·성별은 동의서·폼에 있는지 확인. 없으면 "수집 안 함"으로 적는다 | 4절 한 문단 | 진행자 확인 필요 |
| 4 | 설문 보정(P04) 확인 | 데이터 처리 투명성 | 실험 진행 기록과 대조 | 한 줄 | 진행자 확인 필요 |
| 11 | Windows 터치·손바닥 설정 확인 (12/7 추가) | 한계를 정확히 쓰려고. 장비 체크리스트에 이 항목이 없었다 | **12/7 확인함.** 진행자가 장비 B 설정 화면을 확인했다: "펜을 사용하는 동안 터치 입력 무시"는 꺼져 있었고, 실험 전에 따로 바꾸지 않았다. 화면과 다른 펜 설정은 [장비 세팅 문서](device-setup.md#본실험-장비-b의-펜-설정-127-사후-확인)에 정리했다. 로그와도 맞는다(펜이 닿아 있는 동안 터치 전달, 제스처 675번 작동). 기기 자체의 손바닥 거르기는 로그로 알 수 없다(접촉 크기가 모두 50) | 한 줄 | 정원준 |
| 5 | C3 연습 효과 | 대안 설명: 연습 부족인가 기법 문제인가 (Discussibility) | **12/7 완료** (`supplementary.py`, 숫자는 3장 "보조 — 연습 효과", 그림 `fig5_learning`). 학습 곡선이 아니라 같은 순번 안의 C1 대비 비율로 본다(제시문마다 과제 구성이 달라서). 조건 안 제시문 1~5번째별 전환 시간, 조건마다 순서 위치(첫째·셋째)별 시간. **기술통계와 그림만** (two-way 안 씀) | 그림 1개 또는 문장 | 정원준 |
| 6 | 오류 원인 쪼개기 | H4 해석: 사람 실수인가 인식기 문제인가 | **모두 12/7 완료** (`supplementary.py`, 숫자는 3장 H4). (c)는 터치 위치로 왼손·쓰는 손을 갈라서 했고, (d)는 같은 방법의 (d')(제스처 때 쓰는 손이 손가락으로 세어졌나)로 바꿨다. (12/6 고침) 사람·인식기로 나누지 않고, 로그로 보이는 사건 종류로 나눈다. (a) 오답 획을 펜이 틀린 것과 굵기만 틀린 것으로 (b) 제스처: 되돌림 / 상태 그대로 / 펜 없는 슬롯 변경 (c) 정답 전에 손이 닿은 채 이전 상태로 그은 획. 구간은 지시부터 첫 정답 획까지이고, C1의 같은 구간을 기준선으로 쓴다 (d) 남으면: C3에서 ARMED에 들어갈 때 닿아 있던 접촉 수와 목표 슬롯 비교. 조건별 합계, 오류를 낸 인원, 참가자별 발생률의 중앙값·범위 (C2 SD가 큼). 예전 정의(펜 `pointerdown`의 `n_touch ≥ 1`, `n_still = 0`)는 C1에서도 75건이라 필기 중 닿은 손을 주로 세므로 쓰지 않는다 | 표 1개 | 정원준 ((c) 12/9) |
| 7 | 동등성·비열등성의 정밀도 | n = 12의 검정력 문제 (피드백 Correctness) | **12/6 완료** (`supplementary.py`, 숫자는 3장). H1·H2 쌍별 시간 비율의 95% 구간(Holm 보정 전), C2/C3의 90% 구간(TOST와 같은 구간), C3 − C1 오차 차이의 단측 95% 상한 | 문장 | 정원준 |
| 8 | 임계값 민감도 | "12 px / 120 ms를 왜 골랐나" (피드백 Correctness) | **하지 않기로 함 (12/6).** `replay_thresholds.py`와 측정 도구(`tools/touch-probe.html`)는 손가락이 한 번 움직이면 뗄 때까지 정지로 보지 않는다. 프로토타입은 기준점을 옮기고 시간을 다시 잰다. 실제 인식기를 다시 구현하고 검증하는 데 드는 시간에 비해 리포트에 들어갈 분량(각주 하나)이 작다. 대신 근거를 "개발 중 측정 도구로 정했고 파일럿에서 인식 문제가 보고되지 않았다"로 쓰고, 도구의 규칙이 조금 달랐다는 점과 민감도 분석을 하지 않았다는 점을 한계로 적는다 | 문장 | 정원준 |
| 10 | 전환 시간 시작점 민감도 | 제스처가 인식되지 않아 이전 상태로 그은 획은 본문으로 처리된다. 그러면 시작점(`t_prev_ink_end`)이 그 뒤로 밀리고, 실패한 시도의 시간이 빠진다. 툴바(C1)에는 거의 없는 일이라 C2·C3에 유리한 쪽으로 기운다 | **12/7 완료 (사후 분석)**. 숫자는 3장 H1·H2. 지시 뒤에 본문을 이어 쓴 시간이 더해져 비율이 1 쪽으로 눌리므로, 방향만 보고 동등성 판정은 하지 않는다. 이미 계산된 "지시 → 첫 정답 획" 시간(`time_cue_to_correct`)으로 H1·H2 비율을 다시 본다. 같은 단계, 같은 참가자를 쓰고 이상치는 다시 판정하지 않는다. 결과를 본 뒤 정한 분석이라 사후 분석이라고 밝힌다. 참고로 지시부터 시작점 사이에 손이 닿은 채 찍힌 펜 다운이 있는 단계는 C1 23개(12.8%), C2 32개(18.0%), C3 27개(15.0%)였다 | 문장 | 정원준 |
| 9 | 서술형 질적 분석 | 수치 결과의 이유 (Discussion 근거) | `comments.csv` 32개(가장 편했던 방식 12, 불편했던 방식 12, 실험 피드백 8). 비슷한 답을 주제로 묶고, 주제별 인원과 대표 인용을 고른다. 인용은 참가자 번호로 익명화 | 주제 표 1개 + 인용 2~3개 | 미정 |

### 피드백 항목과 분석의 연결

[Half Report 피드백](../../Half-Report/피드백/Half_Report_피드백.md) 중 분석과 관련된 것만 적었다. 이 링크는 저장소 밖 팀 폴더라 GitHub에서는 열리지 않는다.

- **Correctness — 실제 N과 역균형:** 12명이고 6순서 × 2명이 완전히 맞으며, 제시문 세트도 균형이다(2장). 그대로 쓰면 된다.
- **Correctness — 참가자:** 본실험에 팀원은 없고, 파일럿 데이터는 쓰지 않았다(2장). 하지만 참가자가 같은 수업 수강생이라, 제안 발표를 통해 어느 방법이 우리 기법인지 알았을 수 있다(요구 특성). 폼과 진행 대본에서 Count & Tune 이름을 뺀 것만으로는 이를 막지 못한다. 결과는 오히려 C3에 불리하게 나왔다(TLX·선호·만족도 모두 C3가 가장 나쁨). 그래서 우리 기법 쪽으로 점수가 부풀려졌을 가능성은 낮다. 다만 이것은 해석이지 검증이 아니므로 한계로 함께 적는다.
- **Correctness — 손바닥 거르기·시간 제한:** 둘 다 꺼짐(2장).
- **Correctness — 임계값 근거:** 5장 8번. 민감도 분석은 하지 않고, 근거와 한계를 문장으로 쓴다.
- **Correctness — 측정의 한계:** 5장 10번. 전환 시간은 이전 상태로 쓴 마지막 획 뒤부터 잰다. 그래서 그 전에 실패한 시도는 시간과 오류 양쪽에서 빠질 수 있다. 지시부터 다시 재 보니 H1의 순서는 같았지만, 본래 지표가 C2·C3를 조금 유리하게 잴 가능성은 남는다(3장 H1).
- **Correctness — TOST·비열등성의 해석:** H2는 "동등성을 보이지 못함, 차이도 유의하지 않음"으로 쓴다. H3는 성립(3장).
- **Discussibility — 대안 설명:** 학습(순서 효과, 5장 5번), 인식기 구현(5장 6번), C1 슬라이더를 누르는 행동(4장), 높은 정신적 요구(3장 H5).
- **Discussibility — 결론의 범위:** 기기 한 대, 옮겨 쓰기 과제, 짧은 세션(조건당 연습 1 + 본과제 5), 오른손잡이·한국어 사용자만, 기법 구상을 들었을 수 있는 HCI 수강생 표본.
- **Novelty:** 기여는 "이산 선택(손가락 수)과 연속 조절(펜 드래그)을 한 제스처로 묶은 것"이다. 그 효과를 직접 보여 주는 비교가 **C2 vs C3(H1)**이다. Tune은 그대로 두고 툴바로 펜을 고르던 것을 Count로 바꾸니 1.2초(22%) 빨라졌다. "Count를 더했다"고 쓰면 독립된 구성요소의 효과처럼 읽히므로 "바꿨다"로 쓴다.

## 6. 리포트에 쓸 내용 (초안)

### 절별로 무엇을 쓰나 (12/7 기준)

숫자는 모두 3장에 있다. 영어 문장은 아래 "영어 문장"에 있다.

**4절 방법**
- 전환 시간의 정의: 이전 상태로 그은 마지막 획이 끝난 때부터 정답 상태의 첫 획까지. 참가자 × 조건마다 로그 평균(기하평균).
- 이상치 규칙은 실제로 쓴 대로 적는다: 참가자 × 조건 × 단계 종류 × 과제 종류 안에서 중앙값 ± 3 MAD (2장).
- 제시문: 세 세트가 같은 순번에 같은 구성의 단계를 갖고, 세트는 조건에 고르게 배정했다 (3장 "보조 — 연습 효과"의 구성 표).
- 손바닥 거르기 꺼짐, 시간 제한 없음, 인식 임계값 12 px / 120 ms는 개발 중 측정 도구로 정하고 파일럿에서 문제가 보고되지 않았다 (5장 8번).
- 보조 분석은 탐색적이고 새 p값을 내지 않는다고 밝힌다. 시작점 민감도는 사후 분석이라고 밝힌다.
- 팀 확인 필요: 나이·성별(5장 3번), P04 설문 보정(2장).

**5절 결과**
- H1~H5 문단에 비율과 구간을 같이 쓴다 (#7).
- H4 뒤에 오류 쪼개기 두세 문장 (#6 a·b): C2 평균은 한 사람 때문, 단계로 세면 C2 ≈ C3 ≈ C1의 3배, C3는 펜이 틀린 오류가 많다.
- 이어서 손 위치 한두 문장 (#6 c·d'): C3 제스처의 26%에서 쓰는 손이 손가락으로 세어졌고, C3 되돌림 11건 중 9건, 펜 오답 18단계 중 6단계가 그 경우다.
- 그림: fig1(H1)과 fig3(오류)을 먼저 넣는다. 자리가 남으면 fig2(H2), fig4(부하). fig5(연습 효과)는 본문에 넣기 어려우면 문장으로만 쓴다.
- 표: 제외 표(2장).

**6절 논의**
- **Count의 효과 (기여의 근거):** Tune은 그대로 두고 툴바 펜 고르기를 Count로 바꾸니 22% 빨라졌다 (C3/C2 = 0.78). 시작점 문제의 영향도 적다 (C2·C3의 간격이 비슷함, 3장 H1).
- **툴바보다 빠르다고는 말할 수 없다:** C3/C1 = 1.06 [0.96, 1.18].
- **굵기만 바꿀 때의 비용:** C3에서는 굵기만 바꿀 때도 지금 펜에 맞는 손가락 수를 대야 한다. 그래서 굵기만 단계에서 느리고(H2), 펜이 바뀌는 오류가 생겼다(펜 오류 18단계 중 11단계). 개선 방향으로 "굵기만 조절할 때는 손가락 수와 상관없이 지금 펜을 유지"를 제안할 수 있다.
- **손바닥 거르기 (설계 함의):** C3 오류의 일부는 Count라는 방식보다 손바닥을 거르지 않은 구현 때문이다(되돌림 11건 중 9건, 펜 오답 18단계 중 6단계). 펜 끝 오른쪽 아래의 접촉을 무시하면 줄일 수 있다. 나머지 펜 오답(12단계)은 왼손 손가락 수가 틀린 경우다.
- **C1 슬라이더를 바로 누르는 행동:** H2에서 C1이 빠른 이유 (4장).
- **정신적 요구:** C3의 TLX 정신적 요구가 C1의 두 배 이상이다. 손가락 수와 펜 슬롯의 대응을 기억해야 하는 부담일 수 있다 (서술형 9번으로 보강 가능).
- **연습:** 같은 순번에서 C3/C1이 줄지 않았다. 조건 위치로는 C3 굵기만에서 이득이 컸을 수 있지만 4명씩이다. 그래서 연습 부족 설명은 배제도 확인도 못 한다. "학습 곡선"이라는 말은 쓰지 않는다.

**한계**
- 시작점: 실패한 제스처 시도가 시간에서 빠질 수 있다. 지시 기준으로 다시 재면 순서는 같지만, 본래 지표가 C2·C3를 조금 유리하게 잴 수 있다 (#10). 손 위치로 세어 보면 그런 후보가 있는 단계는 C2 13%, C3 7%, C1 1단계라서, C3 < C2 결론은 오히려 보수적이다 (#6 c).
- 짧은 연습(조건당 연습 1 + 본과제 5)과 큰 순서 효과.
- n = 12: H2 동등성을 보이지 못한 것은 검정력 문제일 수 있다.
- 임계값 민감도를 보지 않았고, 파일럿 뒤 인식기를 바꾸지 않았다.
- **손바닥 접촉:** 프로토타입은 손바닥을 거르지 않았다(`palm_px=0`). 인식기는 화면에 닿아 있는 접촉을 모두 손가락으로 세므로, 쉬고 있는 손바닥이 손가락 수에 들어갈 수 있다. 실제로 C3 제스처의 26%(123/476, 11명)에서 쓰는 손이 손가락으로 세어졌고, C2 제스처의 11%(43/391)에 쓰는 손 접촉이 있었다(3장 H4 "손 위치"). 손은 터치 위치로 갈랐다(사후 규칙, 접촉 크기는 기록되지 않음). Windows의 "펜을 사용하는 동안 터치 입력 무시"도 꺼져 있었다(12/7 사후 확인, 5장 11번). 이 설정은 켜면 C2·C3 제스처가 작동하지 않으므로 끌 수밖에 없지만, 그 결과 운영체제와 프로토타입 어느 쪽에서도 손바닥을 거르지 않았다. 실험 전에 이 설정을 체크리스트에 넣지 않았다는 점도 함께 적는다.
- 쓰는 손 접촉은 위치로 가를 수 있었지만, 왼손 손가락 수가 틀린 경우(C3 펜 오답 12단계)는 사람이 잘못 댄 것인지 인식기가 잘못 센 것인지 가릴 수 없다.
- 요구 특성: 참가자가 같은 수업 수강생이다 (5장 피드백 연결).
- 결론의 범위: 기기 한 대, 옮겨 쓰기 과제, 오른손잡이·한국어 사용자.

### 영어 문장

숫자는 3장과 같다. 문장은 다듬어서 쓴다.

> All 12 participants completed all three conditions; the six condition orders were each used twice, and passage sets were balanced across conditions. Times are geometric means of per-participant cell means (log scale). No participant met the 25% exclusion criterion; 7, 13, and 10 steps were removed as outliers (median ± 3 MAD) in C1, C2, and C3.

> **H1.** For steps that required changing both pen and size, switching time differed across conditions, F(2, 22) = 9.31, p = .001, η²G = .30 (Friedman χ²(2) = 11.17, p = .004). C2 (5.65 s) was slower than both C1 (4.16 s; p_Holm = .014, g = 1.30) and C3 (4.42 s; p_Holm = .029, g = 1.03), whereas C1 and C3 did not differ significantly (p_Holm = .23). Expressed as time ratios (95% CIs, uncorrected), C3 took 0.78 [0.65, 0.94] times as long as C2 and 1.06 [0.96, 1.18] times as long as C1. H1 was therefore partially supported: C3 was faster than C2 for combined pen-and-size switches, whereas the C3–C1 contrast was inconclusive.

> **H2.** For size-only steps, the effect of condition was not significant, F(2, 22) = 3.09, p = .066, η²G = .18, although the Friedman test was borderline (χ²(2) = 6.00, p = .0498); neither planned comparison with C1 survived Holm correction (C1–C2 p_Holm = .15, C1–C3 p_Holm = .11). Means were in the opposite order to our prediction (C1 3.07 s, C2 3.56 s, C3 4.22 s), and equivalence of C2 and C3 within a time ratio of 0.80–1.25 could not be shown (TOST p = .35; C2/C3 = 0.84, 90% CI [0.66, 1.07]). H2 was not supported.

> **H3.** The mean absolute log2 size error of the first stroke after a switch met the prespecified non-inferiority criterion: C3 (0.051) versus C1 (0.034), difference 0.017 with a one-sided 95% upper bound of 0.059, below the margin of log2(1.10) = 0.138 (t(11) = −5.10, one-sided p < .001). First-attempt success was 96%, 88%, and 90% for C1, C2, and C3.

> **H4.** Mode errors (strokes in a wrong pen state plus reverted gestures, per 100 pen-downs) differed across conditions (Friedman χ²(2) = 6.05, p = .049, W = .25). As expected, C3 had a higher observed mode-error rate (0.78) than C1 (0.13; Wilcoxon p_Holm = .018); C2 (1.56) did not differ reliably from either. The C2 mean was driven by one participant (per-participant medians 0.05, 0.41, and 0.65). Counting steps with at least one wrong-state stroke instead of strokes, C2 (25 of 294) and C3 (28 of 296) were similar, and both were about three times C1 (8 of 296). C3 errors were mostly wrong-pen strokes, and 11 of these 18 steps were size-only steps, where C3 still requires placing as many fingers as the current pen's slot number; C2 errors were mostly wrong-size strokes (20 steps). Touch positions suggest that part of C3's error cost came from the writing hand: because palm contacts were not filtered, a resting writing hand was counted as a finger in 123 of 476 C3 gestures (26%; 11 participants, about half of them from one participant), including 9 of the 11 reverted gestures, and in 6 of the 18 wrong-pen steps the gesture that set the wrong pen had counted the writing hand. The remaining 12 wrong-pen steps involved only left-hand contacts.

> **Measurement (limitation).** Switching time starts at the end of the last stroke in the previous pen state, so a failed gesture followed by such a stroke moves the start later and the failed attempt is not timed. In a post hoc check timed from the cue instead, the H1 order was unchanged (C2/C1 = 1.23 [0.99, 1.51]; C3/C2 = 0.90 [0.79, 1.02]), but all intervals included 1 because this measure also includes copying that continued after the cue. The C3/C1 ratio rose from 1.06 to 1.10 [0.91, 1.33], so the primary measure may slightly favor the gesture conditions over the toolbar. Strokes in the previous state drawn while a left-hand finger was on the screen, that is, candidate failed gesture attempts that the primary measure would not time, occurred in 19 of 146 (13%) C2 and 11 of 149 (7%) C3 time-analysis steps, versus 1 of 150 in C1. Because such candidates were more frequent in C2 than in C3, this bias would, if anything, understate C3's advantage over C2.

> **H5.** Raw NASA-TLX scores were 35.4, 37.1, and 44.4 for C1, C2, and C3 (Friedman χ²(2) = 5.49, p = .064), with the largest descriptive difference in mental demand (20.8, 24.2, 49.2). The preference-rank comparison was inconclusive (χ²(2) = 2.17, p = .34); seven of 12 participants ranked C3 last and three ranked it first. H5 was not supported.

> **Order.** Pooled across conditions, geometric mean switching time decreased from 4.76 s for the first condition to 3.94 s and 3.50 s for the second and third (F(2, 22) = 6.87, p = .005), consistent with within-session practice or transfer.

> **Practice (exploratory).** Because the task mix differed between prompts but was identical across conditions at the same prompt position, we compared conditions within each prompt instead of reading trends across prompts. The paired C3/C1 time ratio did not approach 1 over the main prompts (pen-and-size steps: 1.03, 1.07, and 1.12; size-only steps: 1.21 to 1.79), so C3 did not catch up with C1 within the session. Conditions were generally faster when performed later in the session. The largest change was for C3 size-only steps (6.0 s when performed first vs. 3.3 s when performed third; four participants per position), possibly reflecting transfer of Tune from C2, yet C1 remained fastest among the conditions performed third (2.4 s). These data can neither confirm nor rule out a practice explanation for C3's cost; a longer study would be needed.

> **Discussion: the cost of Count in size-only changes.** In C3, adjusting only the size still required placing as many fingers as the current pen's slot number. Size-only steps were where C3 was slowest relative to C1 (4.22 s vs. 3.07 s) and where most of its wrong-pen errors occurred (11 of 18 steps; in 4 of these the writing hand had been counted as a finger), which suggests keeping the current pen during Tune regardless of finger count.

> **Palm contacts (limitation, draft).** The prototype did not filter palm contacts, and the recognizer counted every resting contact toward the finger count, so a resting writing hand could be counted as a finger. Windows's option to ignore touch input while using the pen was off (checked after the study); it must be off for the bimanual techniques to work, so palm contacts were filtered neither by the operating system nor by the prototype. Contact size was not reported by the device, so palm and finger contacts could not be separated by size; we separated them post hoc by position relative to the pen tip (only 1% of C1 contacts, all from the writing hand, lay to the left of the pen). A palm filter that ignores contacts to the right of and below the pen tip would likely remove a share of C3's errors.

## 7. 자료 위치

| 자료 | 위치 | 비고 |
|---|---|---|
| 분석 코드 | 이 저장소 `analysis/` | 실행법은 README. 테스트 74개 |
| 분석 방법 | `docs/analysis-plan.md` | 변경 이력 포함 |
| 로그 형식 | `docs/log-schema.md` | v1.2 |
| 원시 로그 (12명) | 팀 구글 드라이브 공유 폴더 "HCI" (P01~P12 폴더, 영상 포함). 강민진 USB 백업 | 참가자 데이터라 저장소에 없음 |
| 분석용 사본 | 정원준 PC `data/raw/` (영상 뺀 CSV, 설문 보정 기록 `form_corrections.md`) | `.gitignore`로 막혀 있음 |
| 설문 원본 | 구글 폼 응답 (설문 폼, 동의서 폼 따로) | 변환: `form_to_questionnaire.py` |
| 결과 표 | 정원준 PC `analysis/output/*.csv` | 필요하면 공유 |
| 그림 (깨끗한 버전) | 드라이브 "HCI/figures/clean" (`figures.py`, 600 dpi PNG + SVG) | 리포트용 |
| 그림 (포스터 버전) | 드라이브 "HCI/figures/poster" (Figma에서 뽑은 PNG·SVG). 다시 만들려면 `analysis/poster_figs.py` | 손글씨 메모 포함 |
| 포스터 | Figma "Count & Tune A3 Research Poster"의 프레임 "A3 Poster — Notebook (B)". 제출본 PDF는 블랙보드 | 12/3 제출 |
| 하프 리포트 | 팀 Overleaf 프로젝트 | 최종 리포트도 같은 양식 |
| 제출 안내·피드백 | 팀 폴더 `Final-Project/최종제출_가이드.md`, `Half-Report/피드백/` | 저장소 밖 |

## 8. 다시 돌리는 법

```powershell
cd analysis
..\.venv\Scripts\python validate_log.py ..\data\raw      # 오류 0건 확인
..\.venv\Scripts\python analyze.py ..\data\raw           # 3장 숫자 → analysis\output\*.csv
..\.venv\Scripts\python figures.py ..\data\raw           # 리포트용 그림
..\.venv\Scripts\python poster_figs.py ..\data\raw       # 포스터용 그림
..\.venv\Scripts\python supplementary.py ..\data\raw     # 5장 보조 분석 → analysis\output\보조_*.csv
..\.venv\Scripts\python -m unittest discover -s tests    # 74개 통과
```

설문을 다시 받거나 고치면 `form_to_questionnaire.py <응답 CSV>`부터 돌린다. 그때 응답 CSV 사본에 P04 보정을 다시 적용해야 한다(2장).
