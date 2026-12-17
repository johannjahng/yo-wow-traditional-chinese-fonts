(function () {
  "use strict";

  var Yo = window.Yo;
  var D = Yo.data;
  var P = JSON.parse(document.getElementById("yo-preview").textContent);
  var langSelect = document.getElementById("game-lang");
  var sameBox = document.getElementById("same");
  var slotsBox = document.getElementById("slots");
  var rowTemplate = document.getElementById("slot-row");
  var scene = document.getElementById("scene");
  var families = Object.keys(D.fonts);
  var COMPONENT = { title: "title", heading: "title", body: "body", objectives: "body", reward: "body", buttons: "buttons", chat: "chat", tooltip: "tooltip", damage: "damage", names: "names", counts: "counts" };

  var state = { lang: langSelect.value, same: true, all: [families[0], firstWeight(families[0])], slots: {} };

  function firstWeight(family) { return Object.keys(D.fonts[family].weights)[0]; }

  function slotsOf(lang) { return D.slots[lang]; }
  function targetOf(lang, slot) { return D.previewFile[lang][slot]; }

  // A family can fill a part if the preview has its font for that part's game file. For "every
  // part", it fills the parts it can and leaves the rest to the game.
  function weightsFor(family, targets) {
    return Object.keys(D.fonts[family].weights).filter(function (w) {
      return targets.some(function (t) { return D.fonts[family].weights[w].previews[t]; });
    });
  }

  function pickOf(slot) { return state.same ? state.all : (state.slots[slot] || ["", ""]); }

  function choice() {
    var out = {};
    D.targets.forEach(function (t) {
      var pick = pickOf(D.slotOf[state.lang][t]);
      if (pick && pick[0]) out[t] = pick;
    });
    return out;
  }
  window.YoCustomChoice = choice;

  function fillFamilySelect(select, targets, value) {
    select.textContent = "";
    var none = document.createElement("option");
    none.value = "";
    none.textContent = P.default;
    select.appendChild(none);
    Object.keys(P.groups).forEach(function (group) {
      var optgroup = document.createElement("optgroup");
      optgroup.label = P.groups[group];
      families.forEach(function (f) {
        if (D.fonts[f].group !== group) return;
        var option = document.createElement("option");
        option.value = f;
        option.textContent = D.fonts[f].name;
        option.disabled = weightsFor(f, targets).length === 0;
        optgroup.appendChild(option);
      });
      select.appendChild(optgroup);
    });
    select.value = value || "";
  }

  function fillWeightSelect(select, family, targets, value) {
    select.textContent = "";
    var weights = family ? weightsFor(family, targets) : [];
    weights.forEach(function (w) {
      var option = document.createElement("option");
      option.value = w;
      option.textContent = P.weights[w] || w;
      select.appendChild(option);
    });
    select.disabled = weights.length < 2;
    select.value = weights.indexOf(value) >= 0 ? value : (weights[0] || "");
    return select.value;
  }

  function buildRows() {
    slotsBox.textContent = "";
    var lang = state.lang;
    var rows = state.same ? [["*", slotsOf(lang).map(function (s) { return targetOf(lang, s); })]]
      : slotsOf(lang).map(function (s) { return [s, [targetOf(lang, s)]]; });
    rows.forEach(function (row) {
      var slot = row[0];
      var targets = row[1];
      var node = rowTemplate.content.firstElementChild.cloneNode(true);
      node.querySelector(".slot-label").textContent = slot === "*" ? P.all : P.labels[lang][slot];
      node.querySelector(".slot-files").textContent = slot === "*" ? "" : P.filesLabel.replace("{0}", P.files[lang][slot].join("、"));
      var familySelect = node.querySelector(".slot-family");
      var weightSelect = node.querySelector(".slot-weight");
      var pick = slot === "*" ? state.all : pickOf(slot);
      if (pick[0] && !weightsFor(pick[0], targets).length) pick = ["", ""];
      fillFamilySelect(familySelect, targets, pick[0]);
      pick = [pick[0], fillWeightSelect(weightSelect, pick[0], targets, pick[1])];
      store(slot, pick);
      familySelect.addEventListener("change", function () {
        store(slot, [familySelect.value, fillWeightSelect(weightSelect, familySelect.value, targets, pickOf(slot)[1])]);
        update();
      });
      weightSelect.addEventListener("change", function () { store(slot, [familySelect.value, weightSelect.value]); update(); });
      slotsBox.appendChild(node);
    });
  }

  function store(slot, pick) {
    if (slot === "*") state.all = pick;
    else state.slots[slot] = pick;
  }

  function fillText() {
    var s = D.samples[state.lang];
    scene.querySelectorAll("[data-c]").forEach(function (el) {
      var c = el.dataset.c;
      if (c === "chat") {
        el.textContent = "";
        s.chat.forEach(function (line) {
          var p = document.createElement("p");
          p.className = line[0];
          p.textContent = line[1];
          el.appendChild(p);
        });
        return;
      }
      var value = s[c];
      el.textContent = el.dataset.i !== undefined ? value[+el.dataset.i] : value;
    });
    scene.lang = { zhTW: "zh-TW", zhCN: "zh-CN", enUS: "en" }[state.lang];
  }

  function drawFonts() {
    scene.querySelectorAll("[data-c]").forEach(function (el) {
      var slot = D.componentSlot[state.lang][COMPONENT[el.dataset.c]];
      var pick = pickOf(slot);
      var file = pick[0] && D.fonts[pick[0]].weights[pick[1]] && D.fonts[pick[0]].weights[pick[1]].previews[targetOf(state.lang, slot)];
      el.style.fontFamily = file ? Yo.previewFont(file) + ", serif" : "";
    });
  }

  function writeHash() {
    var parts = ["lang=" + state.lang];
    if (state.same) parts.push("all=" + state.all.join(":"));
    else slotsOf(state.lang).forEach(function (s) { parts.push(s + "=" + pickOf(s).join(":")); });
    history.replaceState(null, "", "#" + parts.join("&"));
  }

  function readHash() {
    var params = {};
    location.hash.slice(1).split("&").forEach(function (kv) {
      var i = kv.indexOf("=");
      if (i > 0) params[kv.slice(0, i)] = decodeURIComponent(kv.slice(i + 1));
    });
    function pick(value) {
      var p = (value || "").split(":");
      return D.fonts[p[0]] && D.fonts[p[0]].weights[p[1]] ? p : p[0] === "" ? ["", ""] : null;
    }
    if (D.slots[params.lang]) state.lang = params.lang;
    if (params.all && pick(params.all)) {
      state.same = true;
      state.all = pick(params.all);
      // A font that can't fill this client language's parts (one with Latin letters only) opens in
      // a client language it can fill.
      var usable = function (lang) {
        return !state.all[0] || weightsFor(state.all[0], slotsOf(lang).map(function (s) { return targetOf(lang, s); })).length;
      };
      if (!params.lang && !usable(state.lang)) state.lang = Object.keys(D.slots).filter(usable)[0] || state.lang;
    }
    langSelect.value = state.lang;
    var any = false;
    slotsOf(state.lang).forEach(function (s) {
      if (params[s] !== undefined && pick(params[s])) { state.slots[s] = pick(params[s]); any = true; }
    });
    if (any && !params.all) state.same = false;
    sameBox.checked = state.same;
  }

  function update() {
    drawFonts();
    writeHash();
    Yo.renderAll();
  }

  langSelect.addEventListener("change", function () {
    var old = state.lang;
    state.lang = langSelect.value;
    slotsOf(state.lang).forEach(function (s) {
      if (!state.slots[s]) state.slots[s] = state.slots[slotsOf(old)[0]] || state.all;
    });
    buildRows();
    fillText();
    update();
  });
  sameBox.addEventListener("change", function () {
    if (sameBox.checked) state.all = (state.slots[slotsOf(state.lang)[0]] || state.all).slice();
    else slotsOf(state.lang).forEach(function (s) { state.slots[s] = state.all.slice(); });
    state.same = sameBox.checked;
    buildRows();
    update();
  });

  readHash();
  buildRows();
  fillText();
  update();
})();
