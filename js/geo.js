/* Page Géopolitique : filtre des faits par région du monde.
   Sans JavaScript, la barre de filtres reste masquée et tous les faits sont affichés. */
(function () {
  document.documentElement.classList.add("geo-js");
  document.addEventListener("click", function (e) {
    var button = e.target.closest("[data-geo-region]");
    if (!button) return;
    var region = button.getAttribute("data-geo-region");
    var buttons = document.querySelectorAll("[data-geo-region]");
    for (var i = 0; i < buttons.length; i++) {
      buttons[i].setAttribute("aria-pressed", buttons[i] === button ? "true" : "false");
    }
    var rows = document.querySelectorAll(".geo-list > li[data-region]");
    for (var j = 0; j < rows.length; j++) {
      rows[j].hidden = region !== "all" && rows[j].getAttribute("data-region") !== region;
    }
  });
})();
