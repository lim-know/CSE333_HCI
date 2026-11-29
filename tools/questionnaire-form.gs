// Count & Tune 실험 설문 폼(NASA-TLX + 만족도 + 선호 순위)을 만드는 Google Apps Script.
// 담당: 정원준 (분석). 만족도 문항과 서술형 문항은 강민진의 파일럿 설문에서 가져왔다 (11/29 팀 합의).
// 응답은 analysis/form_to_questionnaire.py 로 questionnaire.csv(숫자)와 comments.csv(서술형)가 된다.
//
// 쓰는 법: script.google.com → 새 프로젝트 → 이 파일 내용을 붙여넣기 → makeForm 실행 → 권한 승인.
// 실행 로그에 응답용 주소와 편집용 주소가 나온다. 다시 실행하면 폼이 하나 더 생긴다 (기존 폼은 그대로).
//
// 구조 (참가자 한 명이 조건마다 한 번씩, 모두 세 번 낸다):
//   1쪽: 참가자 번호, 방금 끝난 방법이 몇 번째인지, NASA-TLX 6문항, 만족도 5문항
//        → 첫째·둘째면 제출, 셋째면 2쪽으로
//   2쪽: 세 방법 선호 순위 (열마다 하나만), 서술형 3문항
// 조건 이름(C1~C3)은 묻지 않는다. 참가자 번호와 "몇 번째"로 세션의 조건 순서에서 찾는다.
//
// 척도: 모든 점수 문항을 0~10(11칸)으로 통일한다 (11/29 팀 합의, 칸 수가 섞이면 헷갈림).
// NASA-TLX는 원래 0~100을 21칸으로 받으므로 분석에서 ×10 한다 (analysis-plan.md 5장).
// TLX는 높을수록 부하가 크다. 단 수행(performance)은 11/29 강민진 수정으로 0 = 실패, 10 = 완벽이다
// (다른 문항처럼 왼쪽이 낮음). 원래 TLX 방향(0 = 완벽)은 form_to_questionnaire.py 가 10 - 값 으로 되돌린다.
// 만족도는 높을수록 좋다 (0 = 전혀 그렇지 않다, 10 = 매우 그렇다).
//
// 참가자가 어느 방법이 우리 팀 기법인지 알지 못하게, 폼에는 Count & Tune 이라는 이름을 쓰지 않는다
// (다른 팀 학생이 참가자라 프로젝트 이름을 안다. 요구 특성 방지).
//
// 문항 제목을 바꾸면 form_to_questionnaire.py 의 대응표도 같이 고친다.

const TLX = [
  ["정신적 요구", "생각하기, 기억하기, 판단하기 등 정신적으로 얼마나 부담이 되었나요?", "매우 낮음", "매우 높음"],
  ["신체적 요구", "손과 팔을 움직이는 등 신체적으로 얼마나 부담이 되었나요?", "매우 낮음", "매우 높음"],
  ["시간적 요구", "과제를 하는 동안 얼마나 시간에 쫓기거나 서둘러야 한다고 느꼈나요?", "매우 낮음", "매우 높음"],
  ["수행", "과제를 얼마나 잘 해냈다고 생각하나요? (0이 실패, 10이 완벽)", "실패", "완벽"],
  ["노력", "그만큼 해내려고 얼마나 애써야 했나요?", "매우 낮음", "매우 높음"],
  ["좌절감", "과제를 하는 동안 얼마나 불안하거나, 짜증 나거나, 스트레스를 받았나요?", "매우 낮음", "매우 높음"],
];

// 강민진 파일럿 설문 문항 (정신적 부담은 TLX와 겹치고, 손가락+펜 동작은 툴바+슬라이더에 해당이 없어 뺐다)
const SATISFACTION = [
  "이 조작 방식은 사용하기 쉬웠다.",
  "이 조작 방식은 배우기 쉬웠다.",
  "펜 설정을 바꾸는 동안 필기 흐름이 잘 유지되었다.",
  "원하는 펜 종류와 굵기를 정확하게 설정할 수 있었다.",
  "실제 필기에서도 이 조작 방식을 사용하고 싶다.",
];

const METHODS = [
  "툴바 + 슬라이더 (펜은 툴바에서 누르고, 굵기는 슬라이더로)",
  "툴바 + 손가락 굵기 (펜은 툴바에서 고르고, 굵기는 손가락을 댄 채 펜을 끌어서)",
  "손가락 개수 + 펜 끌기 (손가락 개수로 펜을 고르고, 그대로 펜을 끌어 굵기까지)",
];

// 서술형 [제목, 필수인지]
const OPEN_ENDED = [
  ["가장 사용하기 편했던 필기 방식과 그 이유", true],
  ["가장 불편했던 필기 방식과 그 이유", true],
  ["실험적인 부분에서 부족한 점이 있다면 적어주세요.", false],
];

function makeForm() {
  const form = FormApp.create("펜 전환 방법 비교 실험 설문");
  form.setDescription(
    "방법 하나가 끝날 때마다 이 설문을 한 번씩 작성합니다 (모두 세 번).\n" +
    "이름이나 연락처는 적지 않습니다. 진행자가 알려 준 참가자 번호만 적어 주세요.",
  );
  form.setCollectEmail(false);
  form.setAllowResponseEdits(false);
  form.setShowLinkToRespondAgain(true);   // 같은 기기에서 다음 방법 설문을 바로 이어서 낸다
  form.setProgressBar(false);
  form.setConfirmationMessage("제출했습니다. 진행자에게 알려 주세요.");

  form.addTextItem()
    .setTitle("참가자 번호")
    .setHelpText("진행자가 알려 준 번호 (예: P03)")
    .setRequired(true)
    .setValidation(FormApp.createTextValidation()
      .setHelpText("P와 두 자리 숫자로 적어 주세요 (예: P03)")
      .requireTextMatchesPattern("^[Pp][0-9]{2}$")
      .build());

  const order = form.addMultipleChoiceItem()
    .setTitle("현재까지 몇 개의 실험을 수행하셨나요?")   // 11/29 강민진 수정 (원래 "방금 끝난 방법은 몇 번째인가요?")
    .setRequired(true);

  form.addSectionHeaderItem()
    .setTitle("방금 끝난 방법에 대한 질문 (1)")
    .setHelpText("방금 사용한 방법으로 과제를 할 때를 떠올리며, 각 문항에 0~10 중 하나를 고르세요.");
  TLX.forEach(([title, help, low, high]) => {
    form.addScaleItem()
      .setTitle(title)
      .setHelpText(help)
      .setBounds(0, 10)
      .setLabels(low, high)
      .setRequired(true);
  });

  form.addSectionHeaderItem()
    .setTitle("방금 끝난 방법에 대한 질문 (2)")
    .setHelpText("각 문장에 얼마나 동의하는지 0~10 중 하나를 고르세요.");
  SATISFACTION.forEach((title) => {
    form.addScaleItem()
      .setTitle(title)
      .setBounds(0, 10)
      .setLabels("전혀 그렇지 않다", "매우 그렇다")
      .setRequired(true);
  });

  const last = form.addPageBreakItem()
    .setTitle("세 방법 비교")
    .setHelpText("세 방법을 모두 써 보셨습니다. 쓰고 싶은 순서대로 순위를 매겨 주세요.");
  order.setChoices([
    order.createChoice("첫번째", FormApp.PageNavigationType.SUBMIT),
    order.createChoice("두번째", FormApp.PageNavigationType.SUBMIT),
    order.createChoice("세번째", last),
    // 보기 문구를 폼 편집 화면에서 고치면 보기별 이동이 풀릴 수 있다 (11/29 실제로 풀림). 고친 뒤 응답 화면에서 확인한다
  ]);

  form.addGridItem()
    .setTitle("선호 순위")
    .setHelpText("가장 쓰고 싶은 방법이 1위입니다. 순위마다 방법 하나씩만 고를 수 있어요.")
    .setRows(METHODS)
    .setColumns(["1위", "2위", "3위"])
    .setValidation(FormApp.createGridValidation()
      .setHelpText("순위마다 하나씩만 골라 주세요.")
      .requireLimitOneResponsePerColumn()
      .build())
    .setRequired(true);

  OPEN_ENDED.forEach(([title, required]) => {
    form.addParagraphTextItem().setTitle(title).setRequired(required);
  });

  Logger.log("응답용 주소: " + form.getPublishedUrl());
  Logger.log("편집용 주소: " + form.getEditUrl());
}
