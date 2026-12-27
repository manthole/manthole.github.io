/* Effets communs du site (kit repris de la page Actus).
   - Les éléments [data-reveal] apparaissent en cascade quand ils entrent à l'écran.
   - Sans JavaScript, ou si l'utilisateur réduit les animations, tout est visible d'emblée.
   Chargé dans <head> pour poser la classe fx-js avant le premier affichage (pas de clignotement). */
(function () {
  "use strict";
  var root = document.documentElement;
  var reduce = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  if (!reduce && "IntersectionObserver" in window) root.classList.add("fx-js");

  /* Téléphone : barre de navigation en bas de l'écran, à portée de pouce (css/cyber.css la masque
     ailleurs). Le menu ☰ garde toutes les pages. */
  var TABS = [
    ["/", ["Accueil", "Home", "Inicio", "Início", "Start", "Главная"], "M3 11.5 12 4l9 7.5M5.5 9.8V20h13V9.8"],
    ["/posts/", ["Exercices", "Exercises", "Ejercicios", "Exercícios", "Übungen", "Задания"], "M5 4h11a3 3 0 0 1 3 3v13H8a3 3 0 0 1-3-3zM5 17a3 3 0 0 1 3-3h11M9 8h6"],
    ["/tools/", ["Outils", "Tools", "Útiles", "Utilitários", "Tools", "Утилиты"], "M14.5 6.5a4 4 0 0 0-5.3 5L4 16.7l3.3 3.3 5.2-5.2a4 4 0 0 0 5-5.3l-2.6 2.6-2.6-.7-.7-2.6z"],
    ["/news/", ["Actus", "News", "Noticias", "Notícias", "News", "Новости"], "M4 5h13v14H6a2 2 0 0 1-2-2zM17 9h3v8a2 2 0 0 1-2 2h-1M7 9h7M7 12.5h7M7 16h4"],
    ["/geopolitics/", ["Géo", "Geo", "Geo", "Geo", "Geo", "Гео"], "M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18zM3 12h18M12 3c3 3 3 15 0 18M12 3c-3 3-3 15 0 18"]
  ];
  var LANGS = ["fr", "en", "es", "pt", "de", "ru"];
  function tabbar() {
    var nav = document.createElement("nav");
    nav.className = "tabbar";
    nav.setAttribute("aria-label", "Navigation");
    var here = location.pathname;
    if (here.indexOf("/explain/") === 0) here = "/posts/";
    nav.innerHTML = TABS.map(function (t) {
      var on = t[0] === "/" ? here === "/" : here.indexOf(t[0]) === 0;
      return '<a href="' + t[0] + '"' + (on ? ' aria-current="page"' : "") + '><svg viewBox="0 0 24 24" aria-hidden="true"><path d="' + t[2] + '"/></svg>' +
        t[1].map(function (w, i) { return '<span lang="' + LANGS[i] + '">' + w + "</span>"; }).join("") + "</a>";
    }).join("");
    document.body.appendChild(nav);
  }

  function init() {
    tabbar();
    var els = Array.prototype.slice.call(document.querySelectorAll("[data-reveal]"));
    // délai en cascade selon le rang parmi les éléments révélés du même parent (style posé
    // par le CSSOM : autorisé par la CSP, contrairement à un attribut style="")
    var rank = new Map();
    els.forEach(function (el) {
      var i = rank.get(el.parentNode) || 0;
      rank.set(el.parentNode, i + 1);
      el.style.setProperty("--d", Math.min(i, 8) * 70 + "ms");
    });
    if (!root.classList.contains("fx-js")) {
      els.forEach(function (el) { el.classList.add("is-in"); });
    } else {
      var io = new IntersectionObserver(function (entries) {
        entries.forEach(function (e) {
          if (e.isIntersecting) {
            e.target.classList.add("is-in");
            io.unobserve(e.target);
          }
        });
      }, { rootMargin: "0px 0px -6% 0px", threshold: 0.06 });
      els.forEach(function (el) { io.observe(el); });
    }

    // page 404 : affiche le chemin demandé (texte brut, jamais interprété comme du HTML)
    var p = document.querySelector("[data-path]");
    if (p) {
      var path = location.pathname;
      try { path = decodeURIComponent(path); } catch (err) { /* chemin mal encodé : affiché tel quel */ }
      p.textContent = path.slice(0, 120);
    }
  }

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init);
  else init();
})();
