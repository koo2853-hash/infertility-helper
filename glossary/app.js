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
