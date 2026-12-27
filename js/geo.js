/* Page Géopolitique : période (semaine, mois, année) et filtres par catégorie et par région, combinables.
   Sans JavaScript, les boutons restent masqués et tous les faits sont affichés, par période et par catégorie.
   Adresses directes : /geopolitics/#mois et /geopolitics/#annee. */
(function () {
  "use strict";
  document.documentElement.classList.add("geo-js");
  var chosen = { cat: "all", region: "all" };

  var panels = Array.prototype.slice.call(document.querySelectorAll(".geo-panel"));
  if (!panels.length) return;

  function active() { return document.querySelector(".geo-panel.is-active") || panels[0]; }

  function show(period) {
    panels.forEach(function (p) { p.classList.toggle("is-active", p.getAttribute("data-period") === period); });
    each("[data-geo-period]", function (b) {
      b.setAttribute("aria-pressed", b.getAttribute("data-geo-period") === period ? "true" : "false");
    });
    apply();
  }

  function each(selector, fn) { Array.prototype.forEach.call(document.querySelectorAll(selector), fn); }

  function apply() {
    var shown = 0;
    var counts = { cat: { all: 0 }, region: { all: 0 } };
    var panel = active();
    Array.prototype.forEach.call(panel.querySelectorAll(".geo-cat"), function (section) {
      var cat = section.getAttribute("data-cat");
      var catOk = chosen.cat === "all" || chosen.cat === cat;
      var visible = 0;
      Array.prototype.forEach.call(section.querySelectorAll(".geo-row"), function (row) {
        var region = row.getAttribute("data-region");
        var regionOk = chosen.region === "all" || chosen.region === region;
        // chaque rangée compte ce que donnerait un clic, compte tenu du choix fait dans l'autre
        if (regionOk) { counts.cat[cat] = (counts.cat[cat] || 0) + 1; counts.cat.all++; }
        if (catOk) { counts.region[region] = (counts.region[region] || 0) + 1; counts.region.all++; }
        row.hidden = !regionOk;
        if (regionOk) visible++;
      });
      // une catégorie sans fait garde son message tant qu'aucune région n'est choisie
      section.hidden = !catOk || (visible === 0 && chosen.region !== "all");
      if (!section.hidden) shown++;
    });
    ["cat", "region"].forEach(function (group) {
      each("[data-geo-" + group + "]", function (b) {
        var key = b.getAttribute("data-geo-" + group);
        var n = counts[group][key] || 0;
        b.setAttribute("aria-pressed", key === chosen[group] ? "true" : "false");
        b.querySelector(".geo-chip__n").textContent = n;
        b.disabled = n === 0 && key !== chosen[group] && key !== "all";
      });
    });
    var none = panel.querySelector(".geo-none");
    if (none) none.hidden = shown > 0;
  }

  document.addEventListener("click", function (e) {
    var tab = e.target.closest("[data-geo-period]");
    if (tab) {
      show(tab.getAttribute("data-geo-period"));
      history.replaceState(null, "", location.pathname + location.search + (active() === panels[0] ? "" : "#" + active().id));
      return;
    }
    var b = e.target.closest("[data-geo-cat], [data-geo-region]");
    if (!b) return;
    var group = b.hasAttribute("data-geo-cat") ? "cat" : "region";
    var key = b.getAttribute("data-geo-" + group);
    chosen[group] = chosen[group] === key ? "all" : key; // un second clic retire le filtre
    apply();
  });

  // le script est chargé en « defer » : la page est déjà lue
  var target = document.getElementById(location.hash.slice(1) || "_");
  var start = target && target.classList.contains("geo-panel") ? target : panels[0];
  show(start.getAttribute("data-period"));
})();
