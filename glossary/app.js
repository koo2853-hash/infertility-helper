"use strict";

const search = document.getElementById("term-search");
const searchStatus = document.getElementById("search-status");
const empty = document.getElementById("search-empty");
const topics = Array.from(document.querySelectorAll("[data-topic]"));
const topicLinks = Array.from(document.querySelectorAll(".topics a"));
const normalize = (text) => text.normalize("NFKC").toLowerCase().replace(/[\s·./_-]+/g, "");

search.addEventListener("input", () => {
  const terms = search.value.trim().split(/\s+/).map(normalize).filter(Boolean);
  let total = 0;
  topics.forEach((topic, index) => {
    const heading = normalize(topic.querySelector("h2").textContent);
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
    topicLinks[index].hidden = topic.hidden;
    total += topic.hidden ? 0 : 1;
  });

  searchStatus.hidden = !terms.length;
  searchStatus.textContent = terms.length ? `관련 주제 ${total}개` : "";
  empty.hidden = total > 0;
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
