/* Tests des simulateurs de js/explain.js. Usage : node scripts/test_explain.js */
"use strict";
const assert = require("assert");
const path = require("path");
const X = require(path.join(__dirname, "..", "js", "explain.js"));

let n = 0;
function ok(name, fn) { fn(); n++; console.log("ok -", name); }

/* ---------------------------------------------------------------- XSS / CSP */
function page(ctx, input) {
  const tpl = ctx === "text" ? ['<p class="comment">', "</p>"] : ['<input name="q" value="', '">'];
  const html = tpl[0] + input + tpl[1];
  const mask = [];
  for (let k = 0; k < html.length; k++) mask.push(k >= tpl[0].length && k < tpl[0].length + input.length);
  return { html, mask };
}
const esc = (s) => s.replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const run = (ctx, input, csp) => { const p = page(ctx, input); return X.xssAnalyze(p.html, p.mask, !!csp); };
const kinds = (f) => f.map((x) => x.kind).sort().join(",");

ok("texte normal : rien de détecté", () => assert.strictEqual(run("text", "Super article, merci !").length, 0));
ok("mise en forme : balisage injecté mais rien d'exécutable", () => {
  const f = run("text", '<b>gras</b> et <a href="/promo">lien</a>');
  assert.ok(f.length > 0 && f.every((x) => x.kind === "markup" && !x.exec));
});
ok("balise script : exécutable, bloquée par la CSP", () => {
  const a = run("text", "<script>alert(1)</script>", false), b = run("text", "<script>alert(1)</script>", true);
  assert.deepStrictEqual(a.filter((x) => x.exec).map((x) => x.blocked), [false]);
  assert.deepStrictEqual(b.filter((x) => x.exec).map((x) => x.blocked), [true]);
});
ok("script externe du même site : autorisé par script-src 'self'", () => {
  const f = run("text", '<script src="/app.js"></script>', true).filter((x) => x.exec);
  assert.deepStrictEqual(f.map((x) => x.blocked), [false]);
});
ok("script externe d'un autre site, URL relative au protocole : bloqué", () => {
  const f = run("text", '<script src="//cdn.example/x.js"></script>', true).filter((x) => x.exec);
  assert.deepStrictEqual(f.map((x) => x.blocked), [true]);
});
ok("gestionnaire onerror : détecté, bloqué par la CSP", () => {
  const f = run("text", "<img src=x onerror=alert(1)>", true);
  assert.strictEqual(kinds(f), "handler,markup");
  assert.ok(f.filter((x) => x.exec).every((x) => x.blocked));
});
ok("sortie d'attribut : le gestionnaire est détecté, la balise du site n'est pas marquée", () => {
  const f = run("attr", '" autofocus onfocus="alert(1)', false);
  assert.strictEqual(kinds(f), "handler");
});
ok("saisie normale dans un attribut : rien", () => assert.strictEqual(run("attr", "recherche", false).length, 0));
ok("URL javascript: détectée, y compris avec des blancs insérés", () => {
  assert.strictEqual(kinds(run("text", '<a href="javascript:alert(1)">x</a>')), "jsurl,markup");
  assert.strictEqual(kinds(run("text", '<a href="java\tscript:alert(1)">x</a>')), "jsurl,markup");
});
ok("échappement : plus aucune balise ni attribut", () => {
  for (const s of ["<script>alert(1)</script>", "<img src=x onerror=alert(1)>", '" autofocus onfocus="alert(1)']) {
    assert.strictEqual(run("text", esc(s)).length, 0);
    assert.strictEqual(run("attr", esc(s)).length, 0);
  }
});
ok("ordre des attributs et casse : ONERROR et espaces autour du =", () => {
  assert.strictEqual(kinds(run("text", "<IMG SRC=x ONERROR = alert(1)>")), "handler,markup");
});
ok("entrées hostiles : temps borné", () => {
  const cases = ["<".repeat(100000), "<a ".repeat(40000), '<a b="'.repeat(30000), "<a " + "x=".repeat(60000), "<a " + '"'.repeat(100000), "<a/".repeat(60000)];
  for (const c of cases) {
    const t0 = Date.now();
    run("text", c, true);
    assert.ok(Date.now() - t0 < 1500, "trop lent pour " + c.slice(0, 12));
  }
});
ok("balise jamais refermée : pas de plantage", () => {
  X.xssAnalyze("<a href=\"x", new Array(10).fill(true), false);
  X.xssAnalyze("<", [true], false);
  X.xssAnalyze("", [], false);
});

/* ---------------------------------------------------------------- CSRF / SameSite */
const cs = (ss, sc, act, def) => X.csrfEval({ ss, sc, act, def: def || "none" });

ok("CSRF : SameSite=None, formulaire POST sur action POST : réussit", () => {
  const r = cs("none", "form", "post");
  assert.ok(r.success && r.cookie && r.methodOk && r.by === null);
});
ok("CSRF : Lax bloque le POST et l'image d'un autre site", () => {
  assert.strictEqual(cs("lax", "form", "post").by, "samesite");
  assert.strictEqual(cs("lax", "img", "get").by, "samesite");
});
ok("CSRF : Lax laisse passer un lien GET sur une action GET (erreur de conception)", () => {
  assert.ok(cs("lax", "link", "get").success);
});
ok("CSRF : Lax + lien GET sur une action POST : refusé par la méthode, pas par une protection", () => {
  const r = cs("lax", "link", "post");
  assert.strictEqual(r.by, "method");
  assert.ok(!r.success && r.cookie);
});
ok("CSRF : Strict bloque tout ce qui vient d'un autre site, même un lien", () => {
  for (const sc of ["link", "form", "img"]) for (const act of ["get", "post"]) assert.strictEqual(cs("strict", sc, act).by, "samesite");
});
ok("CSRF : jeton et Sec-Fetch-Site bloquent même avec SameSite=None", () => {
  assert.strictEqual(cs("none", "form", "post", "token").by, "token");
  assert.strictEqual(cs("none", "form", "post", "fetchmeta").by, "fetchmeta");
  assert.strictEqual(cs("none", "link", "get", "token").by, "token");
});
ok("CSRF : la requête légitime du site passe toujours, quel que soit le réglage", () => {
  for (const ss of ["none", "lax", "strict"]) for (const act of ["get", "post"]) for (const d of ["none", "token", "fetchmeta"]) {
    const r = cs(ss, "same", act, d);
    assert.ok(r.legit && !r.success && r.cookie && r.methodOk, [ss, act, d].join());
  }
});
ok("CSRF : invariant, une attaque réussie exige cookie ET méthode ET aucune défense", () => {
  for (const ss of ["none", "lax", "strict"]) for (const sc of ["link", "form", "img"]) for (const act of ["get", "post"]) for (const d of ["none", "token", "fetchmeta"]) {
    const r = cs(ss, sc, act, d);
    assert.strictEqual(r.success, r.cookie && r.methodOk && d === "none", [ss, sc, act, d].join());
  }
});

/* ---------------------------------------------------------------- SQL (existant) */
ok("SQL : contournement par commentaire", () => {
  const sql = "SELECT * FROM users WHERE username = 'admin'--' AND password = ''";
  assert.strictEqual(X.evaluate(X.tokenize(sql, new Array(sql.length).fill(false))).length, 1);
});

console.log(`\n${n} tests passés`);
