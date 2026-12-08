/* Explications interactives : schéma de séquence pas à pas, simulateur d'injection SQL,
   calculateur de cassage Kerberos. Sans JavaScript, toutes les étapes restent visibles.
   Textes affichés en 5 langues : un <span lang> par langue, masqués par css/cyber.css. */
(function () {
  "use strict";

  function esc(s) {
    return String(s).replace(/[&<>"']/g, function (c) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c];
    });
  }
  var LANGS = ["fr", "en", "es", "pt", "de", "ru"];
  /* t : { fr: "…", en: "…", … } ; vars : remplacées dans {nom} (valeurs échappées) */
  function T(t, vars) {
    return LANGS.map(function (l) {
      var s = t[l] || t.en;
      Object.keys(vars || {}).forEach(function (k) { s = s.split("{" + k + "}").join(vars[k]); });
      return '<span lang="' + l + '">' + s + "</span>";
    }).join("");
  }

  /* ------------------------------------------------------------ pas à pas */
  function stepper(root) {
    root.classList.add("ex-js");
    var panels = Array.prototype.slice.call(root.querySelectorAll(".ex-panel"));
    var msgs = Array.prototype.slice.call(root.querySelectorAll(".seq__msg"));
    var total = panels.length;
    var cur = 1, timer = null;
    var dots = root.querySelector(".ex-dots");
    var btnPrev = root.querySelector('[data-ex="prev"]');
    var btnNext = root.querySelector('[data-ex="next"]');
    var btnPlay = root.querySelector('[data-ex="play"]');
    for (var i = 1; i <= total; i++) {
      var d = document.createElement("button");
      d.type = "button";
      d.className = "ex-dot";
      d.setAttribute("data-go", String(i));
      d.setAttribute("aria-label", String(i) + " / " + total);
      dots.appendChild(d);
    }
    function show(n) {
      cur = Math.max(1, Math.min(total, n));
      msgs.forEach(function (m) {
        var s = +m.getAttribute("data-step");
        m.classList.toggle("is-past", s < cur);
        m.classList.toggle("is-current", s === cur);
        m.classList.toggle("is-future", s > cur);
      });
      panels.forEach(function (p) { p.classList.toggle("is-current", +p.getAttribute("data-step") === cur); });
      Array.prototype.forEach.call(dots.children, function (d, k) {
        d.classList.toggle("is-current", k + 1 === cur);
        d.setAttribute("aria-current", k + 1 === cur ? "step" : "false");
      });
      btnPrev.disabled = cur === 1;
      btnNext.disabled = cur === total;
    }
    function stop() {
      if (timer) { clearInterval(timer); timer = null; }
      root.classList.remove("is-playing");
      btnPlay.setAttribute("aria-pressed", "false");
    }
    function play() {
      if (timer) { stop(); return; }
      if (cur === total) show(1);
      root.classList.add("is-playing");
      btnPlay.setAttribute("aria-pressed", "true");
      timer = setInterval(function () {
        if (cur >= total) { stop(); return; }
        show(cur + 1);
      }, 3200);
    }
    root.addEventListener("click", function (e) {
      var b = e.target.closest("button");
      if (!b || !root.contains(b)) return;
      if (b === btnPrev) { stop(); show(cur - 1); }
      else if (b === btnNext) { stop(); show(cur + 1); }
      else if (b === btnPlay) { play(); }
      else if (b.hasAttribute("data-go")) { stop(); show(+b.getAttribute("data-go")); }
    });
    root.addEventListener("keydown", function (e) {
      if (e.target.closest("input, textarea, select")) return;
      if (e.key === "ArrowRight") { stop(); show(cur + 1); e.preventDefault(); }
      if (e.key === "ArrowLeft") { stop(); show(cur - 1); e.preventDefault(); }
    });
    show(1);
  }

  /* ------------------------------------------------------------ simulateur SQL */
  var USERS = [
    { username: "admin", password: "Adm!n-2026" },
    { username: "alice", password: "s3cret!" },
    { username: "bob", password: "hunter2" }
  ];
  var KW = { SELECT: 1, FROM: 1, WHERE: 1, AND: 1, OR: 1, NOT: 1, UNION: 1, DROP: 1, INSERT: 1, UPDATE: 1, DELETE: 1 };
  var MSG = {
    unterminated: { fr: "chaîne de caractères non terminée", en: "unterminated string", es: "cadena sin terminar", pt: "cadeia de caracteres não terminada", de: "nicht abgeschlossene Zeichenkette", ru: "незакрытая строка" },
    near: { fr: "syntaxe invalide près de « {t} »", en: "syntax error near “{t}”", es: "error de sintaxis cerca de «{t}»", pt: "erro de sintaxe perto de «{t}»", de: "Syntaxfehler bei „{t}“", ru: "синтаксическая ошибка рядом с «{t}»" },
    column: { fr: "colonne inconnue « {t} »", en: "unknown column “{t}”", es: "columna desconocida «{t}»", pt: "coluna desconhecida «{t}»", de: "unbekannte Spalte „{t}“", ru: "неизвестный столбец «{t}»" },
    unsupported: { fr: "« {t} » n'est pas simulé dans cette démonstration", en: "“{t}” is not simulated in this demo", es: "«{t}» no se simula en esta demostración", pt: "«{t}» não é simulado nesta demonstração", de: "„{t}“ wird in dieser Demo nicht simuliert", ru: "«{t}» в этой демонстрации не симулируется" },
    one: { fr: "Connecté en tant que <strong>{u}</strong>.", en: "Logged in as <strong>{u}</strong>.", es: "Sesión iniciada como <strong>{u}</strong>.", pt: "Sessão iniciada como <strong>{u}</strong>.", de: "Angemeldet als <strong>{u}</strong>.", ru: "Выполнен вход как <strong>{u}</strong>." },
    many: { fr: "{n} lignes renvoyées : l'application connecte le premier compte, <strong>{u}</strong>, sans connaître son mot de passe.", en: "{n} rows returned: the application logs in the first account, <strong>{u}</strong>, without knowing its password.", es: "{n} filas devueltas: la aplicación inicia sesión con la primera cuenta, <strong>{u}</strong>, sin conocer su contraseña.", pt: "{n} linhas devolvidas: a aplicação inicia sessão com a primeira conta, <strong>{u}</strong>, sem conhecer a palavra-passe.", de: "{n} Zeilen zurückgegeben: Die Anwendung meldet das erste Konto an, <strong>{u}</strong>, ohne dessen Passwort zu kennen.", ru: "Возвращено строк: {n}. Приложение входит под первой учётной записью, <strong>{u}</strong>, не зная её пароля." },
    bypass: { fr: "Connecté en tant que <strong>{u}</strong> sans le bon mot de passe : la vérification a été court-circuitée.", en: "Logged in as <strong>{u}</strong> without the right password: the check was bypassed.", es: "Sesión iniciada como <strong>{u}</strong> sin la contraseña correcta: la comprobación se ha saltado.", pt: "Sessão iniciada como <strong>{u}</strong> sem a palavra-passe certa: a verificação foi contornada.", de: "Angemeldet als <strong>{u}</strong> ohne das richtige Passwort: Die Prüfung wurde umgangen.", ru: "Выполнен вход как <strong>{u}</strong> без верного пароля: проверка обойдена." },
    none: { fr: "Aucune ligne renvoyée : connexion refusée.", en: "No row returned: login refused.", es: "Ninguna fila devuelta: acceso denegado.", pt: "Nenhuma linha devolvida: acesso recusado.", de: "Keine Zeile zurückgegeben: Anmeldung abgelehnt.", ru: "Ни одной строки: во входе отказано." },
    error: { fr: "Erreur SQL : {m}. Afficher ce message aide l'attaquant à ajuster sa saisie ; en production, on renvoie un message générique.", en: "SQL error: {m}. Showing this message helps the attacker tune the input; in production, return a generic message.", es: "Error SQL: {m}. Mostrar este mensaje ayuda al atacante a ajustar su entrada; en producción, se devuelve un mensaje genérico.", pt: "Erro SQL: {m}. Mostrar esta mensagem ajuda o atacante a ajustar a entrada; em produção, devolve-se uma mensagem genérica.", de: "SQL-Fehler: {m}. Diese Meldung hilft dem Angreifer, seine Eingabe anzupassen; in Produktion gibt man eine allgemeine Meldung zurück.", ru: "Ошибка SQL: {m}. Показ этого сообщения помогает атакующему подстроить ввод; в продакшене возвращают общее сообщение." },
    injected: { fr: "Ta saisie a changé la structure de la requête : {n} élément(s) en rouge sont interprétés comme du code SQL, plus comme des données.", en: "Your input changed the query's structure: {n} red element(s) are now interpreted as SQL code, no longer as data.", es: "Tu entrada ha cambiado la estructura de la consulta: {n} elemento(s) en rojo se interpretan como código SQL, ya no como datos.", pt: "A tua entrada mudou a estrutura da consulta: {n} elemento(s) a vermelho são interpretados como código SQL, já não como dados.", de: "Deine Eingabe hat die Struktur der Abfrage verändert: {n} rot markierte(s) Element(e) werden als SQL-Code interpretiert, nicht mehr als Daten.", ru: "Твой ввод изменил структуру запроса. Элементы, выделенные красным (их {n}), теперь читаются как SQL-код, а не как данные." },
    safe: { fr: "La saisie reste une donnée : elle est envoyée à part et ne peut pas modifier la requête.", en: "The input stays data: it is sent separately and cannot change the query.", es: "La entrada sigue siendo un dato: se envía aparte y no puede modificar la consulta.", pt: "A entrada continua a ser um dado: é enviada à parte e não pode modificar a consulta.", de: "Die Eingabe bleibt ein Datum: Sie wird separat gesendet und kann die Abfrage nicht verändern.", ru: "Ввод остаётся данными: он отправляется отдельно и не может изменить запрос." },
    params: { fr: "paramètres envoyés séparément", en: "parameters sent separately", es: "parámetros enviados por separado", pt: "parâmetros enviados à parte", de: "separat gesendete Parameter", ru: "параметры, отправленные отдельно" }
  };

  function tokenize(sql, mask) {
    var toks = [], i = 0, n = sql.length;
    while (i < n) {
      var c = sql[i];
      if (/\s/.test(c)) { i++; continue; }
      var start = i, type;
      if (c === "-" && sql[i + 1] === "-") { i = n; type = "com"; }
      else if (c === "'") {
        i++;
        while (true) {
          if (i >= n) throw { key: "unterminated" };
          if (sql[i] === "'" && sql[i + 1] === "'") { i += 2; continue; }
          if (sql[i] === "'") { i++; break; }
          i++;
        }
        type = "str";
      } else if (/[0-9]/.test(c)) { while (i < n && /[0-9.]/.test(sql[i])) i++; type = "num"; }
      else if (/[A-Za-z_]/.test(c)) {
        while (i < n && /[A-Za-z0-9_]/.test(sql[i])) i++;
        type = KW[sql.slice(start, i).toUpperCase()] ? "kw" : "id";
      } else if (c === "<" && sql[i + 1] === ">" || c === "!" && sql[i + 1] === "=") { i += 2; type = "op"; }
      else if ("=(),*;?".indexOf(c) >= 0) { i++; type = "op"; }
      else throw { key: "near", t: c };
      var text = sql.slice(start, i), user = false, inj = false;
      for (var k = start; k < i; k++) if (mask[k]) user = true;
      if (type === "str") inj = mask[start] || mask[i - 1];
      else inj = user;
      toks.push({ type: type, text: text, start: start, end: i, user: user, inj: inj });
    }
    return toks;
  }

  function evaluate(toks) {
    var t = toks.filter(function (x) { return x.type !== "com"; }), p = 0;
    function peek() { return t[p]; }
    function up(x) { return x && x.text.toUpperCase(); }
    function expect(word) {
      var x = t[p];
      if (!x || up(x) !== word) throw { key: "near", t: x ? x.text : "∅" };
      p++;
    }
    ["SELECT", "*", "FROM", "USERS", "WHERE"].forEach(expect);
    function primary() {
      var x = t[p];
      if (!x) throw { key: "near", t: "∅" };
      if (x.type === "str") { p++; var v = x.text.slice(1, -1).replace(/''/g, "'"); return function () { return v; }; }
      if (x.type === "num") { p++; return function () { return x.text; }; }
      if (x.type === "id") {
        p++;
        var col = x.text.toLowerCase();
        if (col !== "username" && col !== "password") throw { key: "column", t: x.text };
        return function (row) { return row[col]; };
      }
      if (x.text === "(") { p++; var e = orExpr(); if (!t[p] || t[p].text !== ")") throw { key: "near", t: t[p] ? t[p].text : "∅" }; p++; return e; }
      if (x.type === "kw" && !{ AND: 1, OR: 1, NOT: 1 }[up(x)]) throw { key: "unsupported", t: x.text };
      throw { key: "near", t: x.text };
    }
    function cmp() {
      var a = primary(), x = peek();
      if (x && (x.text === "=" || x.text === "<>" || x.text === "!=")) {
        p++;
        var b = primary(), op = x.text;
        return function (row) { var eq = String(a(row)) === String(b(row)); return op === "=" ? eq : !eq; };
      }
      return function (row) { var v = a(row); return v !== "" && v !== "0" && v !== false; };
    }
    function notExpr() { if (up(peek()) === "NOT") { p++; var e = notExpr(); return function (r) { return !e(r); }; } return cmp(); }
    function andExpr() { var e = notExpr(); while (up(peek()) === "AND") { p++; var a = e, b = notExpr(); e = (function (a, b) { return function (r) { return a(r) && b(r); }; })(a, b); } return e; }
    function orExpr() { var e = andExpr(); while (up(peek()) === "OR") { p++; var a = e, b = andExpr(); e = (function (a, b) { return function (r) { return a(r) || b(r); }; })(a, b); } return e; }
    var where = orExpr();
    if (p < t.length) {
      var x = t[p];
      if (x.type === "kw" || x.text === ";") throw { key: "unsupported", t: x.text };
      throw { key: "near", t: x.text };
    }
    return USERS.filter(function (r) { return !!where(r); });
  }

  function sqlsim(root) {
    root.classList.add("ex-js");
    var form = root.querySelector(".sqlsim__form");
    var u = root.querySelector('[name="sim-user"]');
    var pw = root.querySelector('[name="sim-pass"]');
    var out = root.querySelector(".sqlsim__query");
    var params = root.querySelector(".sqlsim__params");
    var res = root.querySelector(".sqlsim__result");
    var note = root.querySelector(".sqlsim__note");
    var mode = "vuln";
    function render() {
      var parts = mode === "vuln"
        ? [["SELECT * FROM users WHERE username = '", 0], [u.value, 1], ["' AND password = '", 0], [pw.value, 1], ["'", 0]]
        : [["SELECT * FROM users WHERE username = ? AND password = ?", 0]];
      var sql = "", mask = [];
      parts.forEach(function (pt) { sql += pt[0]; for (var k = 0; k < pt[0].length; k++) mask.push(pt[1]); });
      var html = "", rows = null, err = null, toks = [];
      try {
        toks = tokenize(sql, mask);
        if (mode === "vuln") rows = evaluate(toks);
        else rows = USERS.filter(function (r) { return r.username === u.value && r.password === pw.value; });
      } catch (e) { err = e; }
      if (toks.length) {
        var pos = 0;
        toks.forEach(function (tk) {
          html += esc(sql.slice(pos, tk.start));
          var cls = "t-" + tk.type + (tk.inj ? " t-inj" : tk.user ? " t-user" : "");
          html += '<span class="' + cls + '">' + esc(tk.text) + "</span>";
          pos = tk.end;
        });
        html += esc(sql.slice(pos));
      } else {
        html = esc(sql);
      }
      out.innerHTML = html;
      params.hidden = mode !== "params";
      if (mode === "params") {
        params.innerHTML = T(MSG.params) + ' : <span class="t-user">' + esc(JSON.stringify([u.value, pw.value])) + "</span>";
      }
      var injected = toks.filter(function (x) { return x.inj; }).length;
      var cls, msg;
      if (err) {
        var m = MSG[err.key] || MSG.near;
        cls = "warn";
        msg = LANGS.map(function (l) {
          var inner = (m[l] || m.en).split("{t}").join(esc(err.t || ""));
          return '<span lang="' + l + '">' + (MSG.error[l] || MSG.error.en).split("{m}").join(inner) + "</span>";
        }).join("");
      } else if (!rows.length) {
        cls = "ok"; msg = T(MSG.none);
      } else if (rows.length > 1) {
        cls = "bad"; msg = T(MSG.many, { n: rows.length, u: esc(rows[0].username) });
      } else {
        var legit = rows[0].username === u.value && rows[0].password === pw.value;
        cls = legit ? "ok" : "bad";
        msg = T(legit ? MSG.one : MSG.bypass, { u: esc(rows[0].username) });
      }
      res.className = "sqlsim__result sqlsim__result--" + cls;
      res.innerHTML = msg;
      note.innerHTML = mode === "params" ? T(MSG.safe) : injected ? T(MSG.injected, { n: injected }) : "";
      note.hidden = !note.innerHTML;
    }
    root.addEventListener("click", function (e) {
      var b = e.target.closest("[data-mode], [data-example]");
      if (!b) return;
      if (b.hasAttribute("data-mode")) {
        mode = b.getAttribute("data-mode");
        root.querySelectorAll("[data-mode]").forEach(function (x) { x.setAttribute("aria-pressed", x === b ? "true" : "false"); });
        root.classList.toggle("is-safe", mode === "params");
      } else {
        u.value = b.getAttribute("data-example");
        pw.value = b.getAttribute("data-pass") || "";
      }
      render();
    });
    form.addEventListener("input", render);
    form.addEventListener("submit", function (e) { e.preventDefault(); });
    render();
  }

  /* ------------------------------------------------------------ calculateur Kerberos */
  var UNITS = {
    fr: [["seconde", "secondes"], ["minute", "minutes"], ["heure", "heures"], ["jour", "jours"], ["an", "ans"]],
    en: [["second", "seconds"], ["minute", "minutes"], ["hour", "hours"], ["day", "days"], ["year", "years"]],
    es: [["segundo", "segundos"], ["minuto", "minutos"], ["hora", "horas"], ["día", "días"], ["año", "años"]],
    pt: [["segundo", "segundos"], ["minuto", "minutos"], ["hora", "horas"], ["dia", "dias"], ["ano", "anos"]],
    de: [["Sekunde", "Sekunden"], ["Minute", "Minuten"], ["Stunde", "Stunden"], ["Tag", "Tage"], ["Jahr", "Jahre"]],
    ru: [["с", "с"], ["мин", "мин"], ["ч", "ч"], ["дн.", "дн."], ["г.", "г."]]
  };
  var LOCALES = { fr: "fr-FR", en: "en-US", es: "es-ES", pt: "pt-PT", de: "de-DE", ru: "ru-RU" };
  var INSTANT = { fr: "moins d'une seconde", en: "under a second", es: "menos de un segundo", pt: "menos de um segundo", de: "unter einer Sekunde", ru: "меньше секунды" };
  var NEVER = { fr: "hors de portée (renouvelé tous les 30 jours)", en: "out of reach (rotated every 30 days)", es: "fuera de alcance (renovada cada 30 días)", pt: "fora de alcance (renovada a cada 30 dias)", de: "außer Reichweite (alle 30 Tage erneuert)", ru: "недостижимо (обновляется каждые 30 дней)" };
  var VERDICT = {
    bad: { fr: "Cassé : le compte de service tombe.", en: "Cracked: the service account falls.", es: "Roto: la cuenta de servicio cae.", pt: "Quebrado: a conta de serviço cai.", de: "Geknackt: Das Dienstkonto fällt.", ru: "Взломан: служебная учётная запись скомпрометирована." },
    warn: { fr: "Faisable avec du temps ou plusieurs cartes graphiques.", en: "Feasible with time or several GPUs.", es: "Factible con tiempo o varias tarjetas gráficas.", pt: "Viável com tempo ou várias placas gráficas.", de: "Machbar mit Zeit oder mehreren Grafikkarten.", ru: "Осуществимо при наличии времени или нескольких видеокарт." },
    ok: { fr: "Hors de portée en pratique.", en: "Out of reach in practice.", es: "Fuera de alcance en la práctica.", pt: "Fora de alcance na prática.", de: "Praktisch außer Reichweite.", ru: "На практике недостижимо." }
  };
  function duration(sec) {
    var steps = [[1, 0], [60, 1], [3600, 2], [86400, 3], [31557600, 4]];
    var u = 0;
    for (var i = 0; i < steps.length; i++) if (sec >= steps[i][0]) u = i;
    var v = sec / steps[u][0];
    return LANGS.map(function (l) {
      var txt;
      if (sec < 1) txt = INSTANT[l];
      else if (v >= 1e6) txt = "≈ 10<sup>" + Math.floor(Math.log10(v)) + "</sup> " + UNITS[l][u][1];
      else { var r = Math.round(v); txt = "≈ " + r.toLocaleString(LOCALES[l]) + " " + UNITS[l][u][r > 1 ? 1 : 0]; }
      return '<span lang="' + l + '">' + txt + "</span>";
    }).join("");
  }
  function kcalc(root) {
    root.classList.add("ex-js");
    var scenario = "dict", enc = "rc4";
    var RATE = { rc4: 1e9, aes: 1e6 };
    var time = root.querySelector(".kcalc__time");
    var bar = root.querySelector(".kcalc__bar span");
    var verdict = root.querySelector(".kcalc__verdict");
    function render() {
      /* dictionnaire + règles : ≈ 10^12 candidats ; rN : N caractères aléatoires parmi 95 */
      var space = scenario === "dict" ? 1e12 : Math.pow(95, +scenario.slice(1));
      var sec = scenario === "gmsa" ? Infinity : space / 2 / RATE[enc];
      time.innerHTML = sec === Infinity ? T(NEVER) : duration(sec);
      var year = 31557600;
      var level = sec < 86400 ? "bad" : sec < 100 * year ? "warn" : "ok";
      var frac = sec === Infinity ? 1 : Math.max(0.03, Math.min(1, (Math.log10(Math.max(sec, 1)) + 1) / 22));
      bar.style.width = (frac * 100).toFixed(1) + "%";
      root.setAttribute("data-level", level);
      verdict.innerHTML = T(VERDICT[level]);
    }
    root.addEventListener("click", function (e) {
      var b = e.target.closest("[data-scenario], [data-enc]");
      if (!b) return;
      var attr = b.hasAttribute("data-scenario") ? "data-scenario" : "data-enc";
      root.querySelectorAll("[" + attr + "]").forEach(function (x) { x.setAttribute("aria-pressed", x === b ? "true" : "false"); });
      if (attr === "data-scenario") scenario = b.getAttribute(attr); else enc = b.getAttribute(attr);
      render();
    });
    render();
  }

  /* ------------------------------------------------------------ calculateur de hachage des mots de passe
     Vitesses mesurées par hashcat 6.2.6 sur une RTX 4090 (gist Chick3nman). bcrypt : mesure au coût 5 (32 itérations),
     chaque +1 de coût double le travail. PBKDF2-HMAC-SHA256 : mesure à 999 itérations, ramenée à 600 000 (OWASP). */
  var PW_RATE = {
    md5: 164.1e9, sha1: 50.6387e9, ntlm: 288.5e9, sha256: 21.9755e9,
    pbkdf2: 8865.7e3 * 999 / 600000, bcrypt10: 184.0e3 * 32 / 1024, bcrypt12: 184.0e3 * 32 / 4096
  };
  var PW_SPACE = { top: 1e7, human: 1e12, r8: Math.pow(95, 8), r12: Math.pow(95, 12) };
  var PW_ACCOUNTS = 1e6;
  /* sel : imposé (absent pour NTLM, intégré pour bcrypt et PBKDF2), au choix pour les hachages rapides génériques */
  function pwSalted(algo, want) {
    if (algo === "ntlm") return false;
    if (algo === "pbkdf2" || algo === "bcrypt10" || algo === "bcrypt12") return true;
    return !!want;
  }
  /* one : temps moyen pour un compte (moitié de l'espace) ; all : tous les candidats contre toute la base */
  function pwCrack(algo, scen, wantSalt) {
    var rate = PW_RATE[algo], space = PW_SPACE[scen];
    if (!rate || !space) return null;
    var salted = pwSalted(algo, wantSalt);
    var one = space / 2 / rate, all = (salted ? PW_ACCOUNTS : 1) * space / rate;
    var year = 31557600;
    return { one: one, all: all, salted: salted, level: one < 86400 ? "bad" : one < 100 * year ? "warn" : "ok", rate: rate };
  }
  var PMSG = {
    rate: { fr: "Vitesse d'une carte graphique : {r} essais par seconde", en: "One graphics card's speed: {r} guesses per second", es: "Velocidad de una tarjeta gráfica: {r} intentos por segundo", pt: "Velocidade de uma placa gráfica: {r} tentativas por segundo", de: "Tempo einer Grafikkarte: {r} Versuche pro Sekunde", ru: "Скорость одной видеокарты: попыток в секунду — {r}" },
    all: { fr: "Toute la base, 1 million de comptes", en: "The whole database, 1 million accounts", es: "Toda la base, 1 millón de cuentas", pt: "Toda a base, 1 milhão de contas", de: "Die ganze Datenbank, 1 Million Konten", ru: "Вся база, 1 млн учётных записей" },
    noSalt: { fr: "Sans sel, un seul calcul par candidat teste tous les comptes à la fois : la base entière ne coûte pas plus cher qu'un compte. Deux comptes au même mot de passe ont aussi la même empreinte, et des tables précalculées existent pour ces hachages.", en: "Without salt, one computation per candidate tests every account at once: the whole database costs no more than one account. Two accounts with the same password also share the same hash, and precomputed tables exist for these hashes.", es: "Sin sal, un solo cálculo por candidato prueba todas las cuentas a la vez: la base entera no cuesta más que una cuenta. Dos cuentas con la misma contraseña tienen además la misma huella, y existen tablas precalculadas para estos hashes.", pt: "Sem sal, um único cálculo por candidato testa todas as contas ao mesmo tempo: a base inteira não custa mais do que uma conta. Duas contas com a mesma palavra-passe têm também a mesma impressão, e existem tabelas pré-calculadas para estes hashes.", de: "Ohne Salt prüft eine Berechnung pro Kandidat alle Konten auf einmal: Die ganze Datenbank kostet nicht mehr als ein Konto. Zwei Konten mit demselben Passwort haben zudem denselben Hash, und für diese Hashes gibt es vorberechnete Tabellen.", ru: "Без соли одно вычисление на кандидата проверяет сразу все учётные записи: вся база стоит не дороже одной. У двух записей с одинаковым паролем ещё и одинаковый хеш, а для таких хешей существуют заранее вычисленные таблицы." },
    ntlm: { fr: "NTLM n'a pas de sel et c'est un hachage rapide. En plus, dans un réseau Windows, l'empreinte suffit à s'authentifier sans connaître le mot de passe : c'est le pass-the-hash.", en: "NTLM has no salt and is a fast hash. Moreover, on a Windows network, the hash alone is enough to authenticate without knowing the password: that is pass-the-hash.", es: "NTLM no tiene sal y es un hash rápido. Además, en una red Windows, la huella basta para autenticarse sin conocer la contraseña: es el pass-the-hash.", pt: "O NTLM não tem sal e é um hash rápido. Além disso, numa rede Windows, a impressão basta para se autenticar sem conhecer a palavra-passe: é o pass-the-hash.", de: "NTLM hat kein Salt und ist ein schneller Hash. Zudem genügt im Windows-Netz der Hash allein zur Anmeldung, ohne das Passwort zu kennen: Das ist Pass-the-Hash.", ru: "У NTLM нет соли, и это быстрый хеш. Более того, в сети Windows для входа хватает самого хеша, пароль знать не нужно: это pass-the-hash." },
    builtin: { fr: "Le sel est intégré au format : un sel aléatoire différent pour chaque compte, stocké avec l'empreinte. Chaque compte doit être attaqué séparément.", en: "The salt is built into the format: a different random salt for each account, stored with the hash. Each account must be attacked separately.", es: "La sal está integrada en el formato: una sal aleatoria distinta para cada cuenta, guardada con la huella. Cada cuenta debe atacarse por separado.", pt: "O sal está integrado no formato: um sal aleatório diferente para cada conta, guardado com a impressão. Cada conta tem de ser atacada separadamente.", de: "Das Salt ist ins Format eingebaut: ein anderes zufälliges Salt für jedes Konto, mit dem Hash gespeichert. Jedes Konto muss einzeln angegriffen werden.", ru: "Соль встроена в формат: для каждой учётной записи своя случайная соль, хранится вместе с хешем. Каждую запись приходится атаковать отдельно." },
    weak: { fr: "Un hachage lent ne sauve pas un mot de passe de la liste des plus courants : il faut aussi refuser ces mots de passe à l'inscription.", en: "A slow hash does not save a password from the most-common list: such passwords must also be refused at sign-up.", es: "Un hash lento no salva una contraseña de la lista de las más comunes: también hay que rechazarlas en el registro.", pt: "Um hash lento não salva uma palavra-passe da lista das mais comuns: também é preciso recusá-las no registo.", de: "Ein langsamer Hash rettet kein Passwort aus der Liste der häufigsten: Solche Passwörter müssen auch bei der Registrierung abgelehnt werden.", ru: "Медленный хеш не спасёт пароль из списка самых распространённых: такие пароли надо ещё и запрещать при регистрации." }
  };
  function pwcalc(root) {
    root.classList.add("ex-js");
    var st = { algo: "md5", scen: "human", salt: "no" };
    var oneEl = root.querySelector(".kcalc__time");
    var allEl = root.querySelector(".pwcalc__all");
    var rateEl = root.querySelector(".pwcalc__rate");
    var bar = root.querySelector(".kcalc__bar span");
    var verdict = root.querySelector(".kcalc__verdict");
    var note = root.querySelector(".sqlsim__note");
    var saltBtns = root.querySelectorAll("[data-salt]");
    function render() {
      var r = pwCrack(st.algo, st.scen, st.salt === "yes");
      saltBtns.forEach(function (x) {
        var fixed = st.algo === "ntlm" || st.algo === "pbkdf2" || st.algo.indexOf("bcrypt") === 0;
        x.disabled = fixed;
        x.setAttribute("aria-pressed", (x.getAttribute("data-salt") === "yes") === r.salted ? "true" : "false");
      });
      rateEl.innerHTML = LANGS.map(function (l) {
        var n = r.rate >= 1e9 ? (r.rate / 1e9).toLocaleString(LOCALES[l], { maximumFractionDigits: 1 }) + " × 10<sup>9</sup>" : Math.round(r.rate).toLocaleString(LOCALES[l]);
        return '<span lang="' + l + '">' + PMSG.rate[l].replace("{r}", n) + "</span>";
      }).join("");
      oneEl.innerHTML = duration(r.one);
      allEl.innerHTML = T(PMSG.all) + " : " + duration(r.all);
      var frac = Math.max(0.03, Math.min(1, (Math.log10(Math.max(r.one, 1)) + 1) / 22));
      bar.style.width = (frac * 100).toFixed(1) + "%";
      root.setAttribute("data-level", r.level);
      verdict.innerHTML = T(VERDICT_PW[r.level]);
      var n = st.algo === "ntlm" ? PMSG.ntlm : !r.salted ? PMSG.noSalt : (st.scen === "top" && r.rate < 1e5) ? PMSG.weak : r.rate < 1e5 ? PMSG.builtin : null;
      note.innerHTML = n ? T(n) : "";
      note.hidden = !n;
    }
    root.addEventListener("click", function (e) {
      var b = e.target.closest("[data-algo], [data-pwscen], [data-salt]");
      if (!b || !root.contains(b) || b.disabled) return;
      var attr = b.hasAttribute("data-algo") ? "algo" : b.hasAttribute("data-pwscen") ? "pwscen" : "salt";
      root.querySelectorAll("[data-" + attr + "]").forEach(function (x) { x.setAttribute("aria-pressed", x === b ? "true" : "false"); });
      st[attr === "pwscen" ? "scen" : attr] = b.getAttribute("data-" + attr);
      render();
    });
    render();
  }
  var VERDICT_PW = {
    bad: { fr: "Retrouvé en moins d'une journée.", en: "Recovered in under a day.", es: "Recuperada en menos de un día.", pt: "Recuperada em menos de um dia.", de: "In weniger als einem Tag gefunden.", ru: "Восстановлен менее чем за сутки." },
    warn: { fr: "Faisable avec du temps ou plusieurs cartes graphiques.", en: "Feasible with time or several GPUs.", es: "Factible con tiempo o varias tarjetas gráficas.", pt: "Viável com tempo ou várias placas gráficas.", de: "Machbar mit Zeit oder mehreren Grafikkarten.", ru: "Осуществимо при наличии времени или нескольких видеокарт." },
    ok: { fr: "Hors de portée en pratique.", en: "Out of reach in practice.", es: "Fuera de alcance en la práctica.", pt: "Fora de alcance na prática.", de: "Praktisch außer Reichweite.", ru: "На практике недостижимо." }
  };

  /* ------------------------------------------------------------ simulateur relais NTLM / pass-the-hash
     Modèle logique : attaque (smb | ldap | adcs | pth) × défenses { llmnr, smb, ldap, epa, laps } (true = défense active). */
  var NMSG = {
    svc: { smb: { fr: "SMB (partage de fichiers)", en: "SMB (file share)", es: "SMB (recurso compartido)", pt: "SMB (partilha de ficheiros)", de: "SMB (Dateifreigabe)", ru: "SMB (общий ресурс)" },
           ldap: { fr: "LDAP (annuaire)", en: "LDAP (directory)", es: "LDAP (directorio)", pt: "LDAP (diretório)", de: "LDAP (Verzeichnis)", ru: "LDAP (каталог)" },
           adcs: { fr: "AD CS (inscription web)", en: "AD CS (web enrollment)", es: "AD CS (inscripción web)", pt: "AD CS (inscrição web)", de: "AD CS (Web-Registrierung)", ru: "AD CS (веб-регистрация)" } },
    poison: { fr: "la victime cherche <code>\\\\fichiers-old</code>, inconnu du DNS ; l'attaquant répond en LLMNR « c'est moi »", en: "the victim looks up <code>\\\\files-old</code>, unknown to DNS; the attacker answers over LLMNR \"that's me\"", es: "la víctima busca <code>\\\\archivos-old</code>, desconocido para el DNS; el atacante responde por LLMNR «soy yo»", pt: "a vítima procura <code>\\\\ficheiros-old</code>, desconhecido do DNS; o atacante responde por LLMNR «sou eu»", de: "das Opfer sucht <code>\\\\dateien-alt</code>, dem DNS unbekannt; der Angreifer antwortet per LLMNR „das bin ich“", ru: "жертва ищет <code>\\\\files-old</code>, которого нет в DNS; атакующий отвечает по LLMNR «это я»" },
    coerce: { fr: "LLMNR et NBT-NS coupés : plus de réponse empoisonnée. Reste à forcer une machine à s'authentifier (contrainte par appel RPC)", en: "LLMNR and NBT-NS off: no more poisoned answers. Forcing a machine to authenticate (coercion via an RPC call) remains", es: "LLMNR y NBT-NS desactivados: no más respuestas envenenadas. Queda forzar a una máquina a autenticarse (coerción por llamada RPC)", pt: "LLMNR e NBT-NS desligados: acabaram as respostas envenenadas. Resta forçar uma máquina a autenticar-se (coerção por chamada RPC)", de: "LLMNR und NBT-NS aus: keine vergifteten Antworten mehr. Bleibt, eine Maschine zur Anmeldung zu zwingen (Coercion per RPC-Aufruf)", ru: "LLMNR и NBT-NS отключены: отравленных ответов больше нет. Остаётся вынудить машину пройти аутентификацию (принуждение через RPC-вызов)" },
    relay: { fr: "l'attaquant ouvre une connexion vers {svc} et fait passer le défi à la victime, puis sa réponse à la cible", en: "the attacker opens a connection to {svc} and passes the challenge to the victim, then the victim's response to the target", es: "el atacante abre una conexión hacia {svc} y pasa el desafío a la víctima, luego su respuesta al objetivo", pt: "o atacante abre uma ligação para {svc} e passa o desafio à vítima, depois a resposta dela ao alvo", de: "der Angreifer öffnet eine Verbindung zu {svc} und reicht die Challenge an das Opfer weiter, dann dessen Antwort an das Ziel", ru: "атакующий открывает соединение с {svc}, передаёт вызов жертве, а затем её ответ цели" },
    dump: { fr: "l'attaquant, administrateur d'un poste compromis, lit en mémoire le hachage NT du compte administrateur local", en: "the attacker, admin of a compromised workstation, reads the local administrator account's NT hash from memory", es: "el atacante, administrador de un equipo comprometido, lee en memoria el hash NT de la cuenta de administrador local", pt: "o atacante, administrador de um posto comprometido, lê em memória o hash NT da conta de administrador local", de: "der Angreifer, Admin eines kompromittierten Rechners, liest den NT-Hash des lokalen Administratorkontos aus dem Speicher", ru: "атакующий, администратор скомпрометированного компьютера, читает из памяти NT-хеш учётной записи локального администратора" },
    reuse: { fr: "il répond lui-même au défi NTLM d'un autre poste avec ce hachage, sans connaître le mot de passe", en: "they answer another workstation's NTLM challenge themselves with that hash, without knowing the password", es: "responde él mismo al desafío NTLM de otro equipo con ese hash, sin conocer la contraseña", pt: "responde ele próprio ao desafio NTLM de outro posto com esse hash, sem conhecer a palavra-passe", de: "er beantwortet die NTLM-Challenge eines anderen Rechners selbst mit diesem Hash, ohne das Passwort zu kennen", ru: "он сам отвечает на NTLM-вызов другого компьютера этим хешем, не зная пароля" },
    lbl: { lure: { fr: "appât", en: "lure", es: "señuelo", pt: "isco", de: "Köder", ru: "приманка" }, path: { fr: "relais", en: "relay", es: "relé", pt: "retransmissão", de: "Relay", ru: "ретрансляция" }, steal: { fr: "vol", en: "theft", es: "robo", pt: "roubo", de: "Diebstahl", ru: "кража" }, use: { fr: "réutilisation", en: "reuse", es: "reutilización", pt: "reutilização", de: "Wiederverwendung", ru: "повторное использование" }, check: { fr: "contrôle de la cible", en: "target check", es: "control del objetivo", pt: "controlo do alvo", de: "Prüfung am Ziel", ru: "проверка на цели" } },
    chk: {
      sign: { fr: "signature SMB exigée : la session doit être signée avec une clé tirée du hachage de la victime, que l'attaquant n'a pas", en: "SMB signing required: the session must be signed with a key derived from the victim's hash, which the attacker lacks", es: "firma SMB exigida: la sesión debe firmarse con una clave derivada del hash de la víctima, que el atacante no tiene", pt: "assinatura SMB exigida: a sessão tem de ser assinada com uma chave derivada do hash da vítima, que o atacante não tem", de: "SMB-Signierung erforderlich: Die Sitzung muss mit einem aus dem Hash des Opfers abgeleiteten Schlüssel signiert werden, den der Angreifer nicht hat", ru: "требуется подпись SMB: сеанс должен подписываться ключом, производным от хеша жертвы, которого у атакующего нет" },
      bind: { fr: "signature et liaison de canal LDAP : la réponse doit être liée au canal TLS de la vraie connexion, ce qui trahit le relais", en: "LDAP signing and channel binding: the response must be bound to the TLS channel of the real connection, which exposes the relay", es: "firma y enlace de canal LDAP: la respuesta debe estar ligada al canal TLS de la conexión real, lo que delata el relé", pt: "assinatura e ligação de canal LDAP: a resposta tem de estar ligada ao canal TLS da ligação real, o que denuncia a retransmissão", de: "LDAP-Signierung und Channel Binding: Die Antwort muss an den TLS-Kanal der echten Verbindung gebunden sein, was das Relay verrät", ru: "подпись и привязка канала LDAP: ответ должен быть привязан к TLS-каналу настоящего соединения, и ретрансляция выдаёт себя" },
      epa: { fr: "HTTPS avec EPA sur AD CS : la réponse doit porter l'empreinte du canal TLS établi avec le vrai serveur", en: "HTTPS with EPA on AD CS: the response must carry the fingerprint of the TLS channel established with the real server", es: "HTTPS con EPA en AD CS: la respuesta debe llevar la huella del canal TLS establecido con el servidor real", pt: "HTTPS com EPA no AD CS: a resposta tem de levar a impressão do canal TLS estabelecido com o servidor real", de: "HTTPS mit EPA auf AD CS: Die Antwort muss den Fingerabdruck des TLS-Kanals mit dem echten Server tragen", ru: "HTTPS с EPA на AD CS: ответ должен нести отпечаток TLS-канала, установленного с настоящим сервером" },
      laps: { fr: "LAPS : chaque poste a son propre mot de passe administrateur local, le hachage volé ne vaut que sur le poste d'origine", en: "LAPS: each workstation has its own local administrator password, so the stolen hash only works on its original machine", es: "LAPS: cada equipo tiene su propia contraseña de administrador local, el hash robado solo vale en el equipo de origen", pt: "LAPS: cada posto tem a sua própria palavra-passe de administrador local, o hash roubado só vale no posto de origem", de: "LAPS: Jeder Rechner hat sein eigenes lokales Administratorpasswort, der gestohlene Hash gilt nur auf dem Ursprungsrechner", ru: "LAPS: у каждого компьютера свой пароль локального администратора, украденный хеш годится только на исходной машине" },
      none: { fr: "aucune liaison entre la réponse et la cible : session acceptée", en: "nothing binds the response to the target: session accepted", es: "nada liga la respuesta al objetivo: sesión aceptada", pt: "nada liga a resposta ao alvo: sessão aceite", de: "nichts bindet die Antwort an das Ziel: Sitzung akzeptiert", ru: "ответ ничем не привязан к цели: сеанс принят" },
      same: { fr: "même mot de passe administrateur local sur ce poste : session acceptée", en: "same local administrator password on this workstation: session accepted", es: "misma contraseña de administrador local en este equipo: sesión aceptada", pt: "mesma palavra-passe de administrador local neste posto: sessão aceite", de: "gleiches lokales Administratorpasswort auf diesem Rechner: Sitzung akzeptiert", ru: "на этом компьютере тот же пароль локального администратора: сеанс принят" }
    },
    res: {
      relayOk: { fr: "Relais réussi : {svc} a ouvert une session au nom de la victime. L'attaquant n'a jamais vu son mot de passe ni son hachage.", en: "Relay succeeded: {svc} opened a session as the victim. The attacker never saw their password or hash.", es: "Relé con éxito: {svc} abrió una sesión en nombre de la víctima. El atacante nunca vio su contraseña ni su hash.", pt: "Retransmissão bem-sucedida: {svc} abriu uma sessão em nome da vítima. O atacante nunca viu a palavra-passe nem o hash.", de: "Relay erfolgreich: {svc} hat eine Sitzung im Namen des Opfers geöffnet. Der Angreifer hat weder Passwort noch Hash gesehen.", ru: "Ретрансляция удалась: {svc} открыл сеанс от имени жертвы. Атакующий так и не увидел ни пароля, ни хеша." },
      relayWarn: { fr: "Cet appât est fermé, mais la cible accepterait toujours une authentification relayée : une contrainte d'authentification suffirait. Il faut protéger la cible elle-même.", en: "This lure is closed, but the target would still accept a relayed authentication: coercion would be enough. The target itself must be protected.", es: "Este señuelo está cerrado, pero el objetivo seguiría aceptando una autenticación retransmitida: bastaría una coerción. Hay que proteger el propio objetivo.", pt: "Este isco está fechado, mas o alvo continuaria a aceitar uma autenticação retransmitida: bastaria uma coerção. É preciso proteger o próprio alvo.", de: "Dieser Köder ist zu, aber das Ziel würde eine weitergeleitete Anmeldung weiter akzeptieren: Coercion würde genügen. Das Ziel selbst muss geschützt werden.", ru: "Эта приманка закрыта, но цель по-прежнему приняла бы ретранслированную аутентификацию: хватило бы принуждения. Защищать нужно саму цель." },
      relayStop: { fr: "Relais bloqué par la cible : l'authentification relayée ne sert à rien.", en: "Relay blocked by the target: the relayed authentication is useless.", es: "Relé bloqueado por el objetivo: la autenticación retransmitida no sirve de nada.", pt: "Retransmissão bloqueada pelo alvo: a autenticação retransmitida não serve para nada.", de: "Relay vom Ziel blockiert: Die weitergeleitete Anmeldung ist nutzlos.", ru: "Ретрансляция заблокирована целью: пересланная аутентификация бесполезна." },
      pthOk: { fr: "Pass-the-hash réussi : l'attaquant est administrateur d'un deuxième poste, puis d'un troisième… avec un seul hachage.", en: "Pass-the-hash succeeded: the attacker is admin of a second workstation, then a third… with a single hash.", es: "Pass-the-hash con éxito: el atacante es administrador de un segundo equipo, luego de un tercero… con un solo hash.", pt: "Pass-the-hash bem-sucedido: o atacante é administrador de um segundo posto, depois de um terceiro… com um só hash.", de: "Pass-the-Hash erfolgreich: Der Angreifer ist Admin eines zweiten Rechners, dann eines dritten… mit einem einzigen Hash.", ru: "Pass-the-hash удался: атакующий стал администратором второго компьютера, затем третьего… с одним хешем." },
      pthStop: { fr: "Pass-the-hash bloqué : le hachage volé ne correspond à aucun autre poste.", en: "Pass-the-hash blocked: the stolen hash matches no other workstation.", es: "Pass-the-hash bloqueado: el hash robado no corresponde a ningún otro equipo.", pt: "Pass-the-hash bloqueado: o hash roubado não corresponde a nenhum outro posto.", de: "Pass-the-Hash blockiert: Der gestohlene Hash passt zu keinem anderen Rechner.", ru: "Pass-the-hash заблокирован: украденный хеш не подходит ни к одному другому компьютеру." }
    },
    noteSignPth: { fr: "La signature SMB n'arrête pas le pass-the-hash : l'attaquant possède le hachage, il peut calculer la clé de session et signer lui-même.", en: "SMB signing does not stop pass-the-hash: the attacker holds the hash, so they can compute the session key and sign themselves.", es: "La firma SMB no detiene el pass-the-hash: el atacante tiene el hash, puede calcular la clave de sesión y firmar él mismo.", pt: "A assinatura SMB não trava o pass-the-hash: o atacante tem o hash, pode calcular a chave de sessão e assinar ele próprio.", de: "SMB-Signierung stoppt Pass-the-Hash nicht: Der Angreifer hat den Hash, kann den Sitzungsschlüssel berechnen und selbst signieren.", ru: "Подпись SMB не останавливает pass-the-hash: у атакующего есть хеш, он может вычислить сеансовый ключ и подписать сам." },
    noteOther: { fr: "Cette défense protège un autre service : chaque cible doit être protégée pour son propre protocole.", en: "This defense protects another service: each target must be protected for its own protocol.", es: "Esta defensa protege otro servicio: cada objetivo debe protegerse para su propio protocolo.", pt: "Esta defesa protege outro serviço: cada alvo tem de ser protegido para o seu próprio protocolo.", de: "Diese Abwehr schützt einen anderen Dienst: Jedes Ziel muss für sein eigenes Protokoll geschützt werden.", ru: "Эта защита относится к другому сервису: каждую цель нужно защищать для её собственного протокола." }
  };
  var NTLM_GUARD = { smb: "smb", ldap: "ldap", adcs: "epa" };
  var NTLM_CHK = { smb: "sign", ldap: "bind", adcs: "epa" };
  /* Renvoie { outcome: bad | warn | ok, res, log:[{k, m}] } ; d : défenses actives */
  function ntlmRun(attack, d) {
    d = d || {};
    var log = [];
    if (attack === "pth") {
      log.push({ k: "steal", m: "dump" }, { k: "use", m: "reuse" });
      if (d.laps) { log.push({ k: "check", m: "laps", stop: true }); return { outcome: "ok", res: "pthStop", log: log }; }
      log.push({ k: "check", m: "same", hit: true });
      return { outcome: "bad", res: "pthOk", log: log };
    }
    if (!NTLM_GUARD[attack]) return null;
    log.push({ k: "lure", m: d.llmnr ? "coerce" : "poison", hit: !d.llmnr });
    log.push({ k: "path", m: "relay" });
    if (d[NTLM_GUARD[attack]]) { log.push({ k: "check", m: NTLM_CHK[attack], stop: true }); return { outcome: "ok", res: "relayStop", log: log }; }
    log.push({ k: "check", m: "none", hit: true });
    return d.llmnr ? { outcome: "warn", res: "relayWarn", log: log } : { outcome: "bad", res: "relayOk", log: log };
  }
  function ntlmsim(root) {
    root.classList.add("ex-js");
    var out = root.querySelector(".sqlsim__query");
    var resEl = root.querySelector(".sqlsim__result");
    var note = root.querySelector(".sqlsim__note");
    var st = { attack: "smb", def: {} };
    function render() {
      var r = ntlmRun(st.attack, st.def), svc = NMSG.svc[st.attack];
      var lines = r.log.map(function (l) {
        var msg = l.k === "check" ? NMSG.chk[l.m] : NMSG[l.m];
        var txt = LANGS.map(function (lg) { return '<span lang="' + lg + '">' + (msg[lg] || msg.en).split("{svc}").join(svc ? svc[lg] : "") + "</span>"; }).join("");
        return T(NMSG.lbl[l.k]) + " : " + (l.stop ? '<span class="t-user">' + txt + "</span>" : l.hit ? '<span class="t-inj">' + txt + "</span>" : txt);
      });
      out.innerHTML = lines.join("<br>");
      resEl.className = "sqlsim__result sqlsim__result--" + r.outcome;
      var m = NMSG.res[r.res];
      resEl.innerHTML = LANGS.map(function (lg) { return '<span lang="' + lg + '">' + m[lg].split("{svc}").join(svc ? svc[lg] : "") + "</span>"; }).join("");
      var n = null;
      if (st.attack === "pth" && st.def.smb && !st.def.laps) n = NMSG.noteSignPth;
      else if (st.attack !== "pth" && r.outcome !== "ok" && ["smb", "ldap", "epa"].some(function (k) { return k !== NTLM_GUARD[st.attack] && st.def[k]; })) n = NMSG.noteOther;
      note.innerHTML = n ? T(n) : "";
      note.hidden = !n;
    }
    root.addEventListener("click", function (e) {
      var b = e.target.closest("[data-attack], [data-def]");
      if (!b || !root.contains(b)) return;
      if (b.hasAttribute("data-attack")) {
        st.attack = b.getAttribute("data-attack");
        root.querySelectorAll("[data-attack]").forEach(function (x) { x.setAttribute("aria-pressed", x === b ? "true" : "false"); });
      } else {
        var k = b.getAttribute("data-def");
        st.def[k] = !st.def[k];
        b.setAttribute("aria-pressed", st.def[k] ? "true" : "false");
      }
      render();
    });
    render();
  }

  /* ------------------------------------------------------------ simulateur OAuth 2.0 / PKCE
     Modèle logique : attaque (intercept | redirect | inject) × défenses { pkce, exact, state, conf } (conf = client confidentiel). */
  var OMSG = {
    lbl: { get: { fr: "obtention", en: "obtaining", es: "obtención", pt: "obtenção", de: "Beschaffung", ru: "получение" }, use: { fr: "utilisation", en: "use", es: "uso", pt: "utilização", de: "Verwendung", ru: "использование" }, check: { fr: "contrôle", en: "check", es: "control", pt: "controlo", de: "Prüfung", ru: "проверка" } },
    leakUrl: { fr: "le code passe dans une URL : un journal, l'historique, ou une autre appli enregistrée sur le même schéma le récupère", en: "the code travels in a URL: a log, the history, or another app registered on the same scheme picks it up", es: "el código viaja en una URL: un registro, el historial u otra app registrada con el mismo esquema lo recoge", pt: "o código viaja num URL: um registo, o histórico ou outra app registada no mesmo esquema apanha-o", de: "der Code steckt in einer URL: ein Log, der Verlauf oder eine andere App mit demselben Schema greift ihn ab", ru: "код передаётся в URL: его подхватывает журнал, история или другое приложение, зарегистрированное на ту же схему" },
    craft: { fr: "l'attaquant envoie à la victime un lien /authorize avec <code>redirect_uri=https://app.example.evil.example/cb</code>", en: "the attacker sends the victim an /authorize link with <code>redirect_uri=https://app.example.evil.example/cb</code>", es: "el atacante envía a la víctima un enlace /authorize con <code>redirect_uri=https://app.example.evil.example/cb</code>", pt: "o atacante envia à vítima uma ligação /authorize com <code>redirect_uri=https://app.example.evil.example/cb</code>", de: "der Angreifer schickt dem Opfer einen /authorize-Link mit <code>redirect_uri=https://app.example.evil.example/cb</code>", ru: "атакующий отправляет жертве ссылку /authorize с <code>redirect_uri=https://app.example.evil.example/cb</code>" },
    leakRedir: { fr: "la victime se connecte ; le serveur accepte l'adresse « qui commence pareil » et envoie le code chez l'attaquant", en: "the victim logs in; the server accepts the address that \"starts the same\" and sends the code to the attacker", es: "la víctima inicia sesión; el servidor acepta la dirección que «empieza igual» y envía el código al atacante", pt: "a vítima inicia sessão; o servidor aceita o endereço que «começa igual» e envia o código para o atacante", de: "das Opfer meldet sich an; der Server akzeptiert die Adresse, die „gleich anfängt“, und schickt den Code zum Angreifer", ru: "жертва входит; сервер принимает адрес, который «начинается так же», и отправляет код атакующему" },
    own: { fr: "l'attaquant obtient un code pour son propre compte et fait ouvrir à la victime <code>https://app.example/cb?code=…</code>", en: "the attacker gets a code for their own account and makes the victim open <code>https://app.example/cb?code=…</code>", es: "el atacante obtiene un código para su propia cuenta y hace que la víctima abra <code>https://app.example/cb?code=…</code>", pt: "o atacante obtém um código para a sua própria conta e faz a vítima abrir <code>https://app.example/cb?code=…</code>", de: "der Angreifer holt sich einen Code für sein eigenes Konto und lässt das Opfer <code>https://app.example/cb?code=…</code> öffnen", ru: "атакующий получает код для своей учётной записи и заставляет жертву открыть <code>https://app.example/cb?code=…</code>" },
    redeemPub: { fr: "client public, sans secret : l'attaquant échange lui-même le code au point /token", en: "public client, no secret: the attacker redeems the code at the /token endpoint themselves", es: "cliente público, sin secreto: el atacante canjea él mismo el código en /token", pt: "cliente público, sem segredo: o atacante troca ele próprio o código em /token", de: "öffentlicher Client ohne Geheimnis: Der Angreifer tauscht den Code selbst am /token-Endpunkt ein", ru: "публичный клиент без секрета: атакующий сам обменивает код в точке /token" },
    redeemOwn: { fr: "client public : l'attaquant échange le code avec le code_verifier qu'il a lui-même choisi en lançant le flux", en: "public client: the attacker redeems the code with the code_verifier they chose themselves when starting the flow", es: "cliente público: el atacante canjea el código con el code_verifier que él mismo eligió al iniciar el flujo", pt: "cliente público: o atacante troca o código com o code_verifier que ele próprio escolheu ao iniciar o fluxo", de: "öffentlicher Client: Der Angreifer tauscht den Code mit dem code_verifier ein, den er beim Start des Ablaufs selbst gewählt hat", ru: "публичный клиент: атакующий обменивает код с code_verifier, который сам выбрал, запустив поток" },
    inject: { fr: "le client exige son secret : l'attaquant injecte le code dans sa propre session sur l'application, qui l'échange pour lui", en: "the client requires its secret: the attacker injects the code into their own session on the application, which redeems it for them", es: "el cliente exige su secreto: el atacante inyecta el código en su propia sesión en la aplicación, que lo canjea por él", pt: "o cliente exige o seu segredo: o atacante injeta o código na sua própria sessão na aplicação, que o troca por ele", de: "der Client verlangt sein Geheimnis: Der Angreifer schleust den Code in seine eigene Sitzung bei der Anwendung ein, die ihn für ihn eintauscht", ru: "клиент требует свой секрет: атакующий внедряет код в свой сеанс в приложении, и оно обменивает его за него" },
    victimUse: { fr: "le navigateur de la victime remet le code à l'application, qui l'échange", en: "the victim's browser hands the code to the application, which redeems it", es: "el navegador de la víctima entrega el código a la aplicación, que lo canjea", pt: "o navegador da vítima entrega o código à aplicação, que o troca", de: "der Browser des Opfers übergibt den Code der Anwendung, die ihn eintauscht", ru: "браузер жертвы передаёт код приложению, и оно его обменивает" },
    chk: {
      pkce: { fr: "PKCE : le serveur compare SHA-256(code_verifier) au code_challenge de la demande ; ils ne correspondent pas → invalid_grant", en: "PKCE: the server compares SHA-256(code_verifier) with the request's code_challenge; they do not match → invalid_grant", es: "PKCE: el servidor compara SHA-256(code_verifier) con el code_challenge de la solicitud; no coinciden → invalid_grant", pt: "PKCE: o servidor compara SHA-256(code_verifier) com o code_challenge do pedido; não correspondem → invalid_grant", de: "PKCE: Der Server vergleicht SHA-256(code_verifier) mit der code_challenge der Anfrage; sie passen nicht → invalid_grant", ru: "PKCE: сервер сравнивает SHA-256(code_verifier) с code_challenge запроса; они не совпадают → invalid_grant" },
      exact: { fr: "redirect_uri différente, au caractère près, de celle enregistrée : le serveur refuse la demande", en: "redirect_uri differs, character for character, from the registered one: the server refuses the request", es: "redirect_uri distinta, carácter a carácter, de la registrada: el servidor rechaza la solicitud", pt: "redirect_uri diferente, carácter a carácter, da registada: o servidor recusa o pedido", de: "redirect_uri weicht Zeichen für Zeichen von der registrierten ab: Der Server lehnt die Anfrage ab", ru: "redirect_uri посимвольно отличается от зарегистрированного: сервер отклоняет запрос" },
      state: { fr: "state absent ou différent de celui de la session de la victime : réponse rejetée", en: "state missing or different from the one in the victim's session: response rejected", es: "state ausente o distinto del de la sesión de la víctima: respuesta rechazada", pt: "state ausente ou diferente do da sessão da vítima: resposta rejeitada", de: "state fehlt oder weicht von dem der Opfersitzung ab: Antwort abgelehnt", ru: "state отсутствует или отличается от того, что в сеансе жертвы: ответ отклонён" },
      pkceOwn: { fr: "PKCE : le code_verifier correspond… puisque c'est l'attaquant qui a fourni le code_challenge", en: "PKCE: the code_verifier matches… since the attacker supplied the code_challenge", es: "PKCE: el code_verifier coincide… porque fue el atacante quien aportó el code_challenge", pt: "PKCE: o code_verifier corresponde… porque foi o atacante quem forneceu o code_challenge", de: "PKCE: Der code_verifier passt… denn der Angreifer hat die code_challenge selbst geliefert", ru: "PKCE: code_verifier совпадает… ведь code_challenge предоставил сам атакующий" },
      accept: { fr: "aucun contrôle ne s'y oppose : jetons délivrés", en: "no check objects: tokens issued", es: "ningún control lo impide: tokens emitidos", pt: "nenhum controlo se opõe: tokens emitidos", de: "keine Prüfung widerspricht: Tokens ausgestellt", ru: "ни одна проверка не мешает: токены выданы" }
    },
    res: {
      tokens: { fr: "L'attaquant obtient les jetons d'accès de la victime : il agit en son nom sur l'API.", en: "The attacker obtains the victim's access tokens: they act on the API in the victim's name.", es: "El atacante obtiene los tokens de acceso de la víctima: actúa en su nombre en la API.", pt: "O atacante obtém os tokens de acesso da vítima: age em nome dela na API.", de: "Der Angreifer erhält die Zugriffstokens des Opfers: Er handelt in dessen Namen auf der API.", ru: "Атакующий получает токены доступа жертвы и действует от её имени в API." },
      login: { fr: "La victime est connectée au compte de l'attaquant sans s'en rendre compte : ce qu'elle y enregistre (carte, documents) lui revient.", en: "The victim is logged into the attacker's account without noticing: what they save there (card, documents) goes to the attacker.", es: "La víctima queda conectada a la cuenta del atacante sin darse cuenta: lo que guarde allí (tarjeta, documentos) le llega al atacante.", pt: "A vítima fica ligada à conta do atacante sem dar por isso: o que lá guardar (cartão, documentos) vai para o atacante.", de: "Das Opfer ist unbemerkt im Konto des Angreifers angemeldet: Was es dort speichert (Karte, Dokumente), landet beim Angreifer.", ru: "Жертва незаметно вошла в учётную запись атакующего: всё, что она там сохранит (карта, документы), достанется ему." },
      stop: { fr: "Attaque bloquée.", en: "Attack blocked.", es: "Ataque bloqueado.", pt: "Ataque bloqueado.", de: "Angriff blockiert.", ru: "Атака заблокирована." }
    },
    notePkceRedirect: { fr: "PKCE ne protège pas ici : c'est l'attaquant qui a démarré le flux et choisi le code_challenge. Seule la comparaison exacte de redirect_uri ferme cette porte.", en: "PKCE does not protect here: the attacker started the flow and chose the code_challenge. Only exact redirect_uri matching closes this door.", es: "PKCE no protege aquí: fue el atacante quien inició el flujo y eligió el code_challenge. Solo la comparación exacta de redirect_uri cierra esta puerta.", pt: "O PKCE não protege aqui: foi o atacante quem iniciou o fluxo e escolheu o code_challenge. Só a comparação exata de redirect_uri fecha esta porta.", de: "PKCE schützt hier nicht: Der Angreifer hat den Ablauf gestartet und die code_challenge gewählt. Nur der exakte Abgleich von redirect_uri schließt diese Tür.", ru: "PKCE здесь не помогает: поток запустил атакующий и сам выбрал code_challenge. Эту дверь закрывает только точное сравнение redirect_uri." },
    noteState: { fr: "state protège contre la CSRF de connexion, pas contre un code volé : l'attaquant utilise son propre state.", en: "state protects against login CSRF, not against a stolen code: the attacker uses their own state.", es: "state protege contra la CSRF de inicio de sesión, no contra un código robado: el atacante usa su propio state.", pt: "O state protege contra a CSRF de início de sessão, não contra um código roubado: o atacante usa o seu próprio state.", de: "state schützt vor Login-CSRF, nicht vor einem gestohlenen Code: Der Angreifer nutzt seinen eigenen state.", ru: "state защищает от CSRF при входе, но не от украденного кода: атакующий использует свой state." },
    noteConf: { fr: "Le secret du client n'empêche pas l'injection du code volé dans la session de l'attaquant : c'est PKCE qui lie le code à la session qui l'a demandé.", en: "The client secret does not prevent injecting the stolen code into the attacker's session: PKCE is what binds the code to the session that requested it.", es: "El secreto del cliente no impide inyectar el código robado en la sesión del atacante: es PKCE lo que liga el código a la sesión que lo pidió.", pt: "O segredo do cliente não impede a injeção do código roubado na sessão do atacante: é o PKCE que liga o código à sessão que o pediu.", de: "Das Client-Geheimnis verhindert nicht, dass der gestohlene Code in die Sitzung des Angreifers eingeschleust wird: Erst PKCE bindet den Code an die anfragende Sitzung.", ru: "Секрет клиента не мешает внедрить украденный код в сеанс атакующего: код к запросившему сеансу привязывает именно PKCE." }
  };
  /* Renvoie { outcome: bad | ok, res, log:[{k, m, stop?, hit?}] } */
  function oauthRun(attack, d) {
    d = d || {};
    var log = [];
    function stop(m) { log.push({ k: "check", m: m, stop: true }); return { outcome: "ok", res: "stop", log: log }; }
    function win(res, m) { log.push({ k: "check", m: m || "accept", hit: true }); return { outcome: "bad", res: res, log: log }; }
    if (attack === "intercept") {
      log.push({ k: "get", m: "leakUrl", hit: true });
      log.push({ k: "use", m: d.conf ? "inject" : "redeemPub" });
      return d.pkce ? stop("pkce") : win("tokens");
    }
    if (attack === "redirect") {
      log.push({ k: "get", m: "craft" });
      if (d.exact) return stop("exact");
      log.push({ k: "get", m: "leakRedir", hit: true });
      if (!d.conf) { log.push({ k: "use", m: "redeemOwn" }); return win("tokens", d.pkce ? "pkceOwn" : "accept"); }
      log.push({ k: "use", m: "inject" });
      return d.pkce ? stop("pkce") : win("tokens");
    }
    if (attack === "inject") {
      log.push({ k: "get", m: "own" }, { k: "use", m: "victimUse" });
      if (d.state) return stop("state");
      return d.pkce ? stop("pkce") : win("login");
    }
    return null;
  }
  function oauthsim(root) {
    root.classList.add("ex-js");
    var out = root.querySelector(".sqlsim__query");
    var resEl = root.querySelector(".sqlsim__result");
    var note = root.querySelector(".sqlsim__note");
    var st = { attack: "intercept", def: {} };
    function render() {
      var r = oauthRun(st.attack, st.def);
      out.innerHTML = r.log.map(function (l) {
        var txt = T(l.k === "check" ? OMSG.chk[l.m] : OMSG[l.m]);
        return T(OMSG.lbl[l.k]) + " : " + (l.stop ? '<span class="t-user">' + txt + "</span>" : l.hit ? '<span class="t-inj">' + txt + "</span>" : txt);
      }).join("<br>");
      resEl.className = "sqlsim__result sqlsim__result--" + r.outcome;
      resEl.innerHTML = T(OMSG.res[r.res]);
      var n = null, d = st.def;
      if (st.attack === "redirect" && r.outcome === "bad" && d.pkce && !d.conf) n = OMSG.notePkceRedirect;
      else if (st.attack !== "inject" && r.outcome === "bad" && d.conf) n = OMSG.noteConf;
      else if (st.attack !== "inject" && r.outcome === "bad" && d.state) n = OMSG.noteState;
      note.innerHTML = n ? T(n) : "";
      note.hidden = !n;
    }
    root.addEventListener("click", function (e) {
      var b = e.target.closest("[data-oattack], [data-odef]");
      if (!b || !root.contains(b)) return;
      if (b.hasAttribute("data-oattack")) {
        st.attack = b.getAttribute("data-oattack");
        root.querySelectorAll("[data-oattack]").forEach(function (x) { x.setAttribute("aria-pressed", x === b ? "true" : "false"); });
      } else {
        var k = b.getAttribute("data-odef");
        st.def[k] = !st.def[k];
        b.setAttribute("aria-pressed", st.def[k] ? "true" : "false");
      }
      render();
    });
    render();
  }

  /* ------------------------------------------------------------ simulateur Golden ticket : remédiation krbtgt
     Le KDC accepte la clé krbtgt actuelle et la précédente (historique de 2). Le faux ticket est chiffré avec K0. */
  function gtRun(reset, evict) {
    var n = { none: 0, once: 1, wait: 2, now: 2 }[reset];
    if (n === undefined) return null;
    var cur = n, prev = n - 1, accepted = [cur, prev].filter(function (k) { return k >= 0; });
    var forgedOk = accepted.indexOf(0) >= 0;
    var reforged = !forgedOk && !evict;              /* toujours dans la place : nouveau DCSync, nouveau ticket */
    var broken = reset === "now";                     /* tickets légitimes encore valides chiffrés avec K0 */
    var outcome = forgedOk || reforged ? "bad" : broken ? "warn" : "ok";
    var res = forgedOk ? (n === 0 ? "valid" : "prev") : reforged ? "reforge" : broken ? "outage" : "clean";
    return { outcome: outcome, res: res, accepted: accepted, forgedOk: forgedOk, reforged: reforged, broken: broken };
  }
  var GMSG = {
    keys: { fr: "clés krbtgt acceptées par le KDC : {k}", en: "krbtgt keys accepted by the KDC: {k}", es: "claves krbtgt aceptadas por el KDC: {k}", pt: "chaves krbtgt aceites pelo KDC: {k}", de: "vom KDC akzeptierte krbtgt-Schlüssel: {k}", ru: "ключи krbtgt, принимаемые KDC: {k}" },
    forged: { fr: "faux ticket chiffré avec K0 (volée par DCSync) : {v}", en: "forged ticket encrypted with K0 (stolen via DCSync): {v}", es: "ticket falso cifrado con K0 (robada por DCSync): {v}", pt: "bilhete falso cifrado com K0 (roubada por DCSync): {v}", de: "gefälschtes Ticket, mit K0 verschlüsselt (per DCSync gestohlen): {v}", ru: "поддельный билет, зашифрованный K0 (украден через DCSync): {v}" },
    ok: { fr: "accepté", en: "accepted", es: "aceptado", pt: "aceite", de: "akzeptiert", ru: "принят" },
    ko: { fr: "refusé", en: "refused", es: "rechazado", pt: "recusado", de: "abgelehnt", ru: "отклонён" },
    again: { fr: "attaquant toujours présent : nouveau DCSync, nouvelle clé volée, nouveau faux ticket", en: "attacker still present: new DCSync, new key stolen, new forged ticket", es: "atacante aún presente: nuevo DCSync, nueva clave robada, nuevo ticket falso", pt: "atacante ainda presente: novo DCSync, nova chave roubada, novo bilhete falso", de: "Angreifer noch drin: neuer DCSync, neuer Schlüssel gestohlen, neues gefälschtes Ticket", ru: "атакующий всё ещё внутри: новый DCSync, новый украденный ключ, новый поддельный билет" },
    legit: { fr: "tickets légitimes émis avant la 1re réinitialisation (K0) : {v}", en: "legitimate tickets issued before the 1st reset (K0): {v}", es: "tickets legítimos emitidos antes del 1.er restablecimiento (K0): {v}", pt: "bilhetes legítimos emitidos antes da 1.ª reposição (K0): {v}", de: "legitime Tickets vor dem 1. Zurücksetzen (K0): {v}", ru: "законные билеты, выданные до 1-го сброса (K0): {v}" },
    expired: { fr: "déjà expirés (10 h écoulées)", en: "already expired (10 h elapsed)", es: "ya caducados (10 h transcurridas)", pt: "já expirados (10 h decorridas)", de: "bereits abgelaufen (10 h vergangen)", ru: "уже истекли (прошло 10 ч)" },
    rejected: { fr: "rejetés avant leur expiration", en: "rejected before they expire", es: "rechazados antes de caducar", pt: "rejeitados antes de expirarem", de: "vor Ablauf abgelehnt", ru: "отклоняются до истечения срока" },
    still: { fr: "toujours valides", en: "still valid", es: "aún válidos", pt: "ainda válidos", de: "weiterhin gültig", ru: "всё ещё действительны" },
    res: {
      valid: { fr: "Le faux ticket fonctionne : il est chiffré avec la clé krbtgt actuelle. L'attaquant garde un accès administrateur à tout le domaine.", en: "The forged ticket works: it is encrypted with the current krbtgt key. The attacker keeps admin access to the whole domain.", es: "El ticket falso funciona: está cifrado con la clave krbtgt actual. El atacante conserva acceso de administrador a todo el dominio.", pt: "O bilhete falso funciona: está cifrado com a chave krbtgt atual. O atacante mantém acesso de administrador a todo o domínio.", de: "Das gefälschte Ticket funktioniert: Es ist mit dem aktuellen krbtgt-Schlüssel verschlüsselt. Der Angreifer behält Adminzugriff auf die ganze Domäne.", ru: "Поддельный билет работает: он зашифрован текущим ключом krbtgt. Атакующий сохраняет права администратора во всём домене." },
      prev: { fr: "Toujours valide : le KDC accepte encore la clé précédente. Une seule réinitialisation ne suffit pas.", en: "Still valid: the KDC still accepts the previous key. A single reset is not enough.", es: "Aún válido: el KDC sigue aceptando la clave anterior. Un solo restablecimiento no basta.", pt: "Ainda válido: o KDC continua a aceitar a chave anterior. Uma só reposição não basta.", de: "Weiterhin gültig: Der KDC akzeptiert noch den vorherigen Schlüssel. Einmal zurücksetzen genügt nicht.", ru: "Всё ещё действителен: KDC по-прежнему принимает предыдущий ключ. Одного сброса недостаточно." },
      reforge: { fr: "L'ancien faux ticket est mort, mais l'attaquant a toujours ses accès : il refait un DCSync et forge un nouveau ticket. Il faut l'évincer d'abord.", en: "The old forged ticket is dead, but the attacker still has access: they run DCSync again and forge a new ticket. They must be evicted first.", es: "El viejo ticket falso ha muerto, pero el atacante conserva sus accesos: repite el DCSync y forja un ticket nuevo. Hay que expulsarlo primero.", pt: "O bilhete falso antigo morreu, mas o atacante mantém os acessos: repete o DCSync e forja um bilhete novo. É preciso expulsá-lo primeiro.", de: "Das alte gefälschte Ticket ist tot, aber der Angreifer hat noch Zugriff: Er macht erneut DCSync und fälscht ein neues Ticket. Er muss zuerst verdrängt werden.", ru: "Старый поддельный билет мёртв, но доступ у атакующего остался: он снова делает DCSync и подделывает новый билет. Сначала его нужно вытеснить." },
      outage: { fr: "Faux ticket invalidé, mais trop vite : des tickets légitimes encore valides sont rejetés (échecs d'authentification, services perturbés). Attendre la durée de vie maximale des tickets, 10 h par défaut, entre les deux.", en: "Forged ticket invalidated, but too fast: still-valid legitimate tickets are rejected (authentication failures, disrupted services). Wait the maximum ticket lifetime, 10 h by default, between the two.", es: "Ticket falso invalidado, pero demasiado rápido: se rechazan tickets legítimos aún válidos (fallos de autenticación, servicios afectados). Hay que esperar la vida máxima de los tickets, 10 h por defecto, entre ambos.", pt: "Bilhete falso invalidado, mas depressa demais: bilhetes legítimos ainda válidos são rejeitados (falhas de autenticação, serviços perturbados). É preciso esperar a duração máxima dos bilhetes, 10 h por omissão, entre as duas.", de: "Gefälschtes Ticket ungültig, aber zu schnell: noch gültige legitime Tickets werden abgelehnt (Anmeldefehler, gestörte Dienste). Zwischen beiden die maximale Ticketlebensdauer abwarten, standardmäßig 10 h.", ru: "Поддельный билет аннулирован, но слишком быстро: отклоняются ещё действующие законные билеты (сбои аутентификации, перебои в сервисах). Между сбросами нужно выждать максимальный срок жизни билетов, по умолчанию 10 ч." },
      clean: { fr: "Remédiation propre : attaquant évincé, faux ticket refusé, aucun ticket légitime cassé.", en: "Clean remediation: attacker evicted, forged ticket refused, no legitimate ticket broken.", es: "Remediación limpia: atacante expulsado, ticket falso rechazado, ningún ticket legítimo roto.", pt: "Remediação limpa: atacante expulso, bilhete falso recusado, nenhum bilhete legítimo partido.", de: "Saubere Bereinigung: Angreifer verdrängt, gefälschtes Ticket abgelehnt, kein legitimes Ticket beschädigt.", ru: "Чистое устранение: атакующий вытеснен, поддельный билет отклонён, ни один законный билет не сломан." }
    }
  };
  function gtsim(root) {
    root.classList.add("ex-js");
    var out = root.querySelector(".sqlsim__query");
    var resEl = root.querySelector(".sqlsim__result");
    var st = { reset: "none", evict: "no" };
    function sub(msg, key, val) {
      return LANGS.map(function (l) { return '<span lang="' + l + '">' + msg[l].split("{" + key + "}").join(val[l] || val) + "</span>"; }).join("");
    }
    function render() {
      var r = gtRun(st.reset, st.evict === "yes");
      var keysTxt = r.accepted.map(function (k, i) { return "K" + k + (i === 0 ? " ●" : ""); }).join(", ");
      var lines = [sub(GMSG.keys, "k", keysTxt)];
      var fv = r.forgedOk ? GMSG.ok : GMSG.ko;
      var fl = sub(GMSG.forged, "v", fv);
      lines.push(r.forgedOk ? '<span class="t-inj">' + fl + "</span>" : '<span class="t-user">' + fl + "</span>");
      if (r.reforged) lines.push('<span class="t-inj">' + T(GMSG.again) + "</span>");
      if (st.reset !== "none" && st.reset !== "once") lines.push(sub(GMSG.legit, "v", r.broken ? GMSG.rejected : GMSG.expired));
      else lines.push(sub(GMSG.legit, "v", GMSG.still));
      out.innerHTML = lines.join("<br>");
      resEl.className = "sqlsim__result sqlsim__result--" + r.outcome;
      resEl.innerHTML = T(GMSG.res[r.res]);
    }
    root.addEventListener("click", function (e) {
      var b = e.target.closest("[data-reset], [data-evict]");
      if (!b || !root.contains(b)) return;
      var a = b.hasAttribute("data-reset") ? "reset" : "evict";
      st[a] = b.getAttribute("data-" + a);
      root.querySelectorAll("[data-" + a + "]").forEach(function (x) { x.setAttribute("aria-pressed", x === b ? "true" : "false"); });
      render();
    });
    render();
  }

  /* ------------------------------------------------------------ simulateur SPF / DKIM / DMARC (RFC 9989)
     msg : legit | spoof | envelope | forward | lookalike ; cfg : { spf, dkim, policy: absent | none | quarantine | reject } */
  var MAILS = {
    legit: { from: "banque.example", mailFrom: "banque.example", ip: "own", dkim: "own", attacker: false },
    spoof: { from: "banque.example", mailFrom: "banque.example", ip: "attacker", dkim: null, attacker: true },
    envelope: { from: "banque.example", mailFrom: "rebond.attaquant.example", ip: "attacker", dkim: "attaquant.example", attacker: true },
    forward: { from: "banque.example", mailFrom: "banque.example", ip: "forwarder", dkim: "own", attacker: false },
    lookalike: { from: "banque-securite.example", mailFrom: "banque-securite.example", ip: "attacker", dkim: "banque-securite.example", attacker: true, own: true }
  };
  function orgDomain(d) { var p = d.split("."); return p.slice(-2).join("."); }
  function dmarcRun(msg, cfg) {
    var m = MAILS[msg];
    if (!m) return null;
    cfg = cfg || {};
    var spf, spfDom = m.mailFrom, dk = null, dkDom = null;
    if (m.own) { spf = "pass"; dk = "pass"; dkDom = m.dkim; }
    else {
      var spfPublished = orgDomain(spfDom) === "banque.example" ? cfg.spf : true;
      if (!spfPublished) spf = "none";
      else if (m.ip === "own" || orgDomain(spfDom) !== "banque.example") spf = "pass";
      else spf = "fail";
      if (m.dkim === "own") { if (cfg.dkim) { dk = "pass"; dkDom = "banque.example"; } }
      else if (m.dkim) { dk = "pass"; dkDom = m.dkim; }
    }
    var spfAl = spf === "pass" && orgDomain(spfDom) === orgDomain(m.from);
    var dkAl = dk === "pass" && orgDomain(dkDom) === orgDomain(m.from);
    var pass = spfAl || dkAl;
    var policy = m.own ? "own" : cfg.policy || "absent";
    var disp = pass ? "inbox" : policy === "quarantine" ? "spam" : policy === "reject" ? "reject" : "inbox";
    var outcome;
    if (m.own) outcome = "bad";
    else if (m.attacker) outcome = disp === "inbox" ? "bad" : disp === "spam" ? "warn" : "ok";
    else outcome = pass ? "ok" : disp === "inbox" ? "warn" : "bad";
    return { spf: spf, spfDom: spfDom, spfAl: spfAl, dkim: dk, dkDom: dkDom, dkAl: dkAl, pass: pass, policy: policy, disp: disp, outcome: outcome, from: m.from };
  }
  var DMSG = {
    al: { fr: "aligné sur From", en: "aligned with From", es: "alineado con From", pt: "alinhado com From", de: "an From ausgerichtet", ru: "совпадает с From" },
    nal: { fr: "non aligné", en: "not aligned", es: "no alineado", pt: "não alinhado", de: "nicht ausgerichtet", ru: "не совпадает" },
    absentSig: { fr: "aucune signature", en: "no signature", es: "sin firma", pt: "sem assinatura", de: "keine Signatur", ru: "подписи нет" },
    pol: { absent: { fr: "aucun enregistrement DMARC : le destinataire décide seul", en: "no DMARC record: the receiver decides alone", es: "sin registro DMARC: el receptor decide solo", pt: "sem registo DMARC: o destinatário decide sozinho", de: "kein DMARC-Eintrag: Der Empfänger entscheidet allein", ru: "записи DMARC нет: получатель решает сам" },
           none: { fr: "p=none : simple observation, rapports envoyés", en: "p=none: observation only, reports sent", es: "p=none: solo observación, informes enviados", pt: "p=none: só observação, relatórios enviados", de: "p=none: nur Beobachtung, Berichte werden gesendet", ru: "p=none: только наблюдение, отчёты отправляются" },
           quarantine: same6("p=quarantine"), reject: same6("p=reject"),
           own: { fr: "enregistrement de banque-securite.example, le domaine de l'attaquant", en: "record of banque-securite.example, the attacker's domain", es: "registro de banque-securite.example, el dominio del atacante", pt: "registo de banque-securite.example, o domínio do atacante", de: "Eintrag von banque-securite.example, der Domain des Angreifers", ru: "запись banque-securite.example — домена атакующего" } },
    disp: { inbox: { fr: "boîte de réception", en: "inbox", es: "bandeja de entrada", pt: "caixa de entrada", de: "Posteingang", ru: "входящие" }, spam: { fr: "courrier indésirable", en: "spam folder", es: "correo no deseado", pt: "correio indesejado", de: "Spam-Ordner", ru: "спам" }, reject: { fr: "rejeté", en: "rejected", es: "rechazado", pt: "rejeitado", de: "abgelehnt", ru: "отклонено" } },
    lbl: { policy: { fr: "politique", en: "policy", es: "política", pt: "política", de: "Richtlinie", ru: "политика" }, verdict: { fr: "sort du message", en: "message fate", es: "destino del mensaje", pt: "destino da mensagem", de: "Verbleib der Nachricht", ru: "судьба письма" } },
    res: {
      legitOk: { fr: "Message légitime authentifié : DMARC passe grâce à au moins un résultat aligné.", en: "Legitimate message authenticated: DMARC passes thanks to at least one aligned result.", es: "Mensaje legítimo autenticado: DMARC pasa gracias al menos a un resultado alineado.", pt: "Mensagem legítima autenticada: o DMARC passa graças a pelo menos um resultado alinhado.", de: "Legitime Nachricht authentifiziert: DMARC besteht dank mindestens eines ausgerichteten Ergebnisses.", ru: "Законное письмо подтверждено: DMARC проходит благодаря хотя бы одному совпадающему результату." },
      legitWarn: { fr: "Délivré, mais rien ne le distingue d'une usurpation : aucun résultat aligné.", en: "Delivered, but nothing distinguishes it from a spoof: no aligned result.", es: "Entregado, pero nada lo distingue de una suplantación: ningún resultado alineado.", pt: "Entregue, mas nada a distingue de uma usurpação: nenhum resultado alinhado.", de: "Zugestellt, aber nichts unterscheidet es von einer Fälschung: kein ausgerichtetes Ergebnis.", ru: "Доставлено, но ничем не отличается от подделки: ни одного совпадающего результата." },
      legitBad: { fr: "Un message légitime est perdu ou classé indésirable : la politique est plus stricte que ce que le domaine sait prouver.", en: "A legitimate message is lost or marked as spam: the policy is stricter than what the domain can prove.", es: "Un mensaje legítimo se pierde o va a no deseado: la política es más estricta de lo que el dominio puede demostrar.", pt: "Uma mensagem legítima perde-se ou vai para o indesejado: a política é mais estrita do que aquilo que o domínio consegue provar.", de: "Eine legitime Nachricht geht verloren oder landet im Spam: Die Richtlinie ist strenger als das, was die Domain beweisen kann.", ru: "Законное письмо потеряно или попало в спам: политика строже, чем домен способен подтвердить." },
      spoofBad: { fr: "L'usurpation arrive en boîte de réception avec <code>From: banque.example</code>.", en: "The spoof lands in the inbox with <code>From: banque.example</code>.", es: "La suplantación llega a la bandeja de entrada con <code>From: banque.example</code>.", pt: "A usurpação chega à caixa de entrada com <code>From: banque.example</code>.", de: "Die Fälschung landet mit <code>From: banque.example</code> im Posteingang.", ru: "Подделка попадает во входящие с <code>From: banque.example</code>." },
      spoofWarn: { fr: "L'usurpation est classée indésirable : mieux, mais elle reste lisible par la victime.", en: "The spoof is filed as spam: better, but the victim can still read it.", es: "La suplantación va a no deseado: mejor, pero la víctima aún puede leerla.", pt: "A usurpação vai para o indesejado: melhor, mas a vítima ainda a pode ler.", de: "Die Fälschung landet im Spam: besser, aber das Opfer kann sie noch lesen.", ru: "Подделка попала в спам: лучше, но жертва всё ещё может её прочитать." },
      spoofOk: { fr: "L'usurpation est rejetée par le serveur de réception.", en: "The spoof is rejected by the receiving server.", es: "La suplantación es rechazada por el servidor de recepción.", pt: "A usurpação é rejeitada pelo servidor de receção.", de: "Die Fälschung wird vom empfangenden Server abgelehnt.", ru: "Подделка отклонена принимающим сервером." },
      look: { fr: "Tout passe : le domaine sosie a ses propres SPF, DKIM et DMARC. La politique de banque.example ne s'applique qu'à banque.example.", en: "Everything passes: the lookalike domain has its own SPF, DKIM and DMARC. banque.example's policy only covers banque.example.", es: "Todo pasa: el dominio parecido tiene sus propios SPF, DKIM y DMARC. La política de banque.example solo cubre banque.example.", pt: "Tudo passa: o domínio sósia tem os seus próprios SPF, DKIM e DMARC. A política de banque.example só cobre banque.example.", de: "Alles besteht: Die Doppelgänger-Domain hat eigenes SPF, DKIM und DMARC. Die Richtlinie von banque.example gilt nur für banque.example.", ru: "Всё проходит: у домена-двойника свои SPF, DKIM и DMARC. Политика banque.example распространяется только на banque.example." }
    },
    noteEnv: { fr: "SPF et DKIM passent… pour attaquant.example. Sans alignement sur le domaine affiché dans From, ils ne prouvent rien : c'est ce que DMARC ajoute.", en: "SPF and DKIM pass… for attaquant.example. Without alignment with the domain shown in From, they prove nothing: that is what DMARC adds.", es: "SPF y DKIM pasan… para attaquant.example. Sin alineación con el dominio mostrado en From, no prueban nada: eso es lo que añade DMARC.", pt: "SPF e DKIM passam… para attaquant.example. Sem alinhamento com o domínio mostrado em From, não provam nada: é isso que o DMARC acrescenta.", de: "SPF und DKIM bestehen… für attaquant.example. Ohne Ausrichtung auf die in From angezeigte Domain beweisen sie nichts: Genau das ergänzt DMARC.", ru: "SPF и DKIM проходят… для attaquant.example. Без совпадения с доменом, показанным в From, они ничего не доказывают: это и добавляет DMARC." },
    noteFwd: { fr: "Un transfert change l'adresse IP d'envoi : SPF échoue. Seule une signature DKIM, qui survit au relais, sauve le message. Avec p=reject, ne jamais compter sur SPF seul.", en: "Forwarding changes the sending IP: SPF fails. Only a DKIM signature, which survives relaying, saves the message. With p=reject, never rely on SPF alone.", es: "Un reenvío cambia la IP de envío: SPF falla. Solo una firma DKIM, que sobrevive al reenvío, salva el mensaje. Con p=reject, no contar nunca solo con SPF.", pt: "Um reencaminhamento muda o IP de envio: o SPF falha. Só uma assinatura DKIM, que sobrevive ao reenvio, salva a mensagem. Com p=reject, nunca contar só com o SPF.", de: "Eine Weiterleitung ändert die Absender-IP: SPF schlägt fehl. Nur eine DKIM-Signatur, die das Weiterleiten übersteht, rettet die Nachricht. Mit p=reject nie allein auf SPF setzen.", ru: "Пересылка меняет IP отправителя: SPF не проходит. Спасает только подпись DKIM, которая переживает пересылку. С p=reject никогда не полагайся на один SPF." },
    noteLook: { fr: "Contre un domaine sosie, DMARC ne peut rien : surveiller les enregistrements de noms proches, et former les utilisateurs à vérifier l'adresse complète.", en: "Against a lookalike domain, DMARC can do nothing: monitor registrations of similar names, and train users to check the full address.", es: "Contra un dominio parecido, DMARC no puede hacer nada: vigilar los registros de nombres similares y formar a los usuarios para comprobar la dirección completa.", pt: "Contra um domínio sósia, o DMARC nada pode: vigiar os registos de nomes parecidos e formar os utilizadores para verificar o endereço completo.", de: "Gegen eine Doppelgänger-Domain kann DMARC nichts tun: Registrierungen ähnlicher Namen überwachen und Nutzer schulen, die vollständige Adresse zu prüfen.", ru: "Против домена-двойника DMARC бессилен: следи за регистрацией похожих имён и учи пользователей проверять адрес целиком." }
  };
  function same6(s) { var o = {}; LANGS.forEach(function (l) { o[l] = s; }); return o; }
  function dmarcsim(root) {
    root.classList.add("ex-js");
    var out = root.querySelector(".sqlsim__query");
    var resEl = root.querySelector(".sqlsim__result");
    var note = root.querySelector(".sqlsim__note");
    var st = { msg: "spoof", cfg: { spf: false, dkim: false, policy: "absent" } };
    function render() {
      var r = dmarcRun(st.msg, st.cfg);
      var mark = function (txt, good) { return good ? '<span class="t-user">' + txt + "</span>" : txt; };
      var lines = [];
      lines.push("SPF (MAIL FROM " + esc(r.spfDom) + ") : " + r.spf + " · " + (r.spf === "pass" ? T(r.spfAl ? DMSG.al : DMSG.nal) : "—"));
      lines.push("DKIM" + (r.dkDom ? " (d=" + esc(r.dkDom) + ")" : "") + " : " + (r.dkim ? r.dkim + " · " + T(r.dkAl ? DMSG.al : DMSG.nal) : T(DMSG.absentSig)));
      var dm = "DMARC (From: " + esc(r.from) + ") : " + (r.pass ? "pass" : "fail");
      lines.push(r.pass ? mark(dm, !MAILS[st.msg].attacker) : MAILS[st.msg].attacker ? dm : '<span class="t-inj">' + dm + "</span>");
      lines.push(T(DMSG.lbl.policy) + " : " + T(DMSG.pol[r.policy]));
      var fate = T(DMSG.disp[r.disp]);
      lines.push(T(DMSG.lbl.verdict) + " : " + (MAILS[st.msg].attacker ? (r.disp === "inbox" ? '<span class="t-inj">' + fate + "</span>" : mark(fate, true)) : r.disp === "inbox" ? mark(fate, true) : '<span class="t-inj">' + fate + "</span>"));
      out.innerHTML = lines.join("<br>");
      resEl.className = "sqlsim__result sqlsim__result--" + r.outcome;
      var key = st.msg === "lookalike" ? "look" : MAILS[st.msg].attacker ? (r.outcome === "bad" ? "spoofBad" : r.outcome === "warn" ? "spoofWarn" : "spoofOk") : (r.outcome === "ok" ? "legitOk" : r.outcome === "warn" ? "legitWarn" : "legitBad");
      resEl.innerHTML = T(DMSG.res[key]);
      var n = st.msg === "envelope" ? DMSG.noteEnv : st.msg === "forward" && !st.cfg.dkim ? DMSG.noteFwd : st.msg === "lookalike" ? DMSG.noteLook : null;
      note.innerHTML = n ? T(n) : "";
      note.hidden = !n;
      root.querySelectorAll("[data-dcfg]").forEach(function (x) { x.disabled = st.msg === "lookalike"; });
    }
    root.addEventListener("click", function (e) {
      var b = e.target.closest("[data-dmsg], [data-dcfg], [data-dpol]");
      if (!b || !root.contains(b) || b.disabled) return;
      if (b.hasAttribute("data-dmsg")) {
        st.msg = b.getAttribute("data-dmsg");
        root.querySelectorAll("[data-dmsg]").forEach(function (x) { x.setAttribute("aria-pressed", x === b ? "true" : "false"); });
      } else if (b.hasAttribute("data-dpol")) {
        st.cfg.policy = b.getAttribute("data-dpol");
        root.querySelectorAll("[data-dpol]").forEach(function (x) { x.setAttribute("aria-pressed", x === b ? "true" : "false"); });
      } else {
        var k = b.getAttribute("data-dcfg");
        st.cfg[k] = !st.cfg[k];
        b.setAttribute("aria-pressed", st.cfg[k] ? "true" : "false");
      }
      render();
    });
    render();
  }

  /* ------------------------------------------------------------ calculateur d'empoisonnement de cache DNS
     RFC 5452 : identifiant de 16 bits ; ~64 000 ports source si aléatoires. Une course par fenêtre d'environ 100 ms
     (hypothèse : 10 courses/s en mode Kaminsky) ; sinon une course par expiration du cache (TTL d'un jour). */
  function dnsPoison(port, mode, k, dnssec) {
    if (dnssec) return { p: 0, n50: Infinity, sec: Infinity, level: "ok" };
    var space = 65536 * (port === "random" ? 64000 : 1);
    var p = Math.min(1, k / space);
    var n50 = p >= 1 ? 1 : Math.ceil(Math.log(0.5) / Math.log(1 - p));
    var sec = mode === "kaminsky" ? n50 / 10 : n50 * 86400;
    var year = 31557600;
    return { p: p, n50: n50, sec: sec, level: sec < 86400 ? "bad" : sec < 10 * year ? "warn" : "ok" };
  }
  var DNMSG = {
    p: { fr: "chance par course : 1 sur {n}", en: "chance per race: 1 in {n}", es: "probabilidad por carrera: 1 entre {n}", pt: "probabilidade por corrida: 1 em {n}", de: "Chance pro Wettlauf: 1 zu {n}", ru: "шанс на одну гонку: 1 из {n}" },
    n: { fr: "courses pour 50 % de chances : {n}", en: "races for a 50% chance: {n}", es: "carreras para un 50 % de probabilidad: {n}", pt: "corridas para 50 % de probabilidade: {n}", de: "Wettläufe für 50 % Chance: {n}", ru: "гонок для шанса 50 %: {n}" },
    sig: { fr: "Réponse forgée sans signature valide : le résolveur la rejette (SERVFAIL) et ne la met jamais en cache.", en: "Forged answer without a valid signature: the resolver rejects it (SERVFAIL) and never caches it.", es: "Respuesta falsificada sin firma válida: el resolutor la rechaza (SERVFAIL) y nunca la guarda en caché.", pt: "Resposta forjada sem assinatura válida: o resolvedor rejeita-a (SERVFAIL) e nunca a guarda em cache.", de: "Gefälschte Antwort ohne gültige Signatur: Der Resolver verwirft sie (SERVFAIL) und speichert sie nie im Cache.", ru: "Поддельный ответ без действительной подписи: резолвер отклоняет его (SERVFAIL) и не кеширует." },
    never: { fr: "impossible sans la clé de la zone", en: "impossible without the zone's key", es: "imposible sin la clave de la zona", pt: "impossível sem a chave da zona", de: "unmöglich ohne den Schlüssel der Zone", ru: "невозможно без ключа зоны" },
    v: {
      bad: { fr: "Cache empoisonné en moins d'une journée : tous les clients du résolveur sont envoyés chez l'attaquant.", en: "Cache poisoned in under a day: every client of the resolver is sent to the attacker.", es: "Caché envenenada en menos de un día: todos los clientes del resolutor van al atacante.", pt: "Cache envenenada em menos de um dia: todos os clientes do resolvedor vão parar ao atacante.", de: "Cache in weniger als einem Tag vergiftet: Alle Clients des Resolvers landen beim Angreifer.", ru: "Кеш отравлен меньше чем за сутки: все клиенты резолвера уходят к атакующему." },
      warn: { fr: "Faisable avec de la patience ou plus de débit : ralentit l'attaque sans l'empêcher.", en: "Feasible with patience or more bandwidth: slows the attack without preventing it.", es: "Factible con paciencia o más ancho de banda: frena el ataque sin impedirlo.", pt: "Viável com paciência ou mais débito: atrasa o ataque sem o impedir.", de: "Mit Geduld oder mehr Bandbreite machbar: bremst den Angriff, ohne ihn zu verhindern.", ru: "Осуществимо при терпении или большей пропускной способности: замедляет атаку, но не предотвращает её." },
      ok: { fr: "Hors de portée en pratique.", en: "Out of reach in practice.", es: "Fuera de alcance en la práctica.", pt: "Fora de alcance na prática.", de: "Praktisch außer Reichweite.", ru: "На практике недостижимо." }
    }
  };
  function dnscalc(root) {
    root.classList.add("ex-js");
    var st = { port: "fixed", mode: "kaminsky", k: "100", dnssec: "off" };
    var info = root.querySelector(".pwcalc__rate");
    var time = root.querySelector(".kcalc__time");
    var bar = root.querySelector(".kcalc__bar span");
    var verdict = root.querySelector(".kcalc__verdict");
    function num(n) { return LANGS.map(function (l) { return '<span lang="' + l + '">' + Math.round(n).toLocaleString(LOCALES[l]) + "</span>"; }).join(""); }
    function sub(msg, n) { return LANGS.map(function (l) { return '<span lang="' + l + '">' + msg[l].replace("{n}", Math.round(n).toLocaleString(LOCALES[l])) + "</span>"; }).join(""); }
    function render() {
      var r = dnsPoison(st.port, st.mode, +st.k, st.dnssec === "on");
      if (r.sec === Infinity) { info.innerHTML = T(DNMSG.sig); time.innerHTML = T(DNMSG.never); bar.style.width = "100%"; }
      else {
        info.innerHTML = sub(DNMSG.p, 1 / r.p) + "<br>" + sub(DNMSG.n, r.n50);
        time.innerHTML = duration(r.sec);
        bar.style.width = (Math.max(0.03, Math.min(1, (Math.log10(Math.max(r.sec, 1)) + 1) / 14)) * 100).toFixed(1) + "%";
      }
      root.setAttribute("data-level", r.level);
      verdict.innerHTML = T(DNMSG.v[r.level]);
    }
    root.addEventListener("click", function (e) {
      var b = e.target.closest("[data-dport], [data-dmode], [data-dk], [data-dsec]");
      if (!b || !root.contains(b)) return;
      var a = ["dport", "dmode", "dk", "dsec"].filter(function (x) { return b.hasAttribute("data-" + x); })[0];
      root.querySelectorAll("[data-" + a + "]").forEach(function (x) { x.setAttribute("aria-pressed", x === b ? "true" : "false"); });
      st[{ dport: "port", dmode: "mode", dk: "k", dsec: "dnssec" }[a]] = b.getAttribute("data-" + a);
      render();
    });
    render();
  }

  /* ------------------------------------------------------------ simulateur ARP spoofing / homme du milieu
     traffic : http | nohsts | hsts | clickthrough ; d : { dai, static, ids } */
  function arpRun(traffic, d) {
    d = d || {};
    if (["http", "nohsts", "hsts", "clickthrough"].indexOf(traffic) < 0) return null;
    var poisoned = !(d.dai || d["static"]);
    var r = { poisoned: poisoned, detected: poisoned && !!d.ids, blockedBy: d.dai ? "dai" : d["static"] ? "static" : null };
    if (!poisoned) { r.outcome = "ok"; r.res = "direct"; return r; }
    r.res = traffic;
    r.outcome = traffic === "hsts" ? "ok" : "bad";
    return r;
  }
  var AMSG = {
    table: { fr: "table ARP de la victime : 192.168.1.1 → {mac}", en: "victim's ARP table: 192.168.1.1 → {mac}", es: "tabla ARP de la víctima: 192.168.1.1 → {mac}", pt: "tabela ARP da vítima: 192.168.1.1 → {mac}", de: "ARP-Tabelle des Opfers: 192.168.1.1 → {mac}", ru: "ARP-таблица жертвы: 192.168.1.1 → {mac}" },
    gw: { fr: "passerelle (02:00:00:00:00:01)", en: "gateway (02:00:00:00:00:01)", es: "puerta de enlace (02:00:00:00:00:01)", pt: "gateway (02:00:00:00:00:01)", de: "Gateway (02:00:00:00:00:01)", ru: "шлюз (02:00:00:00:00:01)" },
    att: { fr: "attaquant (02:00:00:00:00:66)", en: "attacker (02:00:00:00:00:66)", es: "atacante (02:00:00:00:00:66)", pt: "atacante (02:00:00:00:00:66)", de: "Angreifer (02:00:00:00:00:66)", ru: "атакующий (02:00:00:00:00:66)" },
    dai: { fr: "le commutateur compare la réponse ARP à la table DHCP : l'adresse 192.168.1.1 n'appartient pas à ce port, paquet jeté", en: "the switch compares the ARP reply with the DHCP table: 192.168.1.1 does not belong to this port, packet dropped", es: "el conmutador compara la respuesta ARP con la tabla DHCP: 192.168.1.1 no pertenece a este puerto, paquete descartado", pt: "o comutador compara a resposta ARP com a tabela DHCP: 192.168.1.1 não pertence a esta porta, pacote descartado", de: "der Switch vergleicht die ARP-Antwort mit der DHCP-Tabelle: 192.168.1.1 gehört nicht zu diesem Port, Paket verworfen", ru: "коммутатор сверяет ARP-ответ с таблицей DHCP: 192.168.1.1 не принадлежит этому порту, пакет отброшен" },
    "static": { fr: "entrée ARP statique pour la passerelle : la réponse de l'attaquant est ignorée", en: "static ARP entry for the gateway: the attacker's reply is ignored", es: "entrada ARP estática para la puerta de enlace: la respuesta del atacante se ignora", pt: "entrada ARP estática para o gateway: a resposta do atacante é ignorada", de: "statischer ARP-Eintrag für das Gateway: Die Antwort des Angreifers wird ignoriert", ru: "статическая ARP-запись для шлюза: ответ атакующего игнорируется" },
    forged: { fr: "réponses ARP gratuites répétées : « 192.168.1.1 est à 02:00:00:00:00:66 »", en: "repeated gratuitous ARP replies: \"192.168.1.1 is at 02:00:00:00:00:66\"", es: "respuestas ARP gratuitas repetidas: «192.168.1.1 está en 02:00:00:00:00:66»", pt: "respostas ARP gratuitas repetidas: «192.168.1.1 está em 02:00:00:00:00:66»", de: "wiederholte Gratuitous-ARP-Antworten: „192.168.1.1 ist bei 02:00:00:00:00:66“", ru: "повторяющиеся самопроизвольные ARP-ответы: «192.168.1.1 находится по 02:00:00:00:00:66»" },
    ids: { fr: "alerte de la sonde : la passerelle a changé d'adresse MAC, une MAC répond pour plusieurs IP", en: "sensor alert: the gateway changed MAC address, one MAC answers for several IPs", es: "alerta de la sonda: la puerta de enlace cambió de MAC, una MAC responde por varias IP", pt: "alerta da sonda: o gateway mudou de endereço MAC, uma MAC responde por vários IP", de: "Sensor-Alarm: Das Gateway hat die MAC gewechselt, eine MAC antwortet für mehrere IPs", ru: "тревога датчика: шлюз сменил MAC-адрес, один MAC отвечает за несколько IP" },
    lbl: { atk: { fr: "attaque", en: "attack", es: "ataque", pt: "ataque", de: "Angriff", ru: "атака" }, net: { fr: "réseau", en: "network", es: "red", pt: "rede", de: "Netz", ru: "сеть" }, det: { fr: "détection", en: "detection", es: "detección", pt: "deteção", de: "Erkennung", ru: "обнаружение" }, flow: { fr: "trafic", en: "traffic", es: "tráfico", pt: "tráfego", de: "Verkehr", ru: "трафик" } },
    flow: {
      direct: { fr: "victime → passerelle, en direct", en: "victim → gateway, directly", es: "víctima → puerta de enlace, directo", pt: "vítima → gateway, diretamente", de: "Opfer → Gateway, direkt", ru: "жертва → шлюз напрямую" },
      mitm: { fr: "victime → attaquant → passerelle (relais transparent)", en: "victim → attacker → gateway (transparent relay)", es: "víctima → atacante → puerta de enlace (relé transparente)", pt: "vítima → atacante → gateway (retransmissão transparente)", de: "Opfer → Angreifer → Gateway (transparentes Relay)", ru: "жертва → атакующий → шлюз (прозрачный ретранслятор)" }
    },
    res: {
      direct: { fr: "L'empoisonnement échoue : le trafic va directement à la passerelle.", en: "The poisoning fails: traffic goes straight to the gateway.", es: "El envenenamiento falla: el tráfico va directo a la puerta de enlace.", pt: "O envenenamento falha: o tráfego vai diretamente para o gateway.", de: "Die Vergiftung scheitert: Der Verkehr geht direkt zum Gateway.", ru: "Отравление не удалось: трафик идёт прямо на шлюз." },
      http: { fr: "En HTTP, l'attaquant lit l'identifiant et le mot de passe en clair, et peut modifier les pages.", en: "Over HTTP, the attacker reads the username and password in clear text, and can modify pages.", es: "En HTTP, el atacante lee el usuario y la contraseña en claro y puede modificar las páginas.", pt: "Em HTTP, o atacante lê o utilizador e a palavra-passe em claro e pode modificar as páginas.", de: "Über HTTP liest der Angreifer Benutzername und Passwort im Klartext und kann Seiten verändern.", ru: "По HTTP атакующий читает логин и пароль открытым текстом и может изменять страницы." },
      nohsts: { fr: "La victime tape <code>banque.example</code> : la première requête part en HTTP. L'attaquant la garde en HTTP et parle lui-même en HTTPS au site (« SSL stripping »).", en: "The victim types <code>banque.example</code>: the first request goes out over HTTP. The attacker keeps the victim on HTTP and speaks HTTPS to the site themselves (\"SSL stripping\").", es: "La víctima escribe <code>banque.example</code>: la primera petición sale en HTTP. El atacante la mantiene en HTTP y habla él mismo en HTTPS con el sitio («SSL stripping»).", pt: "A vítima escreve <code>banque.example</code>: o primeiro pedido sai em HTTP. O atacante mantém-na em HTTP e fala ele próprio em HTTPS com o site («SSL stripping»).", de: "Das Opfer tippt <code>banque.example</code>: Die erste Anfrage geht per HTTP raus. Der Angreifer hält es auf HTTP und spricht selbst HTTPS mit der Website („SSL-Stripping“).", ru: "Жертва вводит <code>banque.example</code>: первый запрос уходит по HTTP. Атакующий оставляет её на HTTP, а сам общается с сайтом по HTTPS («SSL stripping»)." },
      hsts: { fr: "HSTS force le HTTPS dès la première requête et le certificat de l'attaquant est refusé : il voit à qui tu parles et peut couper, mais ne lit ni ne modifie rien.", en: "HSTS forces HTTPS from the first request and the attacker's certificate is refused: they see who you talk to and can cut the line, but read and modify nothing.", es: "HSTS fuerza HTTPS desde la primera petición y el certificado del atacante se rechaza: ve con quién hablas y puede cortar, pero no lee ni modifica nada.", pt: "O HSTS força o HTTPS desde o primeiro pedido e o certificado do atacante é recusado: vê com quem falas e pode cortar, mas não lê nem modifica nada.", de: "HSTS erzwingt HTTPS ab der ersten Anfrage, und das Zertifikat des Angreifers wird abgelehnt: Er sieht, mit wem du sprichst, und kann trennen, aber nichts lesen oder ändern.", ru: "HSTS включает HTTPS с первого запроса, а сертификат атакующего отвергается: он видит, с кем ты общаешься, и может оборвать связь, но ничего не читает и не меняет." },
      clickthrough: { fr: "Le navigateur affiche un avertissement de certificat ; en cliquant « continuer », la victime accepte le certificat de l'attaquant, qui déchiffre tout.", en: "The browser shows a certificate warning; by clicking \"continue\", the victim accepts the attacker's certificate, who then decrypts everything.", es: "El navegador muestra una advertencia de certificado; al pulsar «continuar», la víctima acepta el certificado del atacante, que lo descifra todo.", pt: "O navegador mostra um aviso de certificado; ao clicar «continuar», a vítima aceita o certificado do atacante, que decifra tudo.", de: "Der Browser zeigt eine Zertifikatswarnung; mit Klick auf „Weiter“ akzeptiert das Opfer das Zertifikat des Angreifers, der alles entschlüsselt.", ru: "Браузер показывает предупреждение о сертификате; нажав «продолжить», жертва принимает сертификат атакующего, и тот всё расшифровывает." }
    }
  };
  function arpsim(root) {
    root.classList.add("ex-js");
    var out = root.querySelector(".sqlsim__query");
    var resEl = root.querySelector(".sqlsim__result");
    var st = { traffic: "http", d: {} };
    function sub(msg, mac) { return LANGS.map(function (l) { return '<span lang="' + l + '">' + msg[l].replace("{mac}", mac[l]) + "</span>"; }).join(""); }
    function render() {
      var r = arpRun(st.traffic, st.d);
      var lines = [T(AMSG.lbl.atk) + " : " + T(AMSG.forged)];
      if (r.blockedBy) lines.push(T(AMSG.lbl.net) + " : " + '<span class="t-user">' + T(AMSG[r.blockedBy]) + "</span>");
      var tbl = sub(AMSG.table, r.poisoned ? AMSG.att : AMSG.gw);
      lines.push(r.poisoned ? '<span class="t-inj">' + tbl + "</span>" : tbl);
      if (r.detected) lines.push(T(AMSG.lbl.det) + " : " + '<span class="t-user">' + T(AMSG.ids) + "</span>");
      lines.push(T(AMSG.lbl.flow) + " : " + T(AMSG.flow[r.poisoned ? "mitm" : "direct"]));
      out.innerHTML = lines.join("<br>");
      resEl.className = "sqlsim__result sqlsim__result--" + r.outcome;
      resEl.innerHTML = T(AMSG.res[r.res]);
    }
    root.addEventListener("click", function (e) {
      var b = e.target.closest("[data-traffic], [data-adef]");
      if (!b || !root.contains(b)) return;
      if (b.hasAttribute("data-traffic")) {
        st.traffic = b.getAttribute("data-traffic");
        root.querySelectorAll("[data-traffic]").forEach(function (x) { x.setAttribute("aria-pressed", x === b ? "true" : "false"); });
      } else {
        var k = b.getAttribute("data-adef");
        st.d[k] = !st.d[k];
        b.setAttribute("aria-pressed", st.d[k] ? "true" : "false");
      }
      render();
    });
    render();
  }

  /* ------------------------------------------------------------ atelier de règle Sigma
     Événements fictifs de création de processus (Sysmon 1). cfg : { pwsh, ofn, abbr, fEnc, fAzure } */
  var SIG_EVENTS = [
    { img: "C:\\Windows\\System32\\WindowsPowerShell\\v1.0\\powershell.exe", ofn: "PowerShell.EXE", cmd: "powershell.exe -NoProfile -EncodedCommand JABzAD0ATgBlAHcA…", parent: "C:\\Program Files\\Microsoft Office\\root\\Office16\\WINWORD.EXE", bad: true },
    { img: "C:\\Windows\\System32\\WindowsPowerShell\\v1.0\\powershell.exe", ofn: "PowerShell.EXE", cmd: "powershell.exe -w hidden -enc SQBFAFgAIAAoAE4A…", parent: "C:\\Windows\\System32\\cmd.exe", bad: true },
    { img: "C:\\Program Files\\PowerShell\\7\\pwsh.exe", ofn: "pwsh.dll", cmd: "pwsh.exe -ec JABjAD0AJwBo…", parent: "C:\\Windows\\explorer.exe", bad: true },
    { img: "C:\\Windows\\System32\\WindowsPowerShell\\v1.0\\powershell.exe", ofn: "PowerShell.EXE", cmd: "powershell.exe -nop -e JABwAD0AJwBo…", parent: "C:\\Windows\\System32\\mshta.exe", bad: true },
    { img: "C:\\Users\\Public\\updater.exe", ofn: "PowerShell.EXE", cmd: "C:\\Users\\Public\\updater.exe -enc JABzAD0AJwB…", parent: "C:\\Program Files\\Microsoft Office\\root\\Office16\\EXCEL.EXE", bad: true },
    { img: "C:\\Windows\\System32\\WindowsPowerShell\\v1.0\\powershell.exe", ofn: "PowerShell.EXE", cmd: "powershell.exe -NoProfile -File C:\\IT\\inventaire.ps1", parent: "C:\\Windows\\System32\\svchost.exe", bad: false },
    { img: "C:\\Windows\\System32\\WindowsPowerShell\\v1.0\\powershell.exe", ofn: "PowerShell.EXE", cmd: "powershell.exe -Command Set-Content journal.txt 'ok' -Encoding UTF8", parent: "C:\\Windows\\System32\\cmd.exe", bad: false },
    { img: "C:\\Windows\\System32\\WindowsPowerShell\\v1.0\\powershell.exe", ofn: "PowerShell.EXE", cmd: "powershell.exe -ExecutionPolicy Bypass -EncodedCommand JABlAHIA…", parent: "C:\\Packages\\Plugins\\Microsoft.GuestConfiguration.ConfigurationforWindows\\1.29\\gc_worker.exe", bad: false },
    { img: "C:\\Windows\\System32\\cmd.exe", ofn: "Cmd.Exe", cmd: "cmd.exe /c echo -enc test", parent: "C:\\Windows\\explorer.exe", bad: false },
    { img: "C:\\Windows\\System32\\notepad.exe", ofn: "NOTEPAD.EXE", cmd: "notepad.exe C:\\IT\\notes.txt", parent: "C:\\Windows\\explorer.exe", bad: false }
  ];
  var SIG_ABBR = [" -e ", " -en ", " -enc ", " -enco", " -ec "];
  function sigmaRule(cfg) {
    var imgs = ["\\powershell.exe"].concat(cfg.pwsh ? ["\\pwsh.exe"] : []);
    return { imgs: imgs, ofn: cfg.ofn ? ["PowerShell.EXE", "pwsh.dll"] : null, cli: cfg.abbr ? SIG_ABBR : [" -EncodedCommand "] };
  }
  /* Sémantique Sigma : endswith / contains insensibles à la casse ; liste de valeurs = OU ; éléments de liste de sélection = OU */
  function sigmaMatch(ev, cfg) {
    var r = sigmaRule(cfg), lc = function (s) { return String(s).toLowerCase(); };
    var img = r.imgs.some(function (v) { return lc(ev.img).slice(-v.length) === lc(v); }) ||
              !!(r.ofn && r.ofn.some(function (v) { return lc(ev.ofn) === lc(v); }));
    var cmd = " " + ev.cmd + " ";                 /* une valeur en fin de ligne reste trouvable */
    var cli = r.cli.some(function (v) { return lc(cmd).indexOf(lc(v)) >= 0; });
    var fEnc = cfg.fEnc && lc(cmd).indexOf(" -encoding ") >= 0;
    var fAz = cfg.fAzure && lc(ev.parent).indexOf("\\gc_worker.exe") >= 0;
    return img && cli && !fEnc && !fAz;
  }
  function sigmaEval(cfg) {
    var res = SIG_EVENTS.map(function (ev) {
      var m = sigmaMatch(ev, cfg);
      return { m: m, bad: ev.bad, kind: m ? (ev.bad ? "tp" : "fp") : (ev.bad ? "fn" : "tn") };
    });
    var c = { tp: 0, fp: 0, fn: 0, tn: 0 };
    res.forEach(function (x) { c[x.kind]++; });
    return { events: res, counts: c };
  }
  function sigmaYaml(cfg) {
    var r = sigmaRule(cfg), y = [];
    y.push("title: PowerShell Launched With an Encoded Command");
    y.push("status: experimental");
    y.push("logsource:");
    y.push("  category: process_creation");
    y.push("  product: windows");
    y.push("detection:");
    if (r.ofn) {
      y.push("  selection_img:");
      y.push("    - Image|endswith:");
      r.imgs.forEach(function (v) { y.push("        - '" + v + "'"); });
      y.push("    - OriginalFileName:");
      r.ofn.forEach(function (v) { y.push("        - '" + v + "'"); });
    } else {
      y.push("  selection_img:");
      y.push("    Image|endswith:");
      r.imgs.forEach(function (v) { y.push("      - '" + v + "'"); });
    }
    y.push("  selection_cli:");
    y.push("    CommandLine|contains:");
    r.cli.forEach(function (v) { y.push("      - '" + v + "'"); });
    if (cfg.fEnc) { y.push("  filter_encoding:"); y.push("    CommandLine|contains: ' -Encoding '"); }
    if (cfg.fAzure) { y.push("  filter_azure:"); y.push("    ParentImage|contains: '\\gc_worker.exe'"); }
    y.push("  condition: all of selection_*" + (cfg.fEnc || cfg.fAzure ? " and not 1 of filter_*" : ""));
    y.push("level: medium");
    y.push("tags:");
    y.push("  - attack.execution");
    y.push("  - attack.t1059.001");
    return y.join("\n");
  }
  var SGMSG = {
    kind: { tp: { fr: "détecté", en: "detected", es: "detectado", pt: "detetado", de: "erkannt", ru: "обнаружено" }, fn: { fr: "manqué", en: "missed", es: "no detectado", pt: "falhado", de: "verpasst", ru: "пропущено" }, fp: { fr: "faux positif", en: "false positive", es: "falso positivo", pt: "falso positivo", de: "Fehlalarm", ru: "ложное срабатывание" }, tn: { fr: "ignoré à raison", en: "rightly ignored", es: "ignorado con razón", pt: "ignorado com razão", de: "zu Recht ignoriert", ru: "верно пропущено" } },
    mal: { fr: "malveillant", en: "malicious", es: "malicioso", pt: "malicioso", de: "bösartig", ru: "вредоносно" },
    ben: { fr: "légitime", en: "legitimate", es: "legítimo", pt: "legítimo", de: "legitim", ru: "легитимно" },
    parent: { fr: "parent", en: "parent", es: "padre", pt: "pai", de: "Eltern", ru: "родитель" },
    score: { fr: "Détections : {tp}/5 · Manqués : {fn} · Faux positifs : {fp}", en: "Detections: {tp}/5 · Missed: {fn} · False positives: {fp}", es: "Detecciones: {tp}/5 · No detectados: {fn} · Falsos positivos: {fp}", pt: "Deteções: {tp}/5 · Falhados: {fn} · Falsos positivos: {fp}", de: "Erkannt: {tp}/5 · Verpasst: {fn} · Fehlalarme: {fp}", ru: "Обнаружено: {tp}/5 · Пропущено: {fn} · Ложных срабатываний: {fp}" },
    perfect: { fr: "Règle équilibrée : les cinq lancements malveillants sont vus, aucun bruit pour l'analyste. Reste à l'éprouver sur de vrais journaux.", en: "Balanced rule: all five malicious launches are caught, no noise for the analyst. It still has to be tested on real logs.", es: "Regla equilibrada: se ven los cinco lanzamientos maliciosos, sin ruido para el analista. Falta probarla con registros reales.", pt: "Regra equilibrada: os cinco lançamentos maliciosos são vistos, sem ruído para o analista. Falta testá-la em registos reais.", de: "Ausgewogene Regel: Alle fünf bösartigen Starts werden erkannt, kein Rauschen für den Analysten. Bleibt der Test mit echten Logs.", ru: "Сбалансированное правило: все пять вредоносных запусков замечены, аналитику не мешает шум. Осталось проверить на настоящих журналах." },
    narrow: { fr: "Règle trop étroite : des variantes passent (abréviations, PowerShell 7, binaire renommé).", en: "Rule too narrow: variants slip through (abbreviations, PowerShell 7, renamed binary).", es: "Regla demasiado estrecha: se cuelan variantes (abreviaturas, PowerShell 7, binario renombrado).", pt: "Regra demasiado estreita: passam variantes (abreviaturas, PowerShell 7, binário renomeado).", de: "Regel zu eng: Varianten rutschen durch (Abkürzungen, PowerShell 7, umbenannte Binärdatei).", ru: "Правило слишком узкое: проскакивают варианты (сокращения, PowerShell 7, переименованный файл)." },
    noisy: { fr: "Règle bruyante : des usages légitimes déclenchent des alertes. Chaque faux positif coûte du temps d'analyste et use la confiance dans la règle.", en: "Noisy rule: legitimate uses raise alerts. Every false positive costs analyst time and wears down trust in the rule.", es: "Regla ruidosa: usos legítimos generan alertas. Cada falso positivo cuesta tiempo de analista y desgasta la confianza en la regla.", pt: "Regra ruidosa: usos legítimos disparam alertas. Cada falso positivo custa tempo de analista e gasta a confiança na regra.", de: "Laute Regel: Legitime Nutzungen lösen Alarme aus. Jeder Fehlalarm kostet Analystenzeit und schwächt das Vertrauen in die Regel.", ru: "Шумное правило: легитимные действия вызывают тревоги. Каждое ложное срабатывание отнимает время аналитика и подрывает доверие к правилу." },
    both: { fr: "Règle à la fois trop étroite et bruyante : elle manque des attaques et réveille l'analyste pour rien.", en: "Rule both too narrow and noisy: it misses attacks and wakes the analyst for nothing.", es: "Regla a la vez estrecha y ruidosa: se le escapan ataques y molesta al analista para nada.", pt: "Regra ao mesmo tempo estreita e ruidosa: falha ataques e incomoda o analista por nada.", de: "Regel zugleich zu eng und zu laut: Sie verpasst Angriffe und weckt den Analysten umsonst.", ru: "Правило и узкое, и шумное: пропускает атаки и зря тревожит аналитика." }
  };
  function sigmasim(root) {
    root.classList.add("ex-js");
    var yaml = root.querySelector(".sqlsim__query");
    var list = root.querySelector(".sigsim__events");
    var resEl = root.querySelector(".sqlsim__result");
    var cfg = {};
    function render() {
      yaml.textContent = sigmaYaml(cfg);
      var r = sigmaEval(cfg);
      list.innerHTML = r.events.map(function (x, i) {
        var ev = SIG_EVENTS[i];
        return '<li class="sigsim__ev sigsim__ev--' + x.kind + '"><span class="sigsim__tag">' + T(SGMSG.kind[x.kind]) + "</span> " +
          '<span class="sigsim__truth">' + T(ev.bad ? SGMSG.mal : SGMSG.ben) + "</span>" +
          '<code class="sigsim__cmd">' + esc(ev.cmd) + "</code>" +
          '<span class="sigsim__parent">' + T(SGMSG.parent) + " : " + esc(ev.parent.split("\\").pop()) + "</span></li>";
      }).join("");
      var c = r.counts, key = c.fn === 0 && c.fp === 0 ? "perfect" : c.fn > 0 && c.fp > 0 ? "both" : c.fn > 0 ? "narrow" : "noisy";
      resEl.className = "sqlsim__result sqlsim__result--" + (key === "perfect" ? "ok" : key === "both" ? "bad" : "warn");
      var score = LANGS.map(function (l) { return '<span lang="' + l + '">' + SGMSG.score[l].replace("{tp}", c.tp).replace("{fn}", c.fn).replace("{fp}", c.fp) + "</span>"; }).join("");
      resEl.innerHTML = "<strong>" + score + "</strong><br>" + T(SGMSG[key]);
    }
    root.addEventListener("click", function (e) {
      var b = e.target.closest("[data-sig]");
      if (!b || !root.contains(b)) return;
      var k = b.getAttribute("data-sig");
      cfg[k] = !cfg[k];
      b.setAttribute("aria-pressed", cfg[k] ? "true" : "false");
      render();
    });
    render();
  }

  /* ------------------------------------------------------------ exercice de crise (réponse à incident)
     Les questions et retours sont dans la page (6 langues) ; data-grade = ok | warn | bad sur chaque option. */
  function irScore(grades) {
    var n = grades.length, ok = 0, answered = 0;
    grades.forEach(function (g) { if (g) answered++; if (g === "ok") ok++; });
    var level = answered < n ? "pending" : ok === n ? "ok" : ok >= n - 2 ? "warn" : "bad";
    return { ok: ok, answered: answered, total: n, level: level };
  }
  var IMSG = {
    pending: { fr: "Décisions prises : {a}/{n}. Bonnes décisions : {ok}.", en: "Decisions made: {a}/{n}. Good decisions: {ok}.", es: "Decisiones tomadas: {a}/{n}. Buenas decisiones: {ok}.", pt: "Decisões tomadas: {a}/{n}. Boas decisões: {ok}.", de: "Getroffene Entscheidungen: {a}/{n}. Gute Entscheidungen: {ok}.", ru: "Принято решений: {a}/{n}. Верных: {ok}." },
    ok: { fr: "{ok}/{n} : incident maîtrisé, preuves conservées, obligations tenues, et l'organisation en sort plus solide.", en: "{ok}/{n}: incident contained, evidence preserved, obligations met, and the organization comes out stronger.", es: "{ok}/{n}: incidente controlado, pruebas conservadas, obligaciones cumplidas y la organización sale reforzada.", pt: "{ok}/{n}: incidente controlado, provas preservadas, obrigações cumpridas e a organização sai mais sólida.", de: "{ok}/{n}: Vorfall eingedämmt, Beweise gesichert, Pflichten erfüllt, und die Organisation geht gestärkt daraus hervor.", ru: "{ok}/{n}: инцидент под контролем, доказательства сохранены, обязательства выполнены, а организация стала устойчивее." },
    warn: { fr: "{ok}/{n} : l'essentiel est sauvé, mais certaines décisions coûtent du temps, des preuves ou de la confiance. Relis les retours en orange et rouge.", en: "{ok}/{n}: the essentials are saved, but some decisions cost time, evidence or trust. Reread the orange and red feedback.", es: "{ok}/{n}: lo esencial se salva, pero algunas decisiones cuestan tiempo, pruebas o confianza. Relee los comentarios en naranja y rojo.", pt: "{ok}/{n}: o essencial está salvo, mas algumas decisões custam tempo, provas ou confiança. Relê os comentários a laranja e vermelho.", de: "{ok}/{n}: Das Wichtigste ist gerettet, aber einige Entscheidungen kosten Zeit, Beweise oder Vertrauen. Lies die orangen und roten Hinweise noch einmal.", ru: "{ok}/{n}: главное спасено, но некоторые решения стоят времени, доказательств или доверия. Перечитай оранжевые и красные пояснения." },
    bad: { fr: "{ok}/{n} : l'attaquant garde la main ou revient. Reprends les décisions en rouge : confiner sans détruire, mesurer le périmètre, éradiquer avant de restaurer.", en: "{ok}/{n}: the attacker keeps control or comes back. Revisit the red decisions: contain without destroying, scope, eradicate before restoring.", es: "{ok}/{n}: el atacante conserva el control o vuelve. Revisa las decisiones en rojo: contener sin destruir, medir el alcance, erradicar antes de restaurar.", pt: "{ok}/{n}: o atacante mantém o controlo ou volta. Revê as decisões a vermelho: conter sem destruir, medir o perímetro, erradicar antes de restaurar.", de: "{ok}/{n}: Der Angreifer behält die Kontrolle oder kommt zurück. Überarbeite die roten Entscheidungen: eindämmen ohne zu zerstören, Umfang bestimmen, beseitigen vor dem Wiederherstellen.", ru: "{ok}/{n}: атакующий сохраняет контроль или возвращается. Пересмотри красные решения: сдерживать, не уничтожая, определить масштаб, устранить до восстановления." }
  };
  function irsim(root) {
    root.classList.add("ex-js");
    var qs = Array.prototype.slice.call(root.querySelectorAll(".irsim__q"));
    var resEl = root.querySelector(".sqlsim__result");
    function render() {
      var grades = qs.map(function (q) { var b = q.querySelector('[data-grade][aria-pressed="true"]'); return b ? b.getAttribute("data-grade") : null; });
      var r = irScore(grades);
      var msg = IMSG[r.level === "pending" ? "pending" : r.level];
      resEl.className = "sqlsim__result sqlsim__result--" + (r.level === "pending" ? "warn" : r.level);
      resEl.innerHTML = LANGS.map(function (l) { return '<span lang="' + l + '">' + msg[l].replace("{a}", r.answered).replace("{n}", r.total).replace("{n}", r.total).replace("{ok}", r.ok) + "</span>"; }).join("");
    }
    root.addEventListener("click", function (e) {
      var b = e.target.closest("[data-grade]");
      if (!b || !root.contains(b)) return;
      var q = b.closest(".irsim__q");
      q.querySelectorAll("[data-grade]").forEach(function (x) { x.setAttribute("aria-pressed", x === b ? "true" : "false"); });
      q.querySelectorAll(".irsim__fb").forEach(function (f) { f.hidden = f.getAttribute("data-for") !== b.getAttribute("data-opt"); });
      q.setAttribute("data-state", b.getAttribute("data-grade"));
      render();
    });
    render();
  }

  /* ------------------------------------------------------------ visualisation d'un débordement de pile (x86-64, petit-boutiste)
     Cadre simplifié : char nom[16], [canari 8], RBP sauvegardé 8, adresse de retour 8. Aucun code n'est exécuté. */
  var BOF_CANARY = [0x00, 0xa3, 0x5f, 0x19, 0xc2, 0x7e, 0x44, 0xd8];
  var BOF_RBP = [0x40, 0x1f, 0x2e, 0x4b, 0xfc, 0x7f, 0x00, 0x00];   /* 0x00007ffc4b2e1f40 */
  var BOF_RET = [0x89, 0x51, 0x55, 0x55, 0x55, 0x55, 0x00, 0x00];   /* 0x0000555555555189 */
  function bofRun(input, mode, prot) {
    prot = prot || {};
    var bytes = [];
    var s = String(input).slice(0, 64);
    for (var i = 0; i < s.length; i++) { var c = s.charCodeAt(i); bytes.push(c > 126 || c < 32 ? 0x3f : c); }
    if (mode === "bounded") bytes = bytes.slice(0, 15);       /* fgets(nom, sizeof nom, …) : 15 caractères + NUL */
    bytes.push(0x00);                                        /* terminateur écrit par la copie */
    var regions = [{ k: "buf", init: Array(16).fill(0xcc) }];
    if (prot.canary) regions.push({ k: "canary", init: BOF_CANARY });
    regions.push({ k: "rbp", init: BOF_RBP }, { k: "ret", init: BOF_RET });
    var mem = [], changed = {};
    regions.forEach(function (r) { r.init.forEach(function (b, j) { mem.push({ k: r.k, b: b, orig: b, w: false, j: j }); }); });
    for (var p = 0; p < bytes.length && p < mem.length; p++) {
      mem[p].w = true; mem[p].b = bytes[p];
      if (mem[p].k !== "buf" && bytes[p] !== mem[p].orig) changed[mem[p].k] = true;
    }
    var over = Math.max(0, bytes.length - 16);
    var ret = mem.filter(function (m) { return m.k === "ret"; }).map(function (m) { return m.b; });
    var retHex = "0x" + ret.slice().reverse().map(function (b) { return (b < 16 ? "0" : "") + b.toString(16); }).join("");
    var outcome, res;
    if (changed.canary) { outcome = "warn"; res = "smash"; }
    else if (changed.ret) { outcome = prot.nx && prot.aslr ? "warn" : "bad"; res = prot.nx && prot.aslr ? "retHard" : "ret"; }
    else if (changed.rbp) { outcome = "warn"; res = "rbp"; }
    else { outcome = "ok"; res = over > 0 ? "nulOnly" : "fits"; }
    return { mem: mem, over: over, changed: changed, retHex: retHex, outcome: outcome, res: res, len: bytes.length - 1 };
  }
  var BMSG = {
    region: { buf: { fr: "nom[16]", en: "nom[16]", es: "nom[16]", pt: "nom[16]", de: "nom[16]", ru: "nom[16]" }, canary: { fr: "canari", en: "canary", es: "canario", pt: "canário", de: "Canary", ru: "канарейка" }, rbp: { fr: "RBP sauvegardé", en: "saved RBP", es: "RBP guardado", pt: "RBP guardado", de: "gesicherter RBP", ru: "сохранённый RBP" }, ret: { fr: "adresse de retour", en: "return address", es: "dirección de retorno", pt: "endereço de retorno", de: "Rücksprungadresse", ru: "адрес возврата" } },
    info: { fr: "{n} octet(s) copiés + le zéro final · débordement : {o} octet(s) · adresse de retour lue par <code>ret</code> : <code>{r}</code>", en: "{n} byte(s) copied + the final zero · overflow: {o} byte(s) · return address read by <code>ret</code>: <code>{r}</code>", es: "{n} byte(s) copiados + el cero final · desbordamiento: {o} byte(s) · dirección de retorno leída por <code>ret</code>: <code>{r}</code>", pt: "{n} byte(s) copiados + o zero final · transbordo: {o} byte(s) · endereço de retorno lido por <code>ret</code>: <code>{r}</code>", de: "{n} Byte(s) kopiert + abschließende Null · Überlauf: {o} Byte(s) · von <code>ret</code> gelesene Rücksprungadresse: <code>{r}</code>", ru: "скопировано байт: {n} + завершающий ноль · переполнение, байт: {o} · адрес возврата, который прочитает <code>ret</code>: <code>{r}</code>" },
    res: {
      fits: { fr: "Tout tient dans le tampon : rien d'autre n'est touché.", en: "Everything fits in the buffer: nothing else is touched.", es: "Todo cabe en el búfer: no se toca nada más.", pt: "Tudo cabe no buffer: nada mais é tocado.", de: "Alles passt in den Puffer: Nichts anderes wird berührt.", ru: "Всё помещается в буфер: больше ничего не затронуто." },
      nulOnly: { fr: "Seul le zéro final déborde, sur un octet qui valait déjà zéro : rien ne change. Un caractère de plus et ce ne serait plus vrai.", en: "Only the final zero overflows, onto a byte that was already zero: nothing changes. One more character and that would no longer hold.", es: "Solo se desborda el cero final, sobre un byte que ya valía cero: no cambia nada. Un carácter más y dejaría de ser así.", pt: "Só o zero final transborda, sobre um byte que já valia zero: nada muda. Mais um carácter e deixaria de ser assim.", de: "Nur die abschließende Null läuft über, auf ein Byte, das schon null war: Nichts ändert sich. Ein Zeichen mehr, und das gilt nicht mehr.", ru: "Переполняет только завершающий ноль, и попадает он на байт, который и так был нулём: ничего не меняется. Ещё один символ — и это уже не так." },
      rbp: { fr: "Le pointeur de cadre sauvegardé est écrasé : l'appelant repartira avec une pile faussée, plantage probable. L'adresse de retour est encore intacte, pour l'instant.", en: "The saved frame pointer is overwritten: the caller will resume with a corrupted stack, a likely crash. The return address is still intact, for now.", es: "El puntero de marco guardado queda sobrescrito: el llamador seguirá con una pila corrupta, cuelgue probable. La dirección de retorno sigue intacta, por ahora.", pt: "O ponteiro de quadro guardado é sobrescrito: o chamador continuará com uma pilha corrompida, falha provável. O endereço de retorno ainda está intacto, por agora.", de: "Der gesicherte Framepointer ist überschrieben: Der Aufrufer läuft mit beschädigtem Stack weiter, ein Absturz ist wahrscheinlich. Die Rücksprungadresse ist noch intakt, vorerst.", ru: "Сохранённый указатель кадра перезаписан: вызывающая функция продолжит с испорченным стеком, вероятен сбой. Адрес возврата пока цел." },
      ret: { fr: "L'adresse de retour est écrasée par l'entrée : à <code>ret</code>, le processeur saute là où l'entrée l'a décidé. Avec des « A », c'est un plantage ; avec des octets choisis, c'est un détournement du programme.", en: "The return address is overwritten by the input: at <code>ret</code>, the CPU jumps wherever the input decided. With \"A\"s it is a crash; with chosen bytes it is a hijack of the program.", es: "La dirección de retorno queda sobrescrita por la entrada: en <code>ret</code>, el procesador salta adonde la entrada decidió. Con «A» es un cuelgue; con bytes elegidos, es un secuestro del programa.", pt: "O endereço de retorno é sobrescrito pela entrada: no <code>ret</code>, o processador salta para onde a entrada decidiu. Com «A» é uma falha; com bytes escolhidos é um desvio do programa.", de: "Die Rücksprungadresse wird von der Eingabe überschrieben: Bei <code>ret</code> springt der Prozessor dorthin, wo die Eingabe es bestimmt. Mit „A“ ist es ein Absturz, mit gewählten Bytes eine Übernahme des Programms.", ru: "Адрес возврата перезаписан вводом: на <code>ret</code> процессор переходит туда, куда указал ввод. С буквами «A» это сбой, с подобранными байтами — перехват управления программой." },
      retHard: { fr: "L'adresse de retour est écrasée, mais NX interdit d'exécuter du code placé sur la pile et l'ASLR rend les adresses imprévisibles : plantage, et une exploitation bien plus difficile. La faille, elle, est toujours là.", en: "The return address is overwritten, but NX forbids running code placed on the stack and ASLR makes addresses unpredictable: a crash, and much harder exploitation. The flaw itself is still there.", es: "La dirección de retorno está sobrescrita, pero NX impide ejecutar código colocado en la pila y ASLR vuelve imprevisibles las direcciones: cuelgue y una explotación mucho más difícil. El fallo, eso sí, sigue ahí.", pt: "O endereço de retorno é sobrescrito, mas o NX impede executar código colocado na pilha e o ASLR torna os endereços imprevisíveis: falha, e uma exploração muito mais difícil. A falha em si continua lá.", de: "Die Rücksprungadresse ist überschrieben, aber NX verbietet, Code auf dem Stack auszuführen, und ASLR macht Adressen unvorhersehbar: Absturz und eine viel schwierigere Ausnutzung. Die Lücke selbst bleibt.", ru: "Адрес возврата перезаписан, но NX запрещает исполнять код, размещённый в стеке, а ASLR делает адреса непредсказуемыми: сбой и гораздо более трудная эксплуатация. Сама уязвимость при этом остаётся." },
      smash: { fr: "Le canari a changé : avant même <code>ret</code>, le programme détecte la corruption et s'arrête (« stack smashing detected »). Pas de détournement, mais un arrêt brutal.", en: "The canary changed: even before <code>ret</code>, the program detects the corruption and stops (\"stack smashing detected\"). No hijack, but an abrupt stop.", es: "El canario cambió: antes incluso de <code>ret</code>, el programa detecta la corrupción y se detiene («stack smashing detected»). Sin secuestro, pero con una parada brusca.", pt: "O canário mudou: antes mesmo do <code>ret</code>, o programa deteta a corrupção e para («stack smashing detected»). Sem desvio, mas com uma paragem brusca.", de: "Der Canary hat sich geändert: Noch vor <code>ret</code> erkennt das Programm die Beschädigung und bricht ab („stack smashing detected“). Keine Übernahme, aber ein harter Abbruch.", ru: "Канарейка изменилась: ещё до <code>ret</code> программа обнаруживает повреждение и останавливается («stack smashing detected»). Перехвата нет, но есть аварийное завершение." }
    }
  };
  function bofsim(root) {
    root.classList.add("ex-js");
    var inp = root.querySelector('[name="sim-bof"]');
    var grid = root.querySelector(".bofsim__stack");
    var info = root.querySelector(".bofsim__info");
    var resEl = root.querySelector(".sqlsim__result");
    var st = { mode: "strcpy", prot: {} };
    function hex(b) { return (b < 16 ? "0" : "") + b.toString(16); }
    function render() {
      var r = bofRun(inp.value, st.mode, st.prot);
      var rows = [], order = ["ret", "rbp", "canary", "buf"];
      order.forEach(function (k) {
        var cells = r.mem.filter(function (m) { return m.k === k; });
        if (!cells.length) return;
        for (var off = cells.length - 8; off >= 0; off -= 8) {
          var chunk = cells.slice(off, off + 8);
          var label = T(BMSG.region[k]) + (k === "buf" ? (off ? " [8–15]" : " [0–7]") : "");
          var tds = chunk.map(function (m) {
            var cls = "bofsim__cell" + (m.w ? (m.k === "buf" ? " is-w" : (m.b !== m.orig ? " is-hit" : " is-same")) : "");
            var ch = m.w && m.b >= 32 && m.b < 127 ? esc(String.fromCharCode(m.b)) : "";
            return '<span class="' + cls + '"><b>' + hex(m.b) + "</b>" + (ch ? "<i>" + ch + "</i>" : "") + "</span>";
          }).join("");
          rows.push('<div class="bofsim__row bofsim__row--' + k + '"><span class="bofsim__lbl">' + label + "</span>" + tds + "</div>");
        }
      });
      grid.innerHTML = rows.join("");
      info.innerHTML = LANGS.map(function (l) { return '<span lang="' + l + '">' + BMSG.info[l].replace("{n}", r.len).replace("{o}", r.over).replace("{r}", r.retHex) + "</span>"; }).join("");
      resEl.className = "sqlsim__result sqlsim__result--" + r.outcome;
      resEl.innerHTML = T(BMSG.res[r.res]);
    }
    root.addEventListener("click", function (e) {
      var b = e.target.closest("[data-bmode], [data-bprot], [data-example]");
      if (!b || !root.contains(b)) return;
      if (b.hasAttribute("data-example")) inp.value = b.getAttribute("data-example");
      else if (b.hasAttribute("data-bmode")) {
        st.mode = b.getAttribute("data-bmode");
        root.querySelectorAll("[data-bmode]").forEach(function (x) { x.setAttribute("aria-pressed", x === b ? "true" : "false"); });
      } else {
        var k = b.getAttribute("data-bprot");
        st.prot[k] = !st.prot[k];
        b.setAttribute("aria-pressed", st.prot[k] ? "true" : "false");
      }
      render();
    });
    inp.addEventListener("input", render);
    root.querySelector(".sqlsim__form").addEventListener("submit", function (e) { e.preventDefault(); });
    render();
  }

  /* ------------------------------------------------------------ simulateur XSS / CSP */
  var XMSG = {
    escaped: { fr: "Les caractères spéciaux sont transformés en entités (<code>&amp;lt;</code>, <code>&amp;quot;</code>…) : le navigateur affiche ta saisie comme du texte et ne l'interprète jamais comme du HTML.", en: "Special characters are turned into entities (<code>&amp;lt;</code>, <code>&amp;quot;</code>…): the browser shows your input as text and never interprets it as HTML.", es: "Los caracteres especiales se convierten en entidades (<code>&amp;lt;</code>, <code>&amp;quot;</code>…): el navegador muestra tu entrada como texto y nunca la interpreta como HTML.", pt: "Os carateres especiais são transformados em entidades (<code>&amp;lt;</code>, <code>&amp;quot;</code>…): o navegador mostra a tua entrada como texto e nunca a interpreta como HTML.", de: "Sonderzeichen werden zu Entitäten (<code>&amp;lt;</code>, <code>&amp;quot;</code>…): Der Browser zeigt deine Eingabe als Text an und interpretiert sie nie als HTML.", ru: "Специальные символы превращаются в сущности (<code>&amp;lt;</code>, <code>&amp;quot;</code>…): браузер показывает твой ввод как текст и никогда не читает его как HTML." },
    clean: { fr: "Cette saisie ne contient rien de dangereux, mais le code n'échappe rien : la faille est bien là, seule la saisie est sage. Essaie un exemple.", en: "This input contains nothing dangerous, but the code escapes nothing: the flaw is there, only the input is well-behaved. Try an example.", es: "Esta entrada no contiene nada peligroso, pero el código no escapa nada: el fallo está ahí, solo la entrada es inofensiva. Prueba un ejemplo.", pt: "Esta entrada não contém nada perigoso, mas o código não escapa nada: a falha está lá, só a entrada é inofensiva. Experimenta um exemplo.", de: "Diese Eingabe enthält nichts Gefährliches, aber der Code escapt nichts: Die Lücke ist da, nur die Eingabe ist harmlos. Probiere ein Beispiel.", ru: "В этом вводе нет ничего опасного, но код ничего не экранирует: уязвимость есть, просто ввод безобиден. Попробуй пример." },
    markup: { fr: "Du HTML a été injecté : la mise en page peut être détournée (faux formulaire, lien trompeur). Aucun script ne s'exécute ici, mais la porte est ouverte.", en: "HTML was injected: the layout can be hijacked (fake form, misleading link). No script runs here, but the door is open.", es: "Se inyectó HTML: el diseño puede desviarse (formulario falso, enlace engañoso). Aquí no se ejecuta ningún script, pero la puerta está abierta.", pt: "Foi injetado HTML: a apresentação pode ser desviada (formulário falso, ligação enganosa). Aqui não corre nenhum script, mas a porta está aberta.", de: "HTML wurde eingeschleust: Das Layout lässt sich kapern (gefälschtes Formular, irreführender Link). Hier läuft kein Skript, aber die Tür steht offen.", ru: "HTML внедрён: вёрстку можно подменить (поддельная форма, обманчивая ссылка). Скрипт здесь не выполняется, но дверь открыта." },
    exec: { fr: "XSS : {n} élément(s) exécutable(s). Le navigateur exécute ce code avec les droits du site.", en: "XSS: {n} executable element(s). The browser runs this code with the site's privileges.", es: "XSS: {n} elemento(s) ejecutable(s). El navegador ejecuta este código con los privilegios del sitio.", pt: "XSS: {n} elemento(s) executável(eis). O navegador executa este código com os privilégios do site.", de: "XSS: {n} ausführbare(s) Element(e). Der Browser führt diesen Code mit den Rechten der Website aus.", ru: "XSS: исполняемых элементов — {n}. Браузер выполняет этот код с правами сайта." },
    blocked: { fr: "La CSP bloque l'exécution ({n} élément(s) refusé(s), erreur dans la console). Mais la faille d'injection existe toujours : la CSP limite les dégâts, elle ne corrige rien.", en: "The CSP blocks execution ({n} element(s) refused, error in the console). But the injection flaw is still there: the CSP limits the damage, it fixes nothing.", es: "La CSP bloquea la ejecución ({n} elemento(s) rechazado(s), error en la consola). Pero el fallo de inyección sigue ahí: la CSP limita los daños, no corrige nada.", pt: "A CSP bloqueia a execução ({n} elemento(s) recusado(s), erro na consola). Mas a falha de injeção continua lá: a CSP limita os danos, não corrige nada.", de: "Die CSP blockiert die Ausführung ({n} Element(e) abgelehnt, Fehler in der Konsole). Die Injektionslücke besteht aber weiter: Die CSP begrenzt den Schaden, sie behebt nichts.", ru: "CSP блокирует выполнение (отклонено элементов: {n}, ошибка в консоли). Но уязвимость внедрения никуда не делась: CSP ограничивает ущерб, а не исправляет её." },
    noteRaw: { fr: "En rouge : ce que le navigateur interprète comme du balisage ou du code, et non plus comme du texte.", en: "In red: what the browser interprets as markup or code, no longer as text.", es: "En rojo: lo que el navegador interpreta como marcado o código, ya no como texto.", pt: "A vermelho: o que o navegador interpreta como marcação ou código, já não como texto.", de: "Rot: was der Browser als Markup oder Code interpretiert, nicht mehr als Text.", ru: "Красным: то, что браузер читает как разметку или код, а не как текст." },
    noteEsc: { fr: "En vert : ta saisie, devenue inoffensive. Compare avec le mode « Sans protection ».", en: "In green: your input, now harmless. Compare with “No protection” mode.", es: "En verde: tu entrada, ya inofensiva. Compárala con el modo «Sin protección».", pt: "A verde: a tua entrada, agora inofensiva. Compara com o modo «Sem proteção».", de: "Grün: deine Eingabe, jetzt harmlos. Vergleiche mit dem Modus „Ohne Schutz“.", ru: "Зелёным: твой ввод, теперь безвредный. Сравни с режимом «Без защиты»." },
    header: { fr: "en-tête envoyé par le serveur", en: "header sent by the server", es: "cabecera enviada por el servidor", pt: "cabeçalho enviado pelo servidor", de: "vom Server gesendeter Header", ru: "заголовок, отправленный сервером" }
  };

  /* Analyse de balises en temps linéaire : chaque boucle avance d'au moins un caractère (pas de regex à retour arrière). */
  function scanTags(h) {
    var out = [], i = 0, n = h.length;
    while (i < n) {
      if (h[i] !== "<") { i++; continue; }
      var m = /^<([A-Za-z][A-Za-z0-9]*)/.exec(h.slice(i, i + 24));
      if (!m) { i++; continue; }
      var tag = { name: m[1].toLowerCase(), start: i, end: n, attrs: [] };
      i += m[0].length;
      while (i < n && h[i] !== ">") {
        if (/[\s\/]/.test(h[i])) { i++; continue; }
        var ns = i;
        while (i < n && !/[\s=>\/]/.test(h[i])) i++;
        var an = h.slice(ns, i).toLowerCase(), val = "", j = i;
        while (j < n && /\s/.test(h[j])) j++;
        if (h[j] === "=") {
          j++;
          while (j < n && /\s/.test(h[j])) j++;
          if (h[j] === '"' || h[j] === "'") {
            var e = h.indexOf(h[j], j + 1);
            if (e < 0) e = n;
            val = h.slice(j + 1, e);
            i = Math.min(n, e + 1);
          } else {
            var vs = j;
            while (j < n && !/[\s>]/.test(h[j])) j++;
            val = h.slice(vs, j);
            i = j;
          }
        }
        tag.attrs.push({ name: an, value: val, start: ns, end: i });
      }
      tag.end = Math.min(n, i + 1);
      out.push(tag);
      i++;
    }
    return out;
  }

  /* html : page produite ; mask[k] vrai si le caractère k vient de la saisie ; csp : script-src 'self' sans unsafe-inline */
  function xssAnalyze(html, mask, csp) {
    var found = [];
    function userIn(a, b) { for (var k = a; k < b; k++) if (mask[k]) return true; return false; }
    scanTags(html).forEach(function (tg) {
      var own = !!mask[tg.start];
      if (own && tg.name === "script") {
        var src = tg.attrs.filter(function (a) { return a.name === "src"; })[0];
        var same = !!src && /^\/(?!\/)/.test(src.value);
        found.push({ kind: "script", start: tg.start, end: tg.end, exec: true, blocked: csp && !same });
      } else if (own) {
        found.push({ kind: "markup", start: tg.start, end: tg.end, exec: false, blocked: false });
      }
      tg.attrs.forEach(function (a) {
        if (!userIn(a.start, a.end)) return;
        if (/^on[a-z]+$/.test(a.name)) {
          found.push({ kind: "handler", start: a.start, end: a.end, exec: true, blocked: csp });
        } else if (/^(href|src|action|formaction|data)$/.test(a.name) &&
                   /^javascript:/i.test(a.value.replace(/[\s\u0000-\u001f]/g, ""))) {
          found.push({ kind: "jsurl", start: a.start, end: a.end, exec: true, blocked: csp });
        }
      });
    });
    return found;
  }

  function xsssim(root) {
    root.classList.add("ex-js");
    var inp = root.querySelector('[name="sim-xss"]');
    var out = root.querySelector(".sqlsim__query");
    var hdr = root.querySelector(".sqlsim__params");
    var res = root.querySelector(".sqlsim__result");
    var note = root.querySelector(".sqlsim__note");
    var st = { mode: "raw", ctx: "text", csp: "off" };
    function htmlEsc(s) { return String(s).replace(/[&<>"']/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]; }); }
    function render() {
      var raw = inp.value.slice(0, 200);
      var val = st.mode === "esc" ? htmlEsc(raw) : raw;
      var tpl = st.ctx === "text" ? ['<p class="comment">', "</p>"] : ['<input name="q" value="', '">'];
      var html = tpl[0] + val + tpl[1], mask = [];
      for (var k = 0; k < html.length; k++) mask.push(k >= tpl[0].length && k < tpl[0].length + val.length);
      var csp = st.csp === "on";
      var found = xssAnalyze(html, mask, csp);
      var flag = new Array(html.length);
      found.forEach(function (f) { for (var q = f.start; q < f.end && q < html.length; q++) flag[q] = true; });
      var s = "", i = 0;
      while (i < html.length) {
        var cls = flag[i] ? "t-inj" : mask[i] ? "t-user" : "", j = i;
        while (j < html.length && (flag[j] ? "t-inj" : mask[j] ? "t-user" : "") === cls) j++;
        s += cls ? '<span class="' + cls + '">' + esc(html.slice(i, j)) + "</span>" : esc(html.slice(i, j));
        i = j;
      }
      out.innerHTML = s;
      hdr.hidden = !csp;
      hdr.innerHTML = csp ? T(XMSG.header) + " : <span class=\"t-user\">Content-Security-Policy: script-src 'self'</span>" : "";
      var execs = found.filter(function (f) { return f.exec; });
      var live = execs.filter(function (f) { return !f.blocked; });
      var markup = found.filter(function (f) { return f.kind === "markup"; });
      var cls2, msg;
      if (st.mode === "esc") { cls2 = "ok"; msg = T(XMSG.escaped); }
      else if (live.length) { cls2 = "bad"; msg = T(XMSG.exec, { n: live.length }); }
      else if (execs.length) { cls2 = "warn"; msg = T(XMSG.blocked, { n: execs.length }); }
      else if (markup.length) { cls2 = "warn"; msg = T(XMSG.markup); }
      else { cls2 = "warn"; msg = T(XMSG.clean); }
      res.className = "sqlsim__result sqlsim__result--" + cls2;
      res.innerHTML = msg;
      note.innerHTML = st.mode === "esc" ? T(XMSG.noteEsc) : found.length ? T(XMSG.noteRaw) : "";
      note.hidden = !note.innerHTML;
    }
    root.addEventListener("click", function (e) {
      var b = e.target.closest("[data-mode], [data-ctx], [data-csp], [data-example]");
      if (!b || !root.contains(b)) return;
      if (b.hasAttribute("data-example")) { inp.value = b.getAttribute("data-example"); }
      else {
        var attr = b.hasAttribute("data-mode") ? "data-mode" : b.hasAttribute("data-ctx") ? "data-ctx" : "data-csp";
        st[attr.slice(5)] = b.getAttribute(attr);
        root.querySelectorAll("[" + attr + "]").forEach(function (x) { x.setAttribute("aria-pressed", x === b ? "true" : "false"); });
      }
      render();
    });
    inp.addEventListener("input", render);
    root.querySelector(".sqlsim__form").addEventListener("submit", function (e) { e.preventDefault(); });
    render();
  }

  /* ------------------------------------------------------------ simulateur CSRF / SameSite */
  var CMSG = {
    legit: { fr: "Requête légitime : elle vient de la banque elle-même, le cookie est envoyé et la requête est acceptée.", en: "Legitimate request: it comes from the bank itself, the cookie is sent and the request is accepted.", es: "Petición legítima: viene del propio banco, la cookie se envía y la petición se acepta.", pt: "Pedido legítimo: vem do próprio banco, o cookie é enviado e o pedido é aceite.", de: "Legitime Anfrage: Sie kommt von der Bank selbst, das Cookie wird gesendet und die Anfrage akzeptiert.", ru: "Законный запрос: он идёт с самого банка, cookie отправляется, запрос принимается." },
    bad: { fr: "CSRF réussie : le navigateur a joint le cookie de session et le serveur ne peut pas savoir que la requête vient d'un autre site. L'action est exécutée.", en: "CSRF succeeded: the browser attached the session cookie and the server cannot know the request comes from another site. The action is carried out.", es: "CSRF lograda: el navegador adjuntó la cookie de sesión y el servidor no puede saber que la petición viene de otro sitio. La acción se ejecuta.", pt: "CSRF bem-sucedida: o navegador anexou o cookie de sessão e o servidor não consegue saber que o pedido vem de outro site. A ação é executada.", de: "CSRF erfolgreich: Der Browser hat das Sitzungscookie angehängt, und der Server kann nicht erkennen, dass die Anfrage von einer anderen Seite kommt. Die Aktion wird ausgeführt.", ru: "CSRF удалась: браузер приложил cookie сессии, а сервер не может понять, что запрос пришёл с другого сайта. Действие выполнено." },
    samesite: { fr: "Cookie retenu par le navigateur ({ss}) : la requête arrive sans session et la banque la refuse.", en: "Cookie held back by the browser ({ss}): the request arrives without a session and the bank refuses it.", es: "Cookie retenida por el navegador ({ss}): la petición llega sin sesión y el banco la rechaza.", pt: "Cookie retido pelo navegador ({ss}): o pedido chega sem sessão e o banco recusa-o.", de: "Cookie vom Browser zurückgehalten ({ss}): Die Anfrage kommt ohne Sitzung an, und die Bank lehnt sie ab.", ru: "Cookie удержано браузером ({ss}): запрос приходит без сессии, и банк его отклоняет." },
    method: { fr: "Le cookie part, mais la méthode ne correspond pas à l'action : refusée. Ce n'est pas une protection, une requête adaptée (autre scénario) passerait.", en: "The cookie goes out, but the method does not match the action: refused. This is not a protection, an adapted request (other scenario) would get through.", es: "La cookie sale, pero el método no corresponde a la acción: rechazada. No es una protección, una petición adaptada (otro escenario) pasaría.", pt: "O cookie é enviado, mas o método não corresponde à ação: recusado. Não é uma proteção, um pedido adaptado (outro cenário) passaria.", de: "Das Cookie wird gesendet, aber die Methode passt nicht zur Aktion: abgelehnt. Das ist kein Schutz, eine angepasste Anfrage (anderes Szenario) käme durch.", ru: "Cookie отправляется, но метод не подходит для действия: отказ. Это не защита: подходящий запрос (другой сценарий) бы прошёл." },
    token: { fr: "Jeton anti-CSRF absent : l'attaquant ne peut ni le lire (même-origine) ni le deviner. La banque refuse, même si le cookie est parti.", en: "Anti-CSRF token missing: the attacker can neither read it (same-origin policy) nor guess it. The bank refuses, even though the cookie went out.", es: "Token anti-CSRF ausente: el atacante no puede leerlo (política de mismo origen) ni adivinarlo. El banco rechaza, aunque la cookie salió.", pt: "Token anti-CSRF ausente: o atacante não o consegue ler (política de mesma origem) nem adivinhar. O banco recusa, mesmo com o cookie enviado.", de: "Anti-CSRF-Token fehlt: Der Angreifer kann es weder lesen (Same-Origin-Policy) noch erraten. Die Bank lehnt ab, obwohl das Cookie mitging.", ru: "CSRF-токена нет: атакующий не может ни прочитать его (политика одного источника), ни угадать. Банк отказывает, хотя cookie ушло." },
    fetchmeta: { fr: "<code>Sec-Fetch-Site: cross-site</code> : le serveur refuse les requêtes qui modifient l'état venant d'un autre site, même avec le cookie.", en: "<code>Sec-Fetch-Site: cross-site</code>: the server refuses state-changing requests coming from another site, even with the cookie.", es: "<code>Sec-Fetch-Site: cross-site</code>: el servidor rechaza las peticiones que modifican el estado procedentes de otro sitio, incluso con la cookie.", pt: "<code>Sec-Fetch-Site: cross-site</code>: o servidor recusa os pedidos que alteram o estado vindos de outro site, mesmo com o cookie.", de: "<code>Sec-Fetch-Site: cross-site</code>: Der Server lehnt zustandsändernde Anfragen von einer anderen Seite ab, auch mit Cookie.", ru: "<code>Sec-Fetch-Site: cross-site</code>: сервер отклоняет запросы, меняющие состояние, с другого сайта, даже с cookie." },
    noteLax: { fr: "<code>Lax</code> laisse partir le cookie sur une navigation GET venue d'ailleurs : c'est pourquoi une action sensible ne doit jamais passer par un GET.", en: "<code>Lax</code> lets the cookie go on a GET navigation from elsewhere: this is why a sensitive action must never go through a GET.", es: "<code>Lax</code> deja salir la cookie en una navegación GET de otro sitio: por eso una acción sensible nunca debe pasar por un GET.", pt: "<code>Lax</code> deixa seguir o cookie numa navegação GET vinda de outro lado: é por isso que uma ação sensível nunca deve passar por um GET.", de: "<code>Lax</code> lässt das Cookie bei einer GET-Navigation von anderswo mitgehen: Deshalb darf eine sensible Aktion nie über GET laufen.", ru: "<code>Lax</code> отправляет cookie при GET-переходе с другого сайта: поэтому чувствительное действие никогда не должно идти через GET." },
    noteNone: { fr: "<code>SameSite=None</code> est le comportement historique : le cookie suit toutes les requêtes, d'où la CSRF. Il exige l'attribut <code>Secure</code>.", en: "<code>SameSite=None</code> is the historical behaviour: the cookie follows every request, hence CSRF. It requires the <code>Secure</code> attribute.", es: "<code>SameSite=None</code> es el comportamiento histórico: la cookie acompaña a todas las peticiones, de ahí el CSRF. Exige el atributo <code>Secure</code>.", pt: "<code>SameSite=None</code> é o comportamento histórico: o cookie acompanha todos os pedidos, daí o CSRF. Exige o atributo <code>Secure</code>.", de: "<code>SameSite=None</code> ist das historische Verhalten: Das Cookie begleitet jede Anfrage, daher CSRF. Es verlangt das Attribut <code>Secure</code>.", ru: "<code>SameSite=None</code> — историческое поведение: cookie сопровождает любые запросы, отсюда CSRF. Требуется атрибут <code>Secure</code>." },
    hdr: { fr: "cookie défini par la banque", en: "cookie set by the bank", es: "cookie definida por el banco", pt: "cookie definido pelo banco", de: "von der Bank gesetztes Cookie", ru: "cookie, заданное банком" },
    absent: { fr: "(absent : retenu par le navigateur)", en: "(absent: held back by the browser)", es: "(ausente: retenida por el navegador)", pt: "(ausente: retido pelo navegador)", de: "(fehlt: vom Browser zurückgehalten)", ru: "(нет: удержано браузером)" },
    noToken: { fr: "(absent : l'attaquant ne le connaît pas)", en: "(absent: the attacker does not know it)", es: "(ausente: el atacante no lo conoce)", pt: "(ausente: o atacante não o conhece)", de: "(fehlt: der Angreifer kennt es nicht)", ru: "(нет: атакующий его не знает)" }
  };

  /* Règles d'un attribut SameSite explicite. o = { ss: none|lax|strict, sc: link|form|img|same, act: get|post, def: none|token|fetchmeta } */
  function csrfEval(o) {
    var same = o.sc === "same";
    var method = o.sc === "form" ? "POST" : same ? o.act.toUpperCase() : "GET";
    var cookie = same || o.ss === "none" || (o.ss === "lax" && o.sc === "link");
    var methodOk = method === o.act.toUpperCase();
    var by = null;
    if (!cookie) by = "samesite";
    else if (!methodOk) by = "method";
    else if (!same && o.def === "token") by = "token";
    else if (!same && o.def === "fetchmeta") by = "fetchmeta";
    return { method: method, cookie: cookie, methodOk: methodOk, by: by, success: !same && by === null, legit: same && by === null };
  }

  function csrfsim(root) {
    root.classList.add("ex-js");
    var out = root.querySelector(".sqlsim__query");
    var hdr = root.querySelector(".sqlsim__params");
    var res = root.querySelector(".sqlsim__result");
    var note = root.querySelector(".sqlsim__note");
    var st = { ss: "none", sc: "form", act: "post", def: "none" };
    var attrs = ["ss", "sc", "act", "def"];
    function sync() {
      attrs.forEach(function (a) {
        root.querySelectorAll("[data-" + a + "]").forEach(function (b) { b.setAttribute("aria-pressed", b.getAttribute("data-" + a) === st[a] ? "true" : "false"); });
      });
    }
    function render() {
      var r = csrfEval(st), same = st.sc === "same";
      var path = "/transfer" + (r.method === "GET" ? "?to=attacker&amount=500" : "");
      var lines = [r.method + " " + path + " HTTP/1.1", "Host: bank.example"];
      if (!same && r.method === "POST") lines.push("Origin: https://evil.example");
      lines.push("Sec-Fetch-Site: " + (same ? "same-origin" : "cross-site"));
      var s = lines.map(esc).join("<br>") + "<br>";
      s += r.cookie ? '<span class="' + (same ? "" : "t-inj") + '">Cookie: session=a1b2…</span>'
                    : '<span class="t-user">Cookie: ' + T(CMSG.absent) + "</span>";
      if (st.def === "token") {
        s += "<br>" + (same ? "X-CSRF-Token: 7f3c…" : '<span class="t-user">X-CSRF-Token: ' + T(CMSG.noToken) + "</span>");
      }
      if (r.method === "POST") s += "<br><br>" + esc("to=" + (same ? "alice" : "attacker") + "&amount=" + (same ? "20" : "500"));
      out.innerHTML = s;
      hdr.innerHTML = T(CMSG.hdr) + " : <span class=\"t-user\">Set-Cookie: session=a1b2…; Secure; HttpOnly; SameSite=" + st.ss[0].toUpperCase() + st.ss.slice(1) + "</span>";
      var cls, msg;
      if (r.legit) { cls = "ok"; msg = T(CMSG.legit); }
      else if (r.success) { cls = "bad"; msg = T(CMSG.bad); }
      else if (r.by === "method") { cls = "warn"; msg = T(CMSG.method); }
      else if (r.by === "samesite") { cls = "ok"; msg = T(CMSG.samesite, { ss: "SameSite=" + st.ss[0].toUpperCase() + st.ss.slice(1) }); }
      else { cls = "ok"; msg = T(CMSG[r.by]); }
      res.className = "sqlsim__result sqlsim__result--" + cls;
      res.innerHTML = msg;
      note.innerHTML = st.ss === "none" ? T(CMSG.noteNone) : (st.ss === "lax" && st.sc === "link" && st.act === "get") ? T(CMSG.noteLax) : "";
      note.hidden = !note.innerHTML;
    }
    root.addEventListener("click", function (e) {
      var b = e.target.closest("[data-ss], [data-sc], [data-act], [data-def]");
      if (!b || !root.contains(b)) return;
      attrs.forEach(function (a) { if (b.hasAttribute("data-" + a)) st[a] = b.getAttribute("data-" + a); });
      sync();
      render();
    });
    sync();
    render();
  }

  /* ------------------------------------------------------------ simulateur SSRF (validation d'URL) */
  var DNS = { "cdn.example": "203.0.113.10", "internal.example": "10.0.4.7", "evil.example": "127.0.0.1", "redirect.example": "203.0.113.20", "localhost": "127.0.0.1" };
  var REDIR = { "redirect.example/go": "http://169.254.169.254/latest/meta-data/" };
  var ALLOW = ["cdn.example"];
  var SMSG = {
    bad: { fr: "SSRF : le serveur a joint {ip}, une ressource interne qu'un visiteur d'Internet ne peut pas atteindre. Si la réponse lui est renvoyée, il la lit.", en: "SSRF: the server reached {ip}, an internal resource that an Internet visitor cannot reach. If the response is returned to them, they can read it.", es: "SSRF: el servidor alcanzó {ip}, un recurso interno que un visitante de Internet no puede alcanzar. Si se le devuelve la respuesta, la lee.", pt: "SSRF: o servidor alcançou {ip}, um recurso interno que um visitante da Internet não consegue alcançar. Se a resposta lhe for devolvida, ele lê-a.", de: "SSRF: Der Server hat {ip} erreicht, eine interne Ressource, die ein Besucher aus dem Internet nicht erreicht. Wird ihm die Antwort zurückgegeben, kann er sie lesen.", ru: "SSRF: сервер достиг {ip} — внутреннего ресурса, недоступного посетителю из Интернета. Если ответ вернётся ему, он его прочитает." },
    okPublic: { fr: "Requête vers une ressource publique ({ip}) : c'est l'usage prévu de la fonction.", en: "Request to a public resource ({ip}): this is the intended use of the feature.", es: "Petición a un recurso público ({ip}): es el uso previsto de la función.", pt: "Pedido a um recurso público ({ip}): é a utilização prevista da função.", de: "Anfrage an eine öffentliche Ressource ({ip}): Das ist der vorgesehene Zweck der Funktion.", ru: "Запрос к публичному ресурсу ({ip}): это и есть задуманное использование функции." },
    scheme: { fr: "Bloqué : seuls http et https sont autorisés (la simulation ne couvre que ceux-là).", en: "Blocked: only http and https are allowed (the simulation covers only those).", es: "Bloqueado: solo se permiten http y https (la simulación solo cubre esos).", pt: "Bloqueado: só são permitidos http e https (a simulação só cobre esses).", de: "Blockiert: Nur http und https sind erlaubt (die Simulation deckt nur diese ab).", ru: "Заблокировано: разрешены только http и https (симуляция охватывает только их)." },
    deny: { fr: "Bloqué par la liste de blocage : le texte de l'hôte correspond à une entrée interdite.", en: "Blocked by the blocklist: the host text matches a forbidden entry.", es: "Bloqueado por la lista de bloqueo: el texto del host coincide con una entrada prohibida.", pt: "Bloqueado pela lista de bloqueio: o texto do host corresponde a uma entrada proibida.", de: "Von der Sperrliste blockiert: Der Host-Text entspricht einem verbotenen Eintrag.", ru: "Заблокировано чёрным списком: текст хоста совпадает с запрещённой записью." },
    notallowed: { fr: "Bloqué : cet hôte n'est pas dans la liste d'autorisation.", en: "Blocked: this host is not in the allowlist.", es: "Bloqueado: este host no está en la lista de permitidos.", pt: "Bloqueado: este host não está na lista de permissões.", de: "Blockiert: Dieser Host steht nicht in der Allowlist.", ru: "Заблокировано: этого хоста нет в белом списке." },
    internal: { fr: "Bloqué après résolution : l'adresse obtenue ({ip}) n'est pas publique (boucle locale, réseau privé ou lien local), quelle que soit la façon dont elle est écrite.", en: "Blocked after resolution: the resulting address ({ip}) is not public (loopback, private network or link-local), however it is written.", es: "Bloqueado tras la resolución: la dirección obtenida ({ip}) no es pública (loopback, red privada o enlace local), se escriba como se escriba.", pt: "Bloqueado após a resolução: o endereço obtido ({ip}) não é público (loopback, rede privada ou ligação local), seja como for escrito.", de: "Nach der Auflösung blockiert: Die erhaltene Adresse ({ip}) ist nicht öffentlich (Loopback, privates Netz oder Link-Local), egal wie sie geschrieben wird.", ru: "Заблокировано после разрешения: полученный адрес ({ip}) не публичный (loopback, частная сеть или link-local), как бы он ни был записан." },
    redirect: { fr: "Bloqué : le serveur répond par une redirection et ce mode refuse de les suivre. Sans cela, la première adresse publique aurait mené vers une cible interne.", en: "Blocked: the server answers with a redirect and this mode refuses to follow them. Otherwise the first, public address would have led to an internal target.", es: "Bloqueado: el servidor responde con una redirección y este modo se niega a seguirlas. De lo contrario, la primera dirección pública habría llevado a un destino interno.", pt: "Bloqueado: o servidor responde com um redirecionamento e este modo recusa segui-los. Caso contrário, o primeiro endereço, público, teria levado a um destino interno.", de: "Blockiert: Der Server antwortet mit einer Weiterleitung, und dieser Modus folgt ihnen nicht. Sonst hätte die erste, öffentliche Adresse zu einem internen Ziel geführt.", ru: "Заблокировано: сервер отвечает редиректом, а этот режим их не выполняет. Иначе первый, публичный адрес привёл бы к внутренней цели." },
    nx: { fr: "Erreur : ce nom n'existe pas dans le DNS fictif de la simulation.", en: "Error: this name does not exist in the simulation's fictional DNS.", es: "Error: este nombre no existe en el DNS ficticio de la simulación.", pt: "Erro: este nome não existe no DNS fictício da simulação.", de: "Fehler: Dieser Name existiert im fiktiven DNS der Simulation nicht.", ru: "Ошибка: такого имени нет в вымышленном DNS симуляции." },
    parse: { fr: "Erreur : URL illisible (la simulation attend schéma://hôte[:port]/chemin).", en: "Error: unreadable URL (the simulation expects scheme://host[:port]/path).", es: "Error: URL ilegible (la simulación espera esquema://host[:puerto]/ruta).", pt: "Erro: URL ilegível (a simulação espera esquema://host[:porta]/caminho).", de: "Fehler: URL nicht lesbar (die Simulation erwartet Schema://Host[:Port]/Pfad).", ru: "Ошибка: URL не читается (симуляция ждёт схема://хост[:порт]/путь)." },
    noteDeny: { fr: "Une liste de blocage compare du texte : la même adresse écrite en entier, en hexadécimal, abrégée, ou un nom de domaine qui pointe vers elle, passe à travers.", en: "A blocklist compares text: the same address written as an integer, in hexadecimal, abbreviated, or a domain name pointing to it, gets through.", es: "Una lista de bloqueo compara texto: la misma dirección escrita como entero, en hexadecimal, abreviada, o un nombre de dominio que apunte a ella, pasa.", pt: "Uma lista de bloqueio compara texto: o mesmo endereço escrito como inteiro, em hexadecimal, abreviado, ou um nome de domínio que aponte para ele, passa.", de: "Eine Sperrliste vergleicht Text: Dieselbe Adresse als Ganzzahl, hexadezimal oder abgekürzt geschrieben, oder ein darauf zeigender Domainname, kommt durch.", ru: "Чёрный список сравнивает текст: тот же адрес, записанный целым числом, в шестнадцатеричном виде, сокращённо или доменным именем, указывающим на него, проходит." },
    noteNone: { fr: "Sans contrôle, tout ce que le serveur peut joindre peut être demandé, y compris le service de métadonnées du cloud.", en: "With no check, anything the server can reach can be requested, including the cloud metadata service.", es: "Sin control, se puede pedir todo lo que el servidor pueda alcanzar, incluido el servicio de metadatos de la nube.", pt: "Sem controlo, pode pedir-se tudo o que o servidor consiga alcançar, incluindo o serviço de metadados da cloud.", de: "Ohne Prüfung kann alles angefragt werden, was der Server erreicht, auch der Metadatendienst der Cloud.", ru: "Без проверки можно запросить всё, что доступно серверу, включая сервис метаданных облака." },
    lbl: { host: { fr: "hôte lu", en: "host read", es: "host leído", pt: "host lido", de: "Host gelesen", ru: "хост" }, dns: { fr: "résolution", en: "resolution", es: "resolución", pt: "resolução", de: "Auflösung", ru: "разрешение" }, redir: { fr: "redirection vers", en: "redirect to", es: "redirección a", pt: "redirecionamento para", de: "Weiterleitung zu", ru: "редирект на" }, conn: { fr: "connexion à", en: "connecting to", es: "conexión a", pt: "ligação a", de: "Verbindung zu", ru: "соединение с" }, stop: { fr: "arrêt", en: "stopped", es: "detenido", pt: "parado", de: "gestoppt", ru: "остановлено" } }
  };

  function ssrfParse(u) {
    u = String(u).trim().slice(0, 300);
    var i = u.indexOf("://");
    if (i < 1 || i > 12) return null;
    var scheme = u.slice(0, i).toLowerCase();
    if (!/^[a-z][a-z0-9+.\-]*$/.test(scheme)) return null;
    var rest = u.slice(i + 3), e = rest.search(/[\/?#]/);
    var auth = e < 0 ? rest : rest.slice(0, e), path = e < 0 ? "/" : rest.slice(e);
    var at = auth.lastIndexOf("@");
    if (at >= 0) auth = auth.slice(at + 1);          /* ce qui précède @ est un identifiant, pas l'hôte */
    var host = auth, port = "";
    if (auth.charAt(0) === "[") {
      var rb = auth.indexOf("]");
      if (rb < 0) return null;
      host = auth.slice(0, rb + 1);
      var after = auth.slice(rb + 1);
      if (after) { if (!/^:\d{1,5}$/.test(after)) return null; port = after.slice(1); }
    } else {
      var c = auth.lastIndexOf(":");
      if (c >= 0) { host = auth.slice(0, c); port = auth.slice(c + 1); if (!/^\d{1,5}$/.test(port)) return null; }
    }
    if (!host) return null;
    return { scheme: scheme, host: host.toLowerCase(), port: port, path: path };
  }
  function numPart(s) {
    if (/^0x[0-9a-f]+$/i.test(s)) return parseInt(s, 16);
    if (/^0[0-7]+$/.test(s)) return parseInt(s, 8);
    if (/^(0|[1-9][0-9]*)$/.test(s)) return parseInt(s, 10);
    return NaN;
  }
  /* lecture « inet_aton » : 1 à 4 parties décimales, octales (0…) ou hexadécimales (0x…) ; la dernière remplit les octets restants */
  function toIPv4(h) {
    var p = h.split(".");
    if (p.length > 4) return null;
    var nums = p.map(numPart), i;
    for (i = 0; i < nums.length; i++) if (isNaN(nums[i])) return null;
    for (i = 0; i < nums.length - 1; i++) if (nums[i] > 255) return null;
    var last = nums[nums.length - 1];
    if (last >= Math.pow(256, 5 - nums.length)) return null;
    var out = nums.slice(0, -1);
    for (var k = 4 - out.length - 1; k >= 0; k--) out.push(Math.floor(last / Math.pow(256, k)) % 256);
    return out;
  }
  function isInternal(ip) {
    var a = ip[0], b = ip[1];
    return a === 127 || a === 10 || a === 0 || (a === 169 && b === 254) || (a === 172 && b >= 16 && b <= 31) ||
           (a === 192 && b === 168) || (a === 100 && b >= 64 && b <= 127);
  }
  function ssrfResolve(host) {
    if (host === "[::1]") return { ip: [127, 0, 0, 1], via: "ip" };
    var ip = toIPv4(host);
    if (ip) return { ip: ip, via: "ip" };
    if (Object.prototype.hasOwnProperty.call(DNS, host)) return { ip: toIPv4(DNS[host]), via: "dns" };
    return null;
  }
  /* mode : none | deny | allow | pub. Renvoie { outcome: fetched|blocked|error, reason, ip, internal, log:[{k,text,cls}] } */
  function ssrfRun(url, mode) {
    var log = [], p = ssrfParse(url);
    function stop(reason, extra) { var r = { outcome: "blocked", reason: reason, ip: null, internal: false, log: log }; for (var k in extra) r[k] = extra[k]; return r; }
    var sm = /^([a-z][a-z0-9+.\-]*):\/\//i.exec(String(url).trim().slice(0, 24));
    if (sm && sm[1].toLowerCase() !== "http" && sm[1].toLowerCase() !== "https") return stop("scheme");  /* le schéma d'abord : file:///… n'a même pas d'hôte */
    if (!p) return { outcome: "error", reason: "parse", ip: null, internal: false, log: log };
    log.push({ k: "host", text: p.host + (p.port ? ":" + p.port : "") });
    if (p.scheme !== "http" && p.scheme !== "https") return stop("scheme");
    if (mode === "deny") {
      var h = p.host;
      if (h === "localhost" || h === "127.0.0.1" || h === "169.254.169.254" || h === "0.0.0.0" || h === "[::1]" ||
          h.indexOf("10.") === 0 || h.indexOf("192.168.") === 0 || h.indexOf("172.16.") === 0) return stop("deny");
    }
    if (mode === "allow" && ALLOW.indexOf(p.host) < 0) return stop("notallowed");
    var hop = 0, cur = p, ip;
    for (;;) {
      var r = ssrfResolve(cur.host);
      if (!r) return { outcome: "error", reason: "nx", ip: null, internal: false, log: log };
      ip = r.ip;
      log.push({ k: "dns", text: cur.host + " → " + ip.join("."), internal: isInternal(ip) });
      if (mode === "pub" && isInternal(ip)) return stop("internal", { ip: ip.join(".") });
      var key = cur.host + cur.path.split(/[?#]/)[0];
      if (Object.prototype.hasOwnProperty.call(REDIR, key)) {
        if (mode === "pub" || mode === "allow") return stop("redirect");
        var nx = ssrfParse(REDIR[key]);
        log.push({ k: "redir", text: REDIR[key] });
        if (!nx || ++hop > 3) return { outcome: "error", reason: "parse", ip: null, internal: false, log: log };
        cur = nx;
        continue;
      }
      break;
    }
    log.push({ k: "conn", text: ip.join("."), internal: isInternal(ip) });
    return { outcome: "fetched", reason: null, ip: ip.join("."), internal: isInternal(ip), log: log };
  }

  function ssrfsim(root) {
    root.classList.add("ex-js");
    var inp = root.querySelector('[name="sim-ssrf"]');
    var out = root.querySelector(".sqlsim__query");
    var res = root.querySelector(".sqlsim__result");
    var note = root.querySelector(".sqlsim__note");
    var st = { df: "none" };
    function render() {
      var url = inp.value.slice(0, 200), r = ssrfRun(url, st.df);
      var lines = ['fetch("' + esc(url) + '")'];
      r.log.forEach(function (l) {
        lines.push(T(SMSG.lbl[l.k]) + " : " + (l.internal ? '<span class="t-inj">' + esc(l.text) + "</span>" : esc(l.text)));
      });
      if (r.outcome === "blocked") lines.push('<span class="t-user">' + T(SMSG.lbl.stop) + "</span>");
      out.innerHTML = lines.join("<br>");
      var cls, msg;
      if (r.outcome === "fetched") {
        if (r.internal) { cls = "bad"; msg = T(SMSG.bad, { ip: esc(r.ip) }); }
        else { cls = st.df === "deny" || st.df === "none" ? "warn" : "ok"; msg = T(SMSG.okPublic, { ip: esc(r.ip) }); }
      } else if (r.outcome === "blocked") { cls = "ok"; msg = T(SMSG[r.reason], { ip: esc(r.ip || "") }); }
      else { cls = "warn"; msg = T(SMSG[r.reason]); }
      res.className = "sqlsim__result sqlsim__result--" + cls;
      res.innerHTML = msg;
      note.innerHTML = st.df === "deny" && r.outcome === "fetched" && r.internal ? T(SMSG.noteDeny) : st.df === "none" && r.outcome === "fetched" && r.internal ? T(SMSG.noteNone) : "";
      note.hidden = !note.innerHTML;
    }
    root.addEventListener("click", function (e) {
      var b = e.target.closest("[data-df], [data-example]");
      if (!b || !root.contains(b)) return;
      if (b.hasAttribute("data-example")) inp.value = b.getAttribute("data-example");
      else {
        st.df = b.getAttribute("data-df");
        root.querySelectorAll("[data-df]").forEach(function (x) { x.setAttribute("aria-pressed", x === b ? "true" : "false"); });
      }
      render();
    });
    inp.addEventListener("input", render);
    root.querySelector(".sqlsim__form").addEventListener("submit", function (e) { e.preventDefault(); });
    render();
  }

  /* ------------------------------------------------------------ simulateur JWT (vérification de signature)
     Modèle purement logique : aucun jeton réel, aucune cryptographie. La « signature » n'est qu'une étiquette. */
  var TOK = {
    legit: { alg: "RS256", role: "user", sig: "issuer", forged: false },
    none: { alg: "none", role: "admin", sig: "none", forged: true },
    None: { alg: "None", role: "admin", sig: "none", forged: true },
    hs: { alg: "HS256", role: "admin", sig: "hmac-public", forged: true },
    tamper: { alg: "RS256", role: "admin", sig: "stale", forged: true }
  };
  var JMSG = {
    accLegit: { fr: "Accepté : c'est le jeton légitime, signé par l'émetteur. Le serveur te reconnaît comme « user ».", en: "Accepted: this is the legitimate token, signed by the issuer. The server recognises you as \"user\".", es: "Aceptado: es el token legítimo, firmado por el emisor. El servidor te reconoce como «user».", pt: "Aceite: é o token legítimo, assinado pelo emissor. O servidor reconhece-te como «user».", de: "Akzeptiert: Das ist das legitime Token, vom Aussteller signiert. Der Server erkennt dich als „user“.", ru: "Принят: это законный токен, подписанный эмитентом. Сервер признаёт тебя как «user»." },
    accNone: { fr: "Jeton falsifié accepté : le serveur a suivi alg=none et n'a vérifié aucune signature. N'importe qui peut se déclarer « admin ».", en: "Forged token accepted: the server followed alg=none and verified no signature. Anyone can claim to be \"admin\".", es: "Token falsificado aceptado: el servidor siguió alg=none y no verificó ninguna firma. Cualquiera puede declararse «admin».", pt: "Token falsificado aceite: o servidor seguiu alg=none e não verificou nenhuma assinatura. Qualquer pessoa pode declarar-se «admin».", de: "Gefälschtes Token akzeptiert: Der Server folgte alg=none und prüfte keine Signatur. Jeder kann sich zum „admin“ erklären.", ru: "Поддельный токен принят: сервер последовал alg=none и не проверил подпись. Любой может объявить себя «admin»." },
    accHs: { fr: "Jeton falsifié accepté : le serveur a pris l'algorithme du jeton (HS256) et a utilisé sa clé publique, connue de tous, comme secret. Le contrôle est cohérent, mais il ne prouve rien.", en: "Forged token accepted: the server took the token's algorithm (HS256) and used its public key, known to everyone, as the secret. The check is consistent but proves nothing.", es: "Token falsificado aceptado: el servidor tomó el algoritmo del token (HS256) y usó su clave pública, conocida por todos, como secreto. La comprobación es coherente, pero no prueba nada.", pt: "Token falsificado aceite: o servidor tomou o algoritmo do token (HS256) e usou a sua chave pública, conhecida de todos, como segredo. A verificação é coerente, mas não prova nada.", de: "Gefälschtes Token akzeptiert: Der Server übernahm den Algorithmus des Tokens (HS256) und nutzte seinen öffentlichen Schlüssel, den jeder kennt, als Geheimnis. Die Prüfung ist stimmig, beweist aber nichts.", ru: "Поддельный токен принят: сервер взял алгоритм из токена (HS256) и использовал свой открытый ключ, известный всем, как секрет. Проверка непротиворечива, но ничего не доказывает." },
    rejAlg: { fr: "Rejeté : l'algorithme annoncé par le jeton n'est pas celui que le serveur impose (RS256).", en: "Rejected: the algorithm announced by the token is not the one the server enforces (RS256).", es: "Rechazado: el algoritmo anunciado por el token no es el que impone el servidor (RS256).", pt: "Rejeitado: o algoritmo anunciado pelo token não é o que o servidor impõe (RS256).", de: "Abgelehnt: Der vom Token angegebene Algorithmus ist nicht der, den der Server vorschreibt (RS256).", ru: "Отклонён: алгоритм, указанный в токене, не тот, который требует сервер (RS256)." },
    rejUnknown: { fr: "Rejeté : algorithme non pris en charge par le serveur.", en: "Rejected: algorithm not supported by the server.", es: "Rechazado: algoritmo no admitido por el servidor.", pt: "Rejeitado: algoritmo não suportado pelo servidor.", de: "Abgelehnt: Algorithmus wird vom Server nicht unterstützt.", ru: "Отклонён: алгоритм не поддерживается сервером." },
    rejNone: { fr: "Rejeté : la valeur exacte « none » est interdite.", en: "Rejected: the exact value \"none\" is forbidden.", es: "Rechazado: el valor exacto «none» está prohibido.", pt: "Rejeitado: o valor exato «none» é proibido.", de: "Abgelehnt: Der exakte Wert „none“ ist verboten.", ru: "Отклонён: точное значение «none» запрещено." },
    rejSig: { fr: "Rejeté : la signature ne correspond pas au contenu avec la clé attendue.", en: "Rejected: the signature does not match the content with the expected key.", es: "Rechazado: la firma no coincide con el contenido con la clave esperada.", pt: "Rejeitado: a assinatura não corresponde ao conteúdo com a chave esperada.", de: "Abgelehnt: Die Signatur passt mit dem erwarteten Schlüssel nicht zum Inhalt.", ru: "Отклонён: подпись не соответствует содержимому при ожидаемом ключе." },
    noteBlock: { fr: "Interdire quelques valeurs ne suffit pas : une écriture voisine (« None ») ou un autre algorithme (HS256) passe. Il faut une liste d'algorithmes autorisés, fixée par le serveur.", en: "Forbidding a few values is not enough: a nearby spelling (\"None\") or another algorithm (HS256) gets through. The server must set a list of allowed algorithms.", es: "Prohibir unos pocos valores no basta: una escritura cercana («None») u otro algoritmo (HS256) pasa. Hace falta una lista de algoritmos permitidos, fijada por el servidor.", pt: "Proibir alguns valores não basta: uma escrita próxima («None») ou outro algoritmo (HS256) passa. É preciso uma lista de algoritmos permitidos, fixada pelo servidor.", de: "Einige Werte zu verbieten genügt nicht: Eine ähnliche Schreibweise („None“) oder ein anderer Algorithmus (HS256) kommt durch. Nötig ist eine vom Server festgelegte Liste erlaubter Algorithmen.", ru: "Запретить несколько значений недостаточно: близкое написание («None») или другой алгоритм (HS256) проходят. Нужен список разрешённых алгоритмов, заданный сервером." },
    noteNaive: { fr: "Ici le jeton choisit lui-même comment on le vérifie : le champ alg vient du client, il ne doit jamais décider.", en: "Here the token chooses how it is verified: the alg field comes from the client and must never decide.", es: "Aquí el token elige cómo se verifica: el campo alg viene del cliente y nunca debe decidir.", pt: "Aqui o token escolhe como é verificado: o campo alg vem do cliente e nunca deve decidir.", de: "Hier bestimmt das Token selbst, wie es geprüft wird: Das Feld alg stammt vom Client und darf nie entscheiden.", ru: "Здесь токен сам выбирает способ проверки: поле alg приходит от клиента и никогда не должно решать." },
    lbl: { header: { fr: "en-tête (alg)", en: "header (alg)", es: "cabecera (alg)", pt: "cabeçalho (alg)", de: "Header (alg)", ru: "заголовок (alg)" }, role: { fr: "contenu (role)", en: "payload (role)", es: "contenido (role)", pt: "conteúdo (role)", de: "Payload (role)", ru: "содержимое (role)" }, sig: { fr: "signature", en: "signature", es: "firma", pt: "assinatura", de: "Signatur", ru: "подпись" },
      expect: { fr: "algorithme imposé", en: "enforced algorithm", es: "algoritmo impuesto", pt: "algoritmo imposto", de: "vorgeschriebener Algorithmus", ru: "требуемый алгоритм" }, key: { fr: "clé utilisée", en: "key used", es: "clave usada", pt: "chave usada", de: "verwendeter Schlüssel", ru: "использованный ключ" }, check: { fr: "contrôle", en: "check", es: "comprobación", pt: "verificação", de: "Prüfung", ru: "проверка" } },
    sig: { issuer: { fr: "valide, produite par l'émetteur", en: "valid, produced by the issuer", es: "válida, producida por el emisor", pt: "válida, produzida pelo emissor", de: "gültig, vom Aussteller erzeugt", ru: "действительная, выпущена эмитентом" }, none: { fr: "(absente)", en: "(absent)", es: "(ausente)", pt: "(ausente)", de: "(fehlt)", ru: "(отсутствует)" }, "hmac-public": { fr: "calculée avec la clé publique comme secret", en: "computed with the public key as the secret", es: "calculada con la clave pública como secreto", pt: "calculada com a chave pública como segredo", de: "mit dem öffentlichen Schlüssel als Geheimnis berechnet", ru: "вычислена с открытым ключом в качестве секрета" }, stale: { fr: "ancienne, ne correspond plus au contenu", en: "old, no longer matches the content", es: "antigua, ya no coincide con el contenido", pt: "antiga, já não corresponde ao conteúdo", de: "alt, passt nicht mehr zum Inhalt", ru: "старая, больше не соответствует содержимому" } },
    key: { none: { fr: "aucune (pas de vérification)", en: "none (no verification)", es: "ninguna (sin verificación)", pt: "nenhuma (sem verificação)", de: "keiner (keine Prüfung)", ru: "нет (проверки нет)" }, pub: { fr: "clé publique de l'émetteur, lue comme un secret partagé", en: "the issuer's public key, read as a shared secret", es: "clave pública del emisor, leída como secreto compartido", pt: "chave pública do emissor, lida como segredo partilhado", de: "öffentlicher Schlüssel des Ausstellers, als gemeinsames Geheimnis gelesen", ru: "открытый ключ эмитента, прочитанный как общий секрет" }, issuer: { fr: "clé publique de l'émetteur, pour vérifier une signature RSA", en: "the issuer's public key, to verify an RSA signature", es: "clave pública del emisor, para verificar una firma RSA", pt: "chave pública do emissor, para verificar uma assinatura RSA", de: "öffentlicher Schlüssel des Ausstellers, zur Prüfung einer RSA-Signatur", ru: "открытый ключ эмитента для проверки подписи RSA" } },
    ok: { fr: "valide", en: "valid", es: "válida", pt: "válida", de: "gültig", ru: "верна" }, ko: { fr: "invalide", en: "invalid", es: "inválida", pt: "inválida", de: "ungültig", ru: "неверна" }, skip: { fr: "ignoré", en: "skipped", es: "omitido", pt: "ignorado", de: "übersprungen", ru: "пропущена" }, stop: { fr: "arrêt", en: "stopped", es: "detenido", pt: "parado", de: "gestoppt", ru: "остановлено" }
  };
  /* ver : naive (suit l'en-tête) | blocknone (interdit la valeur exacte « none ») | pinned (RS256 imposé).
     Renvoie { ok, reason, via, key, log:[{k, kind, text}] } ; reason ∈ acc | accNone | accHs | rejAlg | rejUnknown | rejNone | rejSig. */
  function jwtVerify(tok, ver) {
    var alg = String(tok.alg).slice(0, 20), sig = String(tok.sig), log = [];
    function res(ok, reason, key) { return { ok: ok, reason: reason, key: key || null, log: log }; }
    if (ver === "pinned") {
      log.push({ k: "expect", v: "RS256" });
      if (alg !== "RS256") return res(false, "rejAlg");
    }
    if (ver === "blocknone" && alg === "none") return res(false, "rejNone");
    if (alg.toLowerCase() === "none") { log.push({ k: "key", kind: "none" }); log.push({ k: "check", kind: "skip" }); return res(true, "accNone", "none"); }
    if (alg === "HS256") {
      log.push({ k: "key", kind: "pub" });
      var okH = sig === "hmac-public";
      log.push({ k: "check", kind: okH ? "ok" : "ko" });
      return okH ? res(true, "accHs", "pub") : res(false, "rejSig", "pub");
    }
    if (alg === "RS256") {
      log.push({ k: "key", kind: "issuer" });
      var okR = sig === "issuer";
      log.push({ k: "check", kind: okR ? "ok" : "ko" });
      return okR ? res(true, "acc", "issuer") : res(false, "rejSig", "issuer");
    }
    return res(false, "rejUnknown");
  }

  function jwtsim(root) {
    root.classList.add("ex-js");
    var out = root.querySelector(".sqlsim__query");
    var resEl = root.querySelector(".sqlsim__result");
    var note = root.querySelector(".sqlsim__note");
    var st = { ver: "naive", tok: "legit" };
    function render() {
      var tk = TOK[st.tok], r = jwtVerify(tk, st.ver), bad = tk.forged;
      var mark = function (s, on) { return on ? '<span class="t-inj">' + esc(s) + "</span>" : esc(s); };
      var lines = [
        T(JMSG.lbl.header) + " : " + mark(tk.alg, tk.alg !== "RS256"),
        T(JMSG.lbl.role) + " : " + mark(tk.role, bad),
        T(JMSG.lbl.sig) + " : " + (bad ? '<span class="t-inj">' + T(JMSG.sig[tk.sig]) + "</span>" : T(JMSG.sig[tk.sig])),
        "—"
      ];
      r.log.forEach(function (l) {
        var v = l.v ? esc(l.v) : l.k === "key" ? T(JMSG.key[l.kind]) : T(JMSG[l.kind]);
        lines.push(T(JMSG.lbl[l.k]) + " : " + (l.k === "key" && l.kind !== "issuer" ? '<span class="t-inj">' + v + "</span>" : v));
      });
      if (!r.ok) lines.push('<span class="t-user">' + T(JMSG.stop) + "</span>");
      out.innerHTML = lines.join("<br>");
      var cls = r.ok ? (bad ? "bad" : "ok") : (bad ? "ok" : "warn");
      resEl.className = "sqlsim__result sqlsim__result--" + cls;
      resEl.innerHTML = T(JMSG[r.ok && !bad ? "accLegit" : r.reason]);
      note.innerHTML = r.ok && bad ? T(st.ver === "blocknone" ? JMSG.noteBlock : JMSG.noteNaive) : "";
      note.hidden = !note.innerHTML;
    }
    root.addEventListener("click", function (e) {
      var b = e.target.closest("[data-ver], [data-tok]");
      if (!b || !root.contains(b)) return;
      if (b.hasAttribute("data-tok")) {
        st.tok = b.getAttribute("data-tok");
        root.querySelectorAll("[data-tok]").forEach(function (x) { x.setAttribute("aria-pressed", x === b ? "true" : "false"); });
      } else {
        st.ver = b.getAttribute("data-ver");
        root.querySelectorAll("[data-ver]").forEach(function (x) { x.setAttribute("aria-pressed", x === b ? "true" : "false"); });
      }
      render();
    });
    render();
  }

  function init() {
    document.querySelectorAll("[data-bofsim]").forEach(bofsim);
    document.querySelectorAll("[data-irsim]").forEach(irsim);
    document.querySelectorAll("[data-sigmasim]").forEach(sigmasim);
    document.querySelectorAll("[data-arpsim]").forEach(arpsim);
    document.querySelectorAll("[data-dnscalc]").forEach(dnscalc);
    document.querySelectorAll("[data-dmarcsim]").forEach(dmarcsim);
    document.querySelectorAll("[data-gtsim]").forEach(gtsim);
    document.querySelectorAll("[data-oauthsim]").forEach(oauthsim);
    document.querySelectorAll("[data-ntlmsim]").forEach(ntlmsim);
    document.querySelectorAll("[data-pwcalc]").forEach(pwcalc);
    document.querySelectorAll("[data-jwtsim]").forEach(jwtsim);
    document.querySelectorAll("[data-ssrfsim]").forEach(ssrfsim);
    document.querySelectorAll("[data-csrfsim]").forEach(csrfsim);
    document.querySelectorAll("[data-stepper]").forEach(stepper);
    document.querySelectorAll("[data-sqlsim]").forEach(sqlsim);
    document.querySelectorAll("[data-kcalc]").forEach(kcalc);
    document.querySelectorAll("[data-xsssim]").forEach(xsssim);
  }
  if (typeof document === "undefined") { /* Node : tests */ }
  else if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init);
  else init();

  /* tests (Node) : module.exports si disponible */
  if (typeof module !== "undefined") module.exports = { tokenize: tokenize, evaluate: evaluate, USERS: USERS, scanTags: scanTags, xssAnalyze: xssAnalyze, csrfEval: csrfEval, ssrfRun: ssrfRun, ssrfParse: ssrfParse, toIPv4: toIPv4, jwtVerify: jwtVerify, TOK: TOK, pwCrack: pwCrack, PW_RATE: PW_RATE, ntlmRun: ntlmRun, NMSG: NMSG, oauthRun: oauthRun, OMSG: OMSG, gtRun: gtRun, dmarcRun: dmarcRun, dnsPoison: dnsPoison, arpRun: arpRun, AMSG: AMSG, sigmaEval: sigmaEval, sigmaYaml: sigmaYaml, irScore: irScore, bofRun: bofRun };
})();
