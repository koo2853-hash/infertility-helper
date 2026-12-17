"use strict";

const search = document.getElementById("term-search");
const searchStatus = document.getElementById("search-status");
const empty = document.getElementById("search-empty");
const topics = Array.from(document.querySelectorAll("[data-topic]"));
const topicLinks = Array.from(document.querySelectorAll(".topics a"));
const topicActions = document.getElementById("topic-actions");
const normalize = (text) => text.normalize("NFKC").toLowerCase().replace(/[\s·./_-]+/g, "");
let previouslyOpen = null;

function setVisibleTopics(open) {
  topics.filter((topic) => !topic.hidden).forEach((topic) => { topic.open = open; });
}

function openLinkedTopic(hash) {
  const topic = document.getElementById(hash.slice(1))?.closest("[data-topic]");
  if (topic && !topic.hidden) topic.open = true;
}

topicActions.hidden = false;
document.getElementById("expand-topics").addEventListener("click", () => setVisibleTopics(true));
document.getElementById("collapse-topics").addEventListener("click", () => setVisibleTopics(false));
topicLinks.forEach((link) => link.addEventListener("click", () => openLinkedTopic(link.hash)));
window.addEventListener("hashchange", () => openLinkedTopic(location.hash));
openLinkedTopic(location.hash);

search.addEventListener("input", () => {
  const terms = search.value.trim().split(/\s+/).map(normalize).filter(Boolean);
  if (terms.length && !previouslyOpen) {
    previouslyOpen = new Set(topics.filter((topic) => topic.open));
  }
  let total = 0;
  topics.forEach((topic, index) => {
    const heading = normalize(topic.querySelector("h2").textContent + " " + (topic.dataset.search || ""));
    const wholeTopic = terms.every((term) => heading.includes(term));
    const entries = Array.from(topic.querySelectorAll("[data-entry]"));
    entries.forEach((entry) => {
      const text = heading + normalize(entry.textContent);
      entry.hidden = !wholeTopic && !terms.every((term) => text.includes(term));
    });

    topic.querySelectorAll(".table-wrap").forEach((table) => {
      table.hidden = !table.querySelector("[data-entry]:not([hidden])");
    });
    topic.querySelectorAll("[data-extra]").forEach((extra) => {
      const text = heading + normalize(extra.textContent);
      extra.hidden = !wholeTopic && !terms.every((term) => text.includes(term));
    });

    const matches = entries.filter((entry) => !entry.hidden && !entry.closest("[data-extra][hidden]")).length;
    const matchingExplanation = topic.querySelector("[data-extra]:not([hidden])");
    topic.hidden = !matches && !matchingExplanation;
    if (terms.length) topic.open = !topic.hidden;
    else if (previouslyOpen) topic.open = previouslyOpen.has(topic);
    topicLinks[index].hidden = topic.hidden;
    total += topic.hidden ? 0 : 1;
  });

  if (!terms.length) previouslyOpen = null;
  searchStatus.hidden = !terms.length;
  searchStatus.textContent = terms.length ? `관련 주제 ${total}개` : "";
  empty.hidden = total > 0;
  topicActions.hidden = total === 0;
});

const form = document.getElementById("rate-form");
const formatter = new Intl.NumberFormat("ko-KR", {style: "percent", minimumFractionDigits: 1});
const ratios = [
  ["maturity", "mature", "retrieved"],
  ["fertilization-rate", "fertilized", "injected"],
  ["blastocyst-rate", "blastocysts", "fertilized"],
  ["pgt-rate", "euploid", "tested"],
];

function renderRates() {
  form.elements.injected.max = form.elements.mature.value;
  form.elements.tested.max = form.elements.blastocysts.value;
  ratios.forEach(([outputId, numeratorName, denominatorName]) => {
    const numerator = form.elements[numeratorName];
    const denominator = form.elements[denominatorName];
    const top = numerator.valueAsNumber;
    const bottom = denominator.valueAsNumber;
    const output = document.getElementById(outputId);

    if (!numerator.validity.valid || !denominator.validity.valid || top > bottom) {
      output.textContent = "입력값 확인";
    } else if (!Number.isFinite(top) || !Number.isFinite(bottom) || bottom === 0) {
      output.textContent = "—";
    } else {
      output.textContent = `${formatter.format(top / bottom)} (${top}/${bottom}개)`;
    }
  });
}

form.addEventListener("input", renderRates);
form.addEventListener("reset", () => setTimeout(renderRates, 0));
form.addEventListener("submit", (event) => event.preventDefault());
renderRates();

const semenSection = document.getElementById("semen-reference");
const sampleType = document.getElementById("sample-type");
const sampleNote = document.getElementById("sample-note");
const referenceRows = Array.from(semenSection.querySelectorAll("[data-reference]"));

function compareSemenValues() {
  const canCompare = sampleType.value === "fresh";
  referenceRows.forEach((row) => {
    const input = row.querySelector("input");
    const outcome = row.querySelector("output");
    input.disabled = !canCompare;
    outcome.removeAttribute("data-level");
    if (!canCompare) {
      input.value = "";
      outcome.textContent = "";
    } else if (!input.validity.valid) {
      outcome.textContent = "입력값 확인";
    } else if (input.value === "") {
      outcome.textContent = "";
    } else {
      const below = input.valueAsNumber < Number(row.dataset.reference);
      outcome.dataset.level = below ? "below" : "at-or-above";
      outcome.textContent = below ? "참고 하한 미만" : "참고 하한 이상";
    }
  });
}

sampleType.addEventListener("change", () => {
  const notes = {
    fresh: "검사표와 단위가 같은지 확인한 뒤 입력하세요. 입력한 수치는 서버에 전송하거나 저장하지 않습니다.",
    processed: "처리 또는 해동 후 검체는 해당 검사실의 기준을 확인하세요.",
    unknown: "검사표에서 검체 종류를 확인하세요. 신선 정액을 선택하면 입력값을 참고 하한과 비교할 수 있습니다.",
  };
  sampleNote.textContent = notes[sampleType.value];
  compareSemenValues();
});
semenSection.addEventListener("input", compareSemenValues);
compareSemenValues();

// 초음파 소견 관련 용어에 의학 초음파 이미지 검색 + 난임 영상 찾기 링크 자동 추가
const ULTRASOUND_QUERIES = [
  ["자궁 용종", "endometrial polyp ultrasound 자궁 용종 초음파"],
  ["기능성 난소 낭종", "simple ovarian cyst ultrasound 단순 난소 물혹 초음파"],
  ["자궁내막종", "ovarian endometrioma ultrasound 초콜릿 낭종 초음파"],
  ["기형종", "ovarian dermoid cyst ultrasound 난소 기형종 초음파"],
  ["나보트 낭종", "nabothian cyst ultrasound 나보트 낭종 초음파"],
  ["난관수종", "hydrosalpinx ultrasound 난관수종 초음파"],
  ["물혹", "ovarian cyst ultrasound 난소 물혹 초음파"],
  ["점막하 근종", "submucosal fibroid ultrasound 점막하 자궁근종 초음파"],
  ["자궁근종", "uterine fibroid myoma ultrasound 자궁근종 초음파"],
  ["자궁선근증", "adenomyosis ultrasound 자궁선근증 초음파"],
  ["자궁내막증", "endometriosis endometrioma ultrasound 자궁내막증 초음파"],
  ["자궁내막 유착", "asherman syndrome intrauterine adhesion ultrasound 자궁내막 유착 초음파"],
  ["중격자궁", "septate uterus ultrasound 중격자궁 초음파"],
  ["얇은 자궁내막", "endometrial thickness trilaminar ultrasound 자궁내막 초음파"],
  ["다낭성난소증후군", "polycystic ovary pcos ultrasound 다낭성 난소 초음파"],
  ["자궁외임신", "ectopic pregnancy ultrasound 자궁외임신 초음파"],
  ["GS", "gestational sac ultrasound 아기집 초음파"],
  ["YS", "yolk sac early pregnancy ultrasound 난황 초음파"],
  ["CRL", "crown rump length early pregnancy ultrasound 태아 길이 초음파"],
  ["EM", "endometrial thickness trilaminar ultrasound 자궁내막 두께 초음파"],
  ["Fol", "ovarian follicle ultrasound 난포 초음파"],
  ["SCH", "subchorionic hematoma ultrasound 임신 피고임 초음파"],
  ["아기집", "gestational sac yolk sac ultrasound 아기집 난황 초음파"],
  ["난황", "yolk sac early pregnancy ultrasound 난황 초음파"],
  ["피고임", "subchorionic hematoma ultrasound 임신 피고임 초음파"],
  ["난포", "ovarian follicle ultrasound 난포 초음파"],
];

const VIDEO_QUERY_OVERRIDE = {
  "GS": "아기집",
  "YS": "난황",
  "CRL": "아기집",
  "FHR · BPM": "심장",
  "GA": "주수",
  "EDD": "예정일",
  "EM · Endo": "자궁내막",
  "Fol": "난포",
  "Rt Ov · Lt Ov": "난소",
  "SCH": "피고임",
  "자궁 용종 = 자궁 폴립 (Polyp)": "용종",
  "물혹 (낭종, Cyst)": "물혹",
  "자궁근종 (Myoma)": "근종",
};

document.querySelectorAll("tr[data-entry]").forEach((row) => {
  if (row.closest("#semen-reference")) return;
  const th = row.querySelector("th");
  const lastTd = row.querySelector("td:last-child");
  if (!th || !lastTd) return;
  const term = th.textContent.trim();
  const linksWrap = document.createElement("div");
  linksWrap.className = "entry-links";

  // 1. 필요 시 초음파 사진 구글 검색 링크
  const usHit = ULTRASOUND_QUERIES.find(([k]) => term === k || term.includes(k));
  if (usHit) {
    const usLink = document.createElement("a");
    usLink.className = "us-link";
    usLink.href = "https://www.google.com/search?tbm=isch&q=" + encodeURIComponent(usHit[1]);
    usLink.target = "_blank";
    usLink.rel = "noopener noreferrer";
    usLink.textContent = "🩻 초음파 사진";
    linksWrap.appendChild(usLink);
  }

  // 2. 난임 영상 찾기(/youtube/?q=...) 자동 연결
  const vidQuery = VIDEO_QUERY_OVERRIDE[term] || term.replace(/\s*\([^)]*\)/g, "").split("·")[0].split("=")[0].trim();
  if (vidQuery && vidQuery.length >= 2) {
    const ytLink = document.createElement("a");
    ytLink.className = "yt-link";
    ytLink.href = "/youtube/?q=" + encodeURIComponent(vidQuery);
    ytLink.textContent = "▶ 관련 영상 찾기";
    linksWrap.appendChild(ytLink);
  }

  if (linksWrap.children.length) {
    lastTd.appendChild(linksWrap);
  }
});
