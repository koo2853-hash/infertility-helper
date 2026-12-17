(function () {
  "use strict";

  var CATEGORIES = [
    "시술 일반·성공률", "PGT·배아·배양", "이식 후·착상", "임신 초기·유산·출혈",
    "나팔관·자궁외임신", "난소기능·AMH·난자 질", "다낭성·배란유도", "자궁·내막 질환·시술",
    "남성 난임·정자", "약물·주사·보조제", "자극법·채취·주기", "부부관계·생활습관",
    "반복 실패·검사·결정", "기형·태아검사·출산", "심리"
  ];
  var KINDS = [["all", "전체"], ["short", "숏츠"], ["live", "라이브 Q&A"], ["video", "긴 영상"]];
  var KIND_LABEL = { short: "숏츠", live: "라이브", video: "긴 영상" };
  var PAGE = 50;

  // 난임 동의어: 한 단어를 검색하면 같은 그룹 단어 중 하나만 있어도 일치
  var SYNONYMS = [
    ["착상혈", "피비침", "출혈", "갈색혈"],
    ["amh", "난소나이", "난소기능", "난소 나이"],
    ["시험관", "체외수정", "ivf"],
    ["인공수정", "iui"],
    ["pgt", "착상전", "pgt-a", "배아검사"],
    ["다낭성", "pcos"],
    ["과배란", "과자극", "ohss"],
    ["피검사", "hcg", "베타", "피수치"],
    ["유산", "계류", "화유", "화학적"],
    ["프로게스테론", "질정", "크리논", "황체호르몬"],
    ["정자", "남성", "정액"],
    ["내막", "자궁내막"],
    ["냉동", "동결"],
    ["신선", "신선이식"]
  ];
  var synMap = {};
  SYNONYMS.forEach(function (g) {
    var norm = g.map(compact);
    norm.forEach(function (w) { synMap[w] = norm; });
  });

  function compact(s) { return String(s || "").toLowerCase().replace(/\s+/g, ""); }
  function esc(s) {
    return String(s).replace(/[&<>"']/g, function (c) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c];
    });
  }
  function $(id) { return document.getElementById(id); }

  var data = [];
  var favs = loadFavs();
  var shown = PAGE;
  var state = readURL();

  function loadFavs() {
    try { return new Set(JSON.parse(localStorage.getItem("ivf_favs") || "[]")); }
    catch (e) { return new Set(); }
  }
  function saveFavs() { localStorage.setItem("ivf_favs", JSON.stringify(Array.from(favs))); }

  function readURL() {
    var p = new URLSearchParams(location.search);
    return {
      q: p.get("q") || "",
      ch: p.get("ch") || "all",
      kind: p.get("kind") || "all",
      cat: p.get("cat") || "all",
      sort: p.get("sort") || "default",
      minv: Number(p.get("minv") || 0),
      fav: p.get("fav") === "1",
      hidelow: p.get("hidelow") === "1"
    };
  }
  function writeURL() {
    var p = new URLSearchParams();
    if (state.q) p.set("q", state.q);
    if (state.ch !== "all") p.set("ch", state.ch);
    if (state.kind !== "all") p.set("kind", state.kind);
    if (state.cat !== "all") p.set("cat", state.cat);
    if (state.sort !== "default") p.set("sort", state.sort);
    if (state.minv) p.set("minv", state.minv);
    if (state.fav) p.set("fav", "1");
    if (state.hidelow) p.set("hidelow", "1");
    var qs = p.toString();
    history.replaceState(null, "", qs ? "?" + qs : location.pathname);
  }

  function urlOf(it) {
    if (!it.video_id) {
      return "https://www.youtube.com/results?search_query=" + encodeURIComponent(it.title + " " + it.channel);
    }
    if (it.kind === "short") return "https://www.youtube.com/shorts/" + it.video_id;
    return "https://www.youtube.com/watch?v=" + it.video_id + (it.start_sec ? "&t=" + it.start_sec + "s" : "");
  }
  function fmtViews(n) {
    if (n == null) return "";
    if (n >= 10000) return (n / 10000).toFixed(n >= 100000 ? 0 : 1).replace(/\.0$/, "") + "만회";
    if (n >= 1000) return (n / 1000).toFixed(1).replace(/\.0$/, "") + "천회";
    return n + "회";
  }
  function fmtTime(s) {
    var h = Math.floor(s / 3600), m = Math.floor(s % 3600 / 60), x = s % 60;
    var mm = (h ? String(m).padStart(2, "0") : m) + ":" + String(x).padStart(2, "0");
    return h ? h + ":" + mm : mm;
  }

  var US_RULES = [
    [["자궁내막종", "초콜릿"], "ovarian endometrioma ultrasound 자궁내막종 초음파"],
    [["기형종", "유피낭종"], "ovarian dermoid cyst ultrasound 난소 기형종 초음파"],
    [["난관수종"], "hydrosalpinx ultrasound 난관수종 초음파"],
    [["물혹", "낭종"], "ovarian cyst ultrasound 난소 물혹 초음파"],
    [["용종", "폴립"], "endometrial polyp ultrasound 자궁 용종 초음파"],
    [["근종"], "uterine fibroid myoma ultrasound 자궁근종 초음파"],
    [["선근증"], "adenomyosis ultrasound 자궁선근증 초음파"],
    [["중격"], "septate uterus ultrasound 중격자궁 초음파"],
    [["유착"], "asherman syndrome ultrasound 자궁내막 유착 초음파"],
    [["다낭성", "pcos"], "polycystic ovary pcos ultrasound 다낭성 난소 초음파"],
    [["피고임"], "subchorionic hematoma ultrasound 임신 피고임 초음파"],
    [["아기집", "난황"], "gestational sac yolk sac ultrasound 아기집 난황 초음파"],
    [["자궁외임신", "자궁 외 임신"], "ectopic pregnancy ultrasound 자궁외임신 초음파"],
    [["자궁내막", "자궁 내막", "내막 두께"], "endometrial thickness trilaminar ultrasound 자궁내막 초음파"],
    [["난포"], "ovarian follicle ultrasound 난포 초음파"]
  ];
  function ultrasoundUrl(title) {
    var low = String(title || "").toLowerCase();
    for (var i = 0; i < US_RULES.length; i++) {
      if (US_RULES[i][0].some(function (k) { return low.indexOf(k) !== -1; })) {
        return "https://www.google.com/search?tbm=isch&q=" + encodeURIComponent(US_RULES[i][1]);
      }
    }
    return "";
  }

  // 검색어 → 단어별 후보 목록(동의어 포함)
  function terms(q) {
    return q.trim().split(/\s+/).filter(Boolean).map(function (w) {
      var c = compact(w);
      return synMap[c] || [c];
    });
  }
  function matches(it, ts) {
    if (!ts.length) return true;
    var hay = it._hay;
    return ts.every(function (alts) {
      return alts.some(function (a) { return hay.indexOf(a) !== -1; });
    });
  }

  function highlight(text, ts) {
    var safe = esc(text);
    if (!ts.length) return safe;
    var words = [];
    ts.forEach(function (alts) { alts.forEach(function (a) { if (a.length >= 1) words.push(a); }); });
    words.sort(function (a, b) { return b.length - a.length; });
    var pattern = words.map(function (w) {
      return esc(w).replace(/[.*+?^${}()|[\]\\]/g, "\\$&").split("").join("\\s*");
    }).join("|");
    if (!pattern) return safe;
    return safe.replace(new RegExp("(" + pattern + ")", "gi"), "<mark>$1</mark>");
  }

  function splitSentences(s) {
    return s
      .replace(/\s*([①②③④⑤⑥⑦⑧⑨])\s*/g, "\n$1 ")
      .replace(/([.?!])\s+/g, "$1\n")
      .split("\n")
      .map(function (x) { return x.trim(); })
      .filter(Boolean);
  }

  function baseFilter(skip) {
    var ts = terms(state.q);
    return data.filter(function (it) {
      if (skip !== "ch" && state.ch !== "all" && it.channel !== state.ch) return false;
      if (skip !== "kind" && state.kind !== "all" && it.kind !== state.kind) return false;
      if (skip !== "cat" && state.cat !== "all" && it.category !== state.cat) return false;
      if (state.minv && !(it.views >= state.minv)) return false;
      if (state.fav && !favs.has(it.id)) return false;
      if (state.hidelow && it.low_info) return false;
      return matches(it, ts);
    });
  }

  function renderControls() {
    var chCount = {};
    baseFilter("ch").forEach(function (it) { chCount[it.channel] = (chCount[it.channel] || 0) + 1; });
    var channels = Array.from(new Set(data.map(function (d) { return d.channel; })));
    $("channels").innerHTML = btn("all", "전체 채널", state.ch === "all") +
      channels.map(function (c) { return btn(c, c + " <small>" + (chCount[c] || 0) + "</small>", state.ch === c); }).join("");

    $("kinds").innerHTML = KINDS.map(function (k) { return btn(k[0], k[1], state.kind === k[0]); }).join("");

    var catCount = {};
    var pool = baseFilter("cat");
    pool.forEach(function (it) { catCount[it.category] = (catCount[it.category] || 0) + 1; });
    $("cats").innerHTML = btn("all", "전체 <small>" + pool.length + "</small>", state.cat === "all") +
      CATEGORIES.map(function (c) {
        return btn(c, esc(c) + " <small>" + (catCount[c] || 0) + "</small>", state.cat === c);
      }).join("");

    $("q").value = state.q;
    $("sort").value = state.sort;
    $("minviews").value = String(state.minv);
    $("favonly").checked = state.fav;
    $("hidelow").checked = state.hidelow;
  }
  function btn(val, label, on) {
    return '<button type="button" data-v="' + esc(val) + '" class="' + (on ? "on" : "") + '">' + label + "</button>";
  }

  function titleScore(it, ts) {
    if (!ts.length) return 0;
    var t = it._title;
    var hits = 0;
    for (var i = 0; i < ts.length; i++) {
      if (ts[i].some(function (a) { return t.indexOf(a) !== -1; })) hits++;
    }
    if (hits === ts.length) return 2;
    return hits > 0 ? 1 : 0;
  }

  function sorted(list, ts) {
    var arr = list.slice();
    arr.sort(function (a, b) {
      if (a.low_info !== b.low_info) return a.low_info ? 1 : -1;
      if (ts && ts.length) {
        var sa = titleScore(a, ts), sb = titleScore(b, ts);
        if (sa !== sb) return sb - sa;
      }
      if (state.sort === "views") {
        var av = a.kind === "short" ? (a.views || 0) : -1;
        var bv = b.kind === "short" ? (b.views || 0) : -1;
        return bv - av;
      }
      if (state.sort === "new") {
        if (a.date !== b.date) return a.date < b.date ? 1 : -1;
        return a.start_sec - b.start_sec;
      }
      return a._i - b._i;
    });
    return arr;
  }

  function renderList() {
    var ts = terms(state.q);
    var list = sorted(baseFilter(), ts);
    $("count").textContent = list.length + "건";
    $("empty").hidden = list.length > 0;
    $("more").hidden = list.length <= shown;
    if (list.length > shown) {
      $("more").textContent = "더 보기 (" + shown + " / " + list.length + "건)";
    }
    $("list").innerHTML = list.slice(0, shown).map(function (it) {
      var meta = '<span class="kind k-' + it.kind + '">' + KIND_LABEL[it.kind] + "</span>" +
        "<span>" + esc(it.category) + "</span>";
      if (it.kind === "short" && it.views != null) meta += "<span>조회 " + fmtViews(it.views) + "</span>";
      if (it.date || it.kind === "live") {
        var dateLabel = it.date ? fmtDate(it.date) : "";
        if (it.kind === "live") dateLabel += (dateLabel ? " · " : "") + fmtTime(it.start_sec);
        if (dateLabel) meta += "<span>" + esc(dateLabel) + "</span>";
      }
      if (state.ch === "all" && it.channel.indexOf("이재호") === -1) meta += "<span>" + esc(it.channel) + "</span>";
      if (it.low_info) meta += '<span class="lowtag">정보 부족</span>';
      var sum = it.summary
        ? '<p class="summary">' + splitSentences(it.summary).map(function (s) { return "<span>" + highlight(s, ts) + "</span>"; }).join("") + "</p>"
        : "";
      var cqaHtml = "";
      if (it.comment_qas && it.comment_qas.length) {
        var openAttr = ts.length && it._cqaHay && ts.every(function (alts) { return alts.some(function (a) { return it._cqaHay.indexOf(a) !== -1; }); }) ? " open" : "";
        cqaHtml = '<details class="cqa"' + openAttr + '><summary>💬 원장님 댓글 Q&amp;A (' + it.comment_qas.length + '건)</summary>' +
          '<div class="cqa-list">' + it.comment_qas.map(function (c) {
            return '<div class="cqa-item"><div class="cqa-q"><strong>Q.</strong> ' + highlight(c.q, ts) + '</div>' +
              '<div class="cqa-a"><strong>A.</strong> ' + highlight(c.a, ts) + '</div></div>';
          }).join("") + '</div></details>';
      }
      var u = urlOf(it);
      var usUrl = ultrasoundUrl(it.title);
      var usHtml = usUrl ? '<a class="us-btn" href="' + esc(usUrl) + '" target="_blank" rel="noopener">🩻 초음파 사진</a>' : "";
      return '<li class="item' + (it.low_info ? " low" : "") + '">' +
        '<div class="meta">' + meta + "</div>" +
        '<h2><a href="' + esc(u) + '" target="_blank" rel="noopener">' + highlight(it.title, ts) + "</a></h2>" + sum + cqaHtml +
        '<div class="actions"><div class="act-links"><a class="go" href="' + esc(u) + '" target="_blank" rel="noopener">' +
        (it.video_id ? (it.kind === "live" ? "▶ 질문 시작 위치에서 보기" : "▶ 유튜브에서 보기") : "🔍 유튜브에서 검색") + "</a>" + usHtml + "</div>" +
        '<button class="fav' + (favs.has(it.id) ? " on" : "") + '" data-id="' + esc(it.id) + '" aria-label="즐겨찾기">' +
        (favs.has(it.id) ? "★" : "☆") + "</button></div></li>";
    }).join("");
  }

  function fmtDate(d) { return d ? d.replace(/-/g, ".") : ""; }

  function renderUpdated() {
    var el = $("updated");
    if (!el) return;
    var maxAll = "", maxLive = "";
    data.forEach(function (it) {
      var d = it.date || "";
      if (!/^\d{4}-\d{2}-\d{2}$/.test(d)) return;
      if (d > maxAll) maxAll = d;
      if (it.kind === "live" && d > maxLive) maxLive = d;
    });
    if (!maxAll) { el.hidden = true; return; }
    var text = "최신 <strong>" + esc(fmtDate(maxAll)) + "</strong> 영상까지 업데이트";
    if (maxLive && maxLive !== maxAll) {
      text += " · 라이브 " + esc(fmtDate(maxLive)) + "까지";
    }
    el.innerHTML = text;
    el.hidden = false;
  }

  function update(resetPage) {
    if (resetPage) shown = PAGE;
    writeURL();
    renderControls();
    renderList();
  }

  function bindRow(id, key) {
    $(id).addEventListener("click", function (e) {
      var b = e.target.closest("button");
      if (!b) return;
      state[key] = b.getAttribute("data-v");
      update(true);
    });
  }

  function init() {
    bindRow("channels", "ch");
    bindRow("kinds", "kind");
    bindRow("cats", "cat");
    var timer;
    $("q").addEventListener("input", function (e) {
      clearTimeout(timer);
      timer = setTimeout(function () { state.q = e.target.value; update(true); }, 150);
    });
    $("sort").addEventListener("change", function (e) { state.sort = e.target.value; update(true); });
    $("minviews").addEventListener("change", function (e) { state.minv = Number(e.target.value); update(true); });
    $("favonly").addEventListener("change", function (e) { state.fav = e.target.checked; update(true); });
    $("hidelow").addEventListener("change", function (e) { state.hidelow = e.target.checked; update(true); });
    $("more").addEventListener("click", function () { shown += PAGE; renderList(); });
    $("list").addEventListener("click", function (e) {
      var b = e.target.closest(".fav");
      if (!b) return;
      var id = b.getAttribute("data-id");
      if (favs.has(id)) favs.delete(id); else favs.add(id);
      saveFavs();
      b.classList.toggle("on");
      b.textContent = favs.has(id) ? "★" : "☆";
    });

    function loadData(bustCache) {
      var btn = $("refresh");
      if (btn) { btn.disabled = true; btn.textContent = "불러오는 중..."; }
      var url = "data/videos.json" + (bustCache ? "?t=" + Date.now() : "");
      fetch(url, { cache: "no-store" })
        .then(function (r) { return r.json(); })
        .then(function (rows) {
          data = rows.filter(function (r) { return r.status === "published"; });
          data.forEach(function (it, i) {
            it._i = i;
            it._title = compact(it.title);
            var cqaText = (it.comment_qas || []).map(function (c) { return c.q + " " + c.a; }).join(" ");
            it._cqaHay = compact(cqaText);
            it._hay = compact(it.title + " " + it.summary + " " + (it.tags || []).join(" ") + " " + cqaText);
          });
          renderUpdated();
          update(false);
        })
        .catch(function () {
          $("empty").hidden = false;
          $("empty").textContent = "데이터를 불러오지 못했습니다. 새로고침해 주세요.";
        })
        .finally(function () {
          if (btn) { btn.disabled = false; btn.textContent = "↻ 새로고침"; }
        });
    }

    if ($("refresh")) {
      $("refresh").addEventListener("click", function () { loadData(true); });
    }
    loadData(false);

    if ("serviceWorker" in navigator) navigator.serviceWorker.register("sw.js").catch(function () {});
  }

  init();
})();
