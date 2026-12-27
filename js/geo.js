/* Page Géopolitique : filtres par catégorie et par région, combinables.
   Sans JavaScript, les filtres restent masqués et tous les faits sont affichés, par catégorie. */
(function () {
  "use strict";
  document.documentElement.classList.add("geo-js");
  var chosen = { cat: "all", region: "all" };

  function each(selector, fn) { Array.prototype.forEach.call(document.querySelectorAll(selector), fn); }

  function apply() {
    var shown = 0;
    var counts = { cat: { all: 0 }, region: { all: 0 } };
    each(".geo-cat", function (section) {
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
    var none = document.getElementById("geo-none");
    if (none) none.hidden = shown > 0;
  }

  document.addEventListener("click", function (e) {
    var b = e.target.closest("[data-geo-cat], [data-geo-region]");
    if (!b) return;
    var group = b.hasAttribute("data-geo-cat") ? "cat" : "region";
    var key = b.getAttribute("data-geo-" + group);
    chosen[group] = chosen[group] === key ? "all" : key; // un second clic retire le filtre
    apply();
  });

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", apply);
  else apply();
})();
