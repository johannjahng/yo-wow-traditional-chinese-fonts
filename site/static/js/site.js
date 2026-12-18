(function () {
  "use strict";

  var dataElement = document.getElementById("yo-data");
  var D = dataElement ? JSON.parse(dataElement.textContent) : null;
  var scriptSrc = document.currentScript.src;
  var previewBase = scriptSrc.replace(/js\/site\.js(\?.*)?$/, "preview/");
  var flavor = "retail";
  try { flavor = localStorage.getItem("yo-flavor") || "retail"; } catch (e) {}

  // The command builder. It mirrors src/yo_wow_fonts/engine.py and catalog.py, which build the
  // same commands for the static pages.
  function quote(text) { return "'" + String(text).replace(/'/g, "''") + "'"; }

  function array(rows) {
    var items = rows.map(function (row) {
      return "(" + row.map(function (c) { return typeof c === "number" ? String(c) : quote(c); }).join(", ") + ")";
    }).join(", ");
    return (rows.length === 1 ? "@(," : "@(") + items + ")";
  }

  function plan(choice) {
    var downloads = [];
    var rows = [];
    var rowIndex = {};
    D.targets.forEach(function (target) {
      var pick = choice[target];
      if (!pick || !pick[0]) return;
      var font = D.fonts[pick[0]];
      var weight = font && font.weights[pick[1]];
      var source = weight && weight.targets[target];
      if (!source) return;
      var d = downloads.indexOf(source[0]);
      if (d < 0) { downloads.push(source[0]); d = downloads.length - 1; }
      var key = d + "|" + source[1];
      if (!(key in rowIndex)) { rowIndex[key] = rows.length; rows.push([d, source[1], []]); }
      rows[rowIndex[key]][2].push(target);
    });
    return { downloads: downloads.map(function (i) { return D.downloads[i]; }), rows: rows };
  }

  function install(flavorName, choice) {
    var p = plan(choice);
    if (!p.rows.length) return null;
    var kinds = {};
    p.rows.forEach(function (r) { if (r[1]) kinds[p.downloads[r[0]][4]] = true; });
    return D.heads[flavorName].install
      + "$yu = " + array(p.downloads.map(function (d) { return [d[0], d[1], d[2]]; })) + "; "
      + "$yx = " + array(p.rows.map(function (r) { return [r[0], r[1], r[2].join(" ")]; })) + "; "
      + D.bodies[Object.keys(kinds).sort().join(" ")];
  }

  function uninstall(flavorName) { return D.heads[flavorName].uninstall + D.bodies.uninstall; }

  function size(choice) {
    var total = plan(choice).downloads.reduce(function (sum, d) { return sum + d[3]; }, 0);
    var mb = total / 1000000;
    return D.text.download_size.replace("{0}", (mb >= 10 ? mb.toFixed(0) : mb.toFixed(1)) + " MB");
  }

  function cmdFile(command) {
    return [
      "@echo off",
      'set "YO_WOW_FONTS=%~f0"',
      "powershell.exe -NoProfile -Command \"$s = [IO.File]::ReadAllText($env:YO_WOW_FONTS, [Text.Encoding]::UTF8);"
        + " & ([scriptblock]::Create($s.Substring($s.IndexOf('#' + 'POWERSHELL'))))\"",
      "pause",
      "exit /b",
      "#POWERSHELL",
      command,
      ""
    ].join("\r\n");
  }

  function familyChoice(family, weight) {
    var choice = {};
    D.targets.forEach(function (t) { choice[t] = [family, weight]; });
    return choice;
  }

  // Preview fonts, loaded once each.
  var loaded = {};
  function previewFont(file) {
    var name = "YoP-" + file.replace(/\.woff2$/, "");
    if (!loaded[file] && window.FontFace) {
      loaded[file] = new FontFace(name, "url(" + previewBase + file + ")");
      document.fonts.add(loaded[file]);
      loaded[file].load().catch(function () {});
    }
    return '"' + name + '"';
  }

  // Command boxes.
  function commandOf(box) {
    var kind = box.dataset.kind;
    if (kind === "uninstall") return uninstall(flavor);
    if (kind === "install") return install(flavor, familyChoice(box.dataset.family, box.dataset.weight));
    if (kind === "custom" && window.YoCustomChoice) return install(flavor, window.YoCustomChoice());
    return null;
  }

  function renderBox(box) {
    if (!D) return;
    var text = commandOf(box);
    box.querySelectorAll(".tab").forEach(function (tab) {
      tab.setAttribute("aria-selected", tab.dataset.flavor === flavor ? "true" : "false");
    });
    box.querySelector("code").textContent = text || "";
    box.hidden = !text;
    var nothing = box.parentNode.querySelector(".nothing");
    if (nothing) nothing.hidden = !!text;
    var sizeLabel = box.querySelector(".cmd-size");
    if (box.dataset.kind === "install" && sizeLabel) sizeLabel.textContent = size(familyChoice(box.dataset.family, box.dataset.weight));
    if (box.dataset.kind === "custom") {
      var label = box.querySelector(".cmd-size");
      if (!label) {
        label = document.createElement("span");
        label.className = "cmd-size";
        box.querySelector(".cmd-actions").appendChild(label);
      }
      label.textContent = text ? size(window.YoCustomChoice()) : "";
    }
  }

  function renderAll() { document.querySelectorAll(".cmd").forEach(renderBox); }

  function setFlavor(name) {
    flavor = name;
    document.documentElement.dataset.flavor = name;
    try { localStorage.setItem("yo-flavor", name); } catch (e) {}
    renderAll();
  }

  // Show a short confirmation on a button. The button's own label is kept the first time, and a new
  // flash restarts the timer, so quick clicks in a row never leave the confirmation behind.
  function flash(button, text) {
    if (!button.dataset.label) button.dataset.label = button.textContent;
    button.textContent = text;
    button.classList.add("done");
    clearTimeout(button.yoFlash);
    button.yoFlash = setTimeout(function () {
      button.textContent = button.dataset.label;
      button.classList.remove("done");
    }, 1600);
  }

  function copy(text, button) {
    function fallback() {
      var area = document.createElement("textarea");
      area.value = text;
      document.body.appendChild(area);
      area.select();
      document.execCommand("copy");
      area.remove();
      flash(button, D.text.copied);
    }
    if (navigator.clipboard && window.isSecureContext) {
      navigator.clipboard.writeText(text).then(function () { flash(button, D.text.copied); }, fallback);
    } else {
      fallback();
    }
  }

  function fileName(box) {
    var kind = box.dataset.kind;
    var what = kind === "install" ? box.dataset.family + "-" + box.dataset.weight.toLowerCase() : kind === "uninstall" ? "remove" : "custom";
    return "yo-wow-fonts-" + what + "-" + flavor + ".cmd";
  }

  document.addEventListener("click", function (event) {
    var tab = event.target.closest(".cmd .tab");
    if (tab) { setFlavor(tab.dataset.flavor); return; }
    var box = event.target.closest(".cmd");
    if (box && event.target.closest(".copy")) { copy(commandOf(box), event.target.closest(".copy")); return; }
    if (box && event.target.closest(".download")) {
      var blob = new Blob([cmdFile(commandOf(box))], { type: "application/octet-stream" });
      var link = document.createElement("a");
      link.href = URL.createObjectURL(blob);
      link.download = fileName(box);
      document.body.appendChild(link);
      link.click();
      setTimeout(function () { URL.revokeObjectURL(link.href); link.remove(); }, 1000);
      return;
    }
    var chip = event.target.closest(".font-card .chip[data-weight]");
    if (chip) {
      var card = chip.closest(".font-card");
      card.querySelectorAll(".chip[data-weight]").forEach(function (c) { c.setAttribute("aria-pressed", c === chip ? "true" : "false"); });
      setWeight(card, chip.dataset.weight);
    }
  });

  // Font cards: the samples use the preview fonts of the chosen weight, loaded when they come near.
  function setWeight(card, weight) {
    card.dataset.weight = weight;
    var box = card.querySelector(".cmd");
    box.dataset.weight = weight;
    renderBox(box);
    var link = card.querySelector(".to-preview");
    if (link) link.href = link.href.replace(/#.*$/, "") + "#all=" + card.dataset.family + ":" + weight;
    if (card.dataset.seen) drawSamples(card);
  }

  function drawSamples(card) {
    var font = D.fonts[card.dataset.family];
    var weight = card.dataset.weight || Object.keys(font.weights)[0];
    card.querySelectorAll(".sample").forEach(function (sample) {
      var text = sample.querySelector(".sample-text");
      if (!text.dataset.text) text.dataset.text = text.textContent;
      var file = font.weights[weight].previews[sample.dataset.target];
      sample.classList.toggle("none", !file);
      text.textContent = file ? text.dataset.text : D.text.sample_none;
      text.style.fontFamily = file ? previewFont(file) + ", serif" : "";
    });
  }

  var cards = document.querySelectorAll(".font-card");
  if (cards.length && D) {
    var watcher = "IntersectionObserver" in window ? new IntersectionObserver(function (entries) {
      entries.forEach(function (entry) {
        if (!entry.isIntersecting) return;
        entry.target.dataset.seen = "1";
        drawSamples(entry.target);
        watcher.unobserve(entry.target);
      });
    }, { rootMargin: "800px 0px" }) : null;
    cards.forEach(function (card) {
      if (watcher) watcher.observe(card);
      else { card.dataset.seen = "1"; drawSamples(card); }
    });
  }

  // Table of contents: mark the section on screen, and open it as a drawer on narrow screens.
  var toc = document.getElementById("toc");
  if (toc) {
    var links = Array.prototype.slice.call(toc.querySelectorAll('a[href^="#"]'));
    var targets = links.map(function (a) { return document.getElementById(decodeURIComponent(a.hash.slice(1))); });
    var ticking = false;
    function spy() {
      ticking = false;
      var current = -1;
      targets.forEach(function (el, i) { if (el && el.getBoundingClientRect().top <= 110) current = i; });
      links.forEach(function (a, i) { a.classList.toggle("active", i === current); });
      var active = links[current];
      if (active && getComputedStyle(toc).position === "sticky") {
        var top = active.offsetTop - toc.clientHeight / 2;
        if (Math.abs(toc.scrollTop - top) > toc.clientHeight / 3) toc.scrollTop = top;
      }
    }
    window.addEventListener("scroll", function () { if (!ticking) { ticking = true; requestAnimationFrame(spy); } }, { passive: true });
    spy();
    var toggle = document.querySelector(".toc-toggle");
    if (toggle) {
      toggle.hidden = false;
      toggle.addEventListener("click", function () {
        var open = toc.classList.toggle("open");
        toggle.setAttribute("aria-expanded", open ? "true" : "false");
      });
      toc.addEventListener("click", function (event) {
        if (event.target.closest("a")) { toc.classList.remove("open"); toggle.setAttribute("aria-expanded", "false"); }
      });
    }
  }

  // Language links keep the place on the page, and the choice is remembered.
  document.querySelectorAll(".langs a").forEach(function (a) {
    a.addEventListener("click", function () {
      try { localStorage.setItem("yo-lang", a.dataset.lang); } catch (e) {}
      if (location.hash) a.href = a.href.replace(/#.*$/, "") + location.hash;
    });
  });

  window.Yo = { install: install, uninstall: uninstall, plan: plan, size: size, cmdFile: cmdFile, previewFont: previewFont, renderAll: renderAll, data: D };
  if (D) renderAll();
})();
