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

/* ---------------------------------------------------------------- SSRF */
const run2 = (u, m) => X.ssrfRun(u, m);
const PUBLIC = "https://cdn.example/logo.png";
const INTERNAL_FORMS = [
  "http://localhost:8080/admin", "http://127.0.0.1/", "http://127.1/", "http://2130706433/", "http://0x7f000001/", "http://0177.0.0.1/",
  "http://169.254.169.254/latest/meta-data/", "http://10.0.4.7/", "http://172.31.0.1/", "http://192.168.1.1/", "http://[::1]/",
  "http://evil.example/", "http://internal.example/", "http://redirect.example/go", "http://0/", "http://100.64.0.1/",
  "http://user@127.0.0.1/", "http://cdn.example@127.0.0.1/", "http://127.0.0.1:80/", "http://LOCALHOST/",
];

ok("SSRF : lecture des adresses à la manière d'inet_aton", () => {
  const eq = (h, a) => assert.deepStrictEqual(X.toIPv4(h), a, h);
  eq("127.0.0.1", [127, 0, 0, 1]); eq("127.1", [127, 0, 0, 1]); eq("2130706433", [127, 0, 0, 1]);
  eq("0x7f000001", [127, 0, 0, 1]); eq("0177.0.0.1", [127, 0, 0, 1]); eq("0xa9.0xfe.0xa9.0xfe", [169, 254, 169, 254]);
  eq("10.1", [10, 0, 0, 1]); eq("0", [0, 0, 0, 0]);
  for (const bad of ["256.1.1.1", "1.2.3.4.5", "", "a.b.c.d", "1..2", "4294967296", "08.1.1.1", "cdn.example"]) eq(bad, null);
});
ok("SSRF : l'analyse d'URL prend l'hôte après @ et lit les ports", () => {
  assert.strictEqual(X.ssrfParse("http://cdn.example@evil.example/x").host, "evil.example");
  assert.strictEqual(X.ssrfParse("http://a.example:8080/p").port, "8080");
  assert.strictEqual(X.ssrfParse("http://[::1]:80/").host, "[::1]");
  for (const bad of ["", "cdn.example", "http://", "http://a:b/", "http://[::1/", "1://x/"]) assert.strictEqual(X.ssrfParse(bad), null, bad);
});
ok("SSRF sans contrôle : tout ce qui est interne est joint", () => {
  assert.ok(!run2(PUBLIC, "none").internal && run2(PUBLIC, "none").outcome === "fetched");
  for (const u of INTERNAL_FORMS) assert.ok(run2(u, "none").internal, u);
});
ok("SSRF liste de blocage : bloque le texte attendu mais pas les autres écritures", () => {
  for (const u of ["http://localhost:8080/admin", "http://127.0.0.1/", "http://169.254.169.254/latest/meta-data/", "http://10.0.4.7/", "http://192.168.1.1/", "http://[::1]/", "http://LOCALHOST/"])
    assert.strictEqual(run2(u, "deny").outcome, "blocked", u);
  for (const u of ["http://127.1/", "http://2130706433/", "http://0x7f000001/", "http://0177.0.0.1/", "http://evil.example/", "http://internal.example/", "http://redirect.example/go", "http://172.31.0.1/", "http://0/", "http://100.64.0.1/"]) {
    const r = run2(u, "deny");
    assert.ok(r.outcome === "fetched" && r.internal, "contournement attendu : " + u);
  }
});
ok("SSRF liste d'autorisation : seul cdn.example passe, y compris face à l'astuce de l'identifiant", () => {
  assert.strictEqual(run2(PUBLIC, "allow").outcome, "fetched");
  for (const u of INTERNAL_FORMS) { const r = run2(u, "allow"); assert.ok(r.outcome === "blocked" && !r.internal, u); }
  assert.strictEqual(run2("http://cdn.example@evil.example/", "allow").reason, "notallowed");
});
ok("SSRF adresse publique vérifiée : bloque toutes les formes internes et les redirections", () => {
  assert.strictEqual(run2(PUBLIC, "pub").outcome, "fetched");
  for (const u of INTERNAL_FORMS) { const r = run2(u, "pub"); assert.ok(r.outcome === "blocked" && !r.internal, u); }
  assert.strictEqual(run2("http://redirect.example/go", "pub").reason, "redirect");
  assert.strictEqual(run2("http://evil.example/", "pub").reason, "internal");
});
ok("SSRF : le schéma file:// ou ftp:// est refusé dans tous les modes", () => {
  for (const m of ["none", "deny", "allow", "pub"]) for (const u of ["file:///etc/passwd", "ftp://cdn.example/x", "gopher://127.0.0.1/"]) assert.strictEqual(run2(u, m).reason, "scheme", m + u);
});
ok("SSRF : invariant, aucun résultat « joint » interne en modes allow et pub, sur des entrées aléatoires", () => {
  let seed = 12345; const rnd = (n) => (seed = (seed * 1103515245 + 12345) & 0x7fffffff) % n;
  const atoms = ["127", "0", "1", "10", "169", "254", "0x7f", "0177", "2130706433", ".", ".", ".", "@", ":", "[::1]", "localhost", "evil.example", "cdn.example", "redirect.example", "internal.example", "/", "?", "#", "8080"];
  for (let n = 0; n < 4000; n++) {
    let s = "http://"; for (let k = rnd(7); k >= 0; k--) s += atoms[rnd(atoms.length)];
    for (const m of ["allow", "pub"]) { const r = run2(s, m); assert.ok(!(r.outcome === "fetched" && r.internal), m + " " + s); }
  }
});
ok("SSRF : entrées hostiles, temps borné", () => {
  for (const c of ["http://" + ".".repeat(100000), "http://" + "[".repeat(50000), "http://" + ":".repeat(50000), "http://" + "@".repeat(50000), "http://" + "1.".repeat(40000), "http://" + "0x".repeat(40000)]) {
    const t0 = Date.now(); for (const m of ["none", "deny", "allow", "pub"]) run2(c, m);
    assert.ok(Date.now() - t0 < 1500, "trop lent pour " + c.slice(0, 12));
  }
});

/* ---------------------------------------------------------------- JWT */
const jv = (t, v) => X.jwtVerify(X.TOK[t], v);
ok("JWT : le jeton légitime est accepté dans tous les modes", () => {
  for (const v of ["naive", "blocknone", "pinned"]) assert.strictEqual(jv("legit", v).ok, true, v);
});
ok("JWT : un vérificateur naïf (alg lu dans l'en-tête) accepte alg=none et la confusion HS256", () => {
  assert.strictEqual(jv("none", "naive").reason, "accNone");
  assert.strictEqual(jv("None", "naive").reason, "accNone");
  assert.strictEqual(jv("hs", "naive").reason, "accHs");
  assert.strictEqual(jv("tamper", "naive").reason, "rejSig");
});
ok("JWT : interdire la valeur « none » seule ne suffit pas (None et HS256 passent)", () => {
  assert.strictEqual(jv("none", "blocknone").reason, "rejNone");
  assert.strictEqual(jv("None", "blocknone").ok, true);
  assert.strictEqual(jv("hs", "blocknone").ok, true);
});
ok("JWT : algorithme imposé, aucun jeton falsifié n'est accepté", () => {
  for (const t of ["none", "None", "hs", "tamper"]) assert.strictEqual(jv(t, "pinned").ok, false, t);
  assert.strictEqual(jv("none", "pinned").reason, "rejAlg");
  assert.strictEqual(jv("hs", "pinned").reason, "rejAlg");
  assert.strictEqual(jv("tamper", "pinned").reason, "rejSig");
});
ok("JWT : invariant, en mode imposé seul RS256 + signature de l'émetteur passe (entrées aléatoires)", () => {
  let seed = 777; const rnd = (n) => (seed = (seed * 1103515245 + 12345) & 0x7fffffff) % n;
  const algs = ["RS256", "HS256", "none", "None", "NONE", "nOne", "", "rs256", "HS512", "ES256", "RS256 ", "\u0000", "x".repeat(500)];
  const sigs = ["issuer", "none", "hmac-public", "stale", "x"];
  for (let i = 0; i < 3000; i++) {
    const a = algs[rnd(algs.length)] + (rnd(4) === 0 ? String.fromCharCode(rnd(65535)) : ""), s = sigs[rnd(sigs.length)];
    const r = X.jwtVerify({ alg: a, role: "admin", sig: s, forged: true }, "pinned");
    assert.strictEqual(r.ok, a === "RS256" && s === "issuer", JSON.stringify([a.slice(0, 8), s]));
  }
});

/* ---------------------------------------------------------------- hachage des mots de passe */
const pc = (a, s, salt) => X.pwCrack(a, s, salt);
ok("Hachage : vitesses dérivées des mesures (bcrypt coût 10 = mesure coût 5 / 32, coût 12 = coût 10 / 4)", () => {
  assert.ok(Math.abs(X.PW_RATE.bcrypt10 - 5750) < 1);
  assert.ok(Math.abs(X.PW_RATE.bcrypt10 / X.PW_RATE.bcrypt12 - 4) < 1e-9);
  assert.ok(Math.abs(X.PW_RATE.pbkdf2 - 14761.4) < 1);
  for (const k of ["md5", "sha1", "ntlm", "sha256"]) assert.ok(X.PW_RATE[k] > 1e9 && X.PW_RATE.pbkdf2 < 1e5 && X.PW_RATE.bcrypt10 < 1e5, k);
});
ok("Hachage : sel imposé (NTLM sans, bcrypt/PBKDF2 avec), au choix ailleurs", () => {
  assert.strictEqual(pc("ntlm", "human", true).salted, false);
  for (const a of ["pbkdf2", "bcrypt10", "bcrypt12"]) assert.strictEqual(pc(a, "human", false).salted, true, a);
  assert.strictEqual(pc("md5", "human", true).salted, true);
  assert.strictEqual(pc("md5", "human", false).salted, false);
});
ok("Hachage : sans sel la base entière coûte un balayage, avec sel × 1 million", () => {
  const a = pc("md5", "r8", false), b = pc("md5", "r8", true);
  assert.ok(Math.abs(a.all / (2 * a.one) - 1) < 1e-9);
  assert.ok(Math.abs(b.all / a.all - 1e6) < 1e-3);
});
ok("Hachage : verdicts attendus", () => {
  assert.strictEqual(pc("md5", "human").level, "bad");       // ≈ 3 s
  assert.strictEqual(pc("md5", "r8").level, "bad");          // ≈ 5,6 h
  assert.strictEqual(pc("md5", "r12").level, "ok");
  assert.strictEqual(pc("bcrypt10", "top").level, "bad");    // liste courante : un hachage lent ne sauve pas
  assert.strictEqual(pc("bcrypt10", "human").level, "warn"); // ≈ 2,8 ans
  assert.strictEqual(pc("bcrypt10", "r8").level, "ok");
  assert.strictEqual(pc("nope", "r8"), null);
});
ok("Hachage : monotonie, un algorithme plus lent ou un espace plus grand ne raccourcit jamais le temps", () => {
  const algos = Object.keys(X.PW_RATE).sort((x, y) => X.PW_RATE[y] - X.PW_RATE[x]), scens = ["top", "human", "r8", "r12"];
  for (const s of scens) for (let i = 1; i < algos.length; i++) assert.ok(pc(algos[i], s, true).one >= pc(algos[i - 1], s, true).one);
  for (const a of algos) for (let i = 1; i < scens.length; i++) assert.ok(pc(a, scens[i]).one > pc(a, scens[i - 1]).one);
});

/* ---------------------------------------------------------------- relais NTLM / pass-the-hash */
const DEFS = ["llmnr", "smb", "ldap", "epa", "laps"];
const allDefs = () => { const out = []; for (let m = 0; m < 32; m++) { const d = {}; DEFS.forEach((k, i) => { d[k] = !!(m & (1 << i)); }); out.push(d); } return out; };
ok("NTLM : sans défense, les trois relais et le pass-the-hash réussissent", () => {
  for (const a of ["smb", "ldap", "adcs", "pth"]) assert.strictEqual(X.ntlmRun(a, {}).outcome, "bad", a);
});
ok("NTLM : chaque cible n'est protégée que par la défense de son protocole", () => {
  const guard = { smb: "smb", ldap: "ldap", adcs: "epa", pth: "laps" };
  for (const d of allDefs()) for (const a of Object.keys(guard)) {
    const r = X.ntlmRun(a, d);
    assert.strictEqual(r.outcome === "ok", d[guard[a]], a + JSON.stringify(d));
  }
});
ok("NTLM : couper LLMNR seul ne fait que passer de « réussi » à « toujours exposé »", () => {
  for (const a of ["smb", "ldap", "adcs"]) assert.strictEqual(X.ntlmRun(a, { llmnr: true }).outcome, "warn", a);
  assert.strictEqual(X.ntlmRun("pth", { llmnr: true }).outcome, "bad");
});
ok("NTLM : la signature SMB n'arrête pas le pass-the-hash", () => {
  assert.strictEqual(X.ntlmRun("pth", { smb: true, ldap: true, epa: true, llmnr: true }).outcome, "bad");
});
ok("NTLM : chaque message de journal et de résultat existe dans les 6 langues", () => {
  for (const d of allDefs()) for (const a of ["smb", "ldap", "adcs", "pth"]) {
    const r = X.ntlmRun(a, d);
    for (const l of r.log) { const m = l.k === "check" ? X.NMSG.chk[l.m] : X.NMSG[l.m]; for (const lg of ["fr", "en", "es", "pt", "de", "ru"]) assert.ok(m && m[lg], l.m + lg); }
    for (const lg of ["fr", "en", "es", "pt", "de", "ru"]) assert.ok(X.NMSG.res[r.res][lg]);
  }
  assert.strictEqual(X.ntlmRun("nope", {}), null);
});

/* ---------------------------------------------------------------- OAuth 2.0 / PKCE */
const ODEFS = ["pkce", "exact", "state", "conf"];
const oCombos = () => { const out = []; for (let m = 0; m < 16; m++) { const d = {}; ODEFS.forEach((k, i) => { d[k] = !!(m & (1 << i)); }); out.push(d); } return out; };
ok("OAuth : règles de blocage sur les 16 combinaisons (conformes à RFC 7636 / RFC 9700)", () => {
  for (const d of oCombos()) {
    assert.strictEqual(X.oauthRun("intercept", d).outcome === "ok", d.pkce, "intercept " + JSON.stringify(d));
    assert.strictEqual(X.oauthRun("redirect", d).outcome === "ok", d.exact || (d.conf && d.pkce), "redirect " + JSON.stringify(d));
    assert.strictEqual(X.oauthRun("inject", d).outcome === "ok", d.state || d.pkce, "inject " + JSON.stringify(d));
  }
});
ok("OAuth : PKCE seul ne sauve pas un client public d'une redirect_uri laxiste", () => {
  const r = X.oauthRun("redirect", { pkce: true });
  assert.strictEqual(r.outcome, "bad");
  assert.ok(r.log.some((l) => l.m === "pkceOwn"));
});
ok("OAuth : les quatre défenses ensemble bloquent tout ; aucune défense, tout réussit", () => {
  for (const a of ["intercept", "redirect", "inject"]) {
    assert.strictEqual(X.oauthRun(a, { pkce: true, exact: true, state: true, conf: true }).outcome, "ok", a);
    assert.strictEqual(X.oauthRun(a, {}).outcome, "bad", a);
  }
  assert.strictEqual(X.oauthRun("nope", {}), null);
});
ok("OAuth : chaque message existe dans les 6 langues", () => {
  for (const d of oCombos()) for (const a of ["intercept", "redirect", "inject"]) {
    const r = X.oauthRun(a, d);
    for (const l of r.log) { const m = l.k === "check" ? X.OMSG.chk[l.m] : X.OMSG[l.m]; for (const lg of ["fr", "en", "es", "pt", "de", "ru"]) assert.ok(m && m[lg], l.m + lg); }
    for (const lg of ["fr", "en", "es", "pt", "de", "ru"]) assert.ok(X.OMSG.res[r.res][lg]);
  }
});

/* ---------------------------------------------------------------- Golden ticket / krbtgt */
ok("Golden ticket : une réinitialisation ne suffit pas (historique de 2 clés)", () => {
  for (const ev of [false, true]) {
    assert.strictEqual(X.gtRun("none", ev).res, "valid");
    assert.strictEqual(X.gtRun("once", ev).res, "prev");
    assert.deepStrictEqual(X.gtRun("once", ev).accepted, [1, 0]);
  }
});
ok("Golden ticket : sans éviction, l'attaquant reforge après deux réinitialisations", () => {
  for (const r of ["wait", "now"]) assert.strictEqual(X.gtRun(r, false).res, "reforge");
});
ok("Golden ticket : éviction + deux réinitialisations espacées = seule issue propre", () => {
  const res = [];
  for (const r of ["none", "once", "wait", "now"]) for (const ev of [false, true]) res.push([r, ev, X.gtRun(r, ev).outcome]);
  assert.deepStrictEqual(res.filter((x) => x[2] === "ok").map((x) => x[0] + x[1]), ["waittrue"]);
  assert.strictEqual(X.gtRun("now", true).res, "outage");
  assert.strictEqual(X.gtRun("x", true), null);
});

/* ---------------------------------------------------------------- SPF / DKIM / DMARC */
const dm = (m, spf, dkim, policy) => X.dmarcRun(m, { spf, dkim, policy });
const POLS = ["absent", "none", "quarantine", "reject"];
ok("DMARC : une usurpation n'est jamais « pass », quelle que soit la configuration", () => {
  for (const m of ["spoof", "envelope"]) for (const s of [0, 1]) for (const k of [0, 1]) for (const p of POLS) assert.strictEqual(dm(m, !!s, !!k, p).pass, false, m);
});
ok("DMARC : le sort d'une usurpation ne dépend que de la politique", () => {
  const exp = { absent: "inbox", none: "inbox", quarantine: "spam", reject: "reject" };
  for (const p of POLS) for (const m of ["spoof", "envelope"]) assert.strictEqual(dm(m, true, true, p).disp, exp[p]);
});
ok("DMARC : SPF et DKIM passent pour l'enveloppe de l'attaquant, mais sans alignement", () => {
  const r = dm("envelope", true, true, "reject");
  assert.ok(r.spf === "pass" && !r.spfAl && r.dkim === "pass" && !r.dkAl);
});
ok("DMARC : transfert, SPF échoue, DKIM sauve ; p=reject sans DKIM perd le message", () => {
  assert.strictEqual(dm("forward", true, false, "reject").spf, "fail");
  assert.strictEqual(dm("forward", true, false, "reject").outcome, "bad");
  assert.strictEqual(dm("forward", true, true, "reject").pass, true);
});
ok("DMARC : message légitime perdu si p=reject sans SPF ni DKIM ; domaine sosie toujours délivré", () => {
  assert.strictEqual(dm("legit", false, false, "reject").outcome, "bad");
  assert.strictEqual(dm("legit", true, false, "reject").outcome, "ok");
  for (const p of POLS) assert.strictEqual(dm("lookalike", true, true, p).disp, "inbox");
  assert.strictEqual(X.dmarcRun("x", {}), null);
});

/* ---------------------------------------------------------------- empoisonnement DNS */
ok("DNS : port fixe + Kaminsky = quelques dizaines de secondes", () => {
  const r = X.dnsPoison("fixed", "kaminsky", 100, false);
  assert.ok(Math.abs(r.p - 100 / 65536) < 1e-12);
  assert.ok(r.n50 > 400 && r.n50 < 500 && r.sec < 60 && r.level === "bad");
});
ok("DNS : port aléatoire = ×64 000, mais une inondation réussit encore en heures", () => {
  const a = X.dnsPoison("random", "kaminsky", 100, false), b = X.dnsPoison("random", "kaminsky", 10000, false);
  assert.strictEqual(a.level, "warn");
  assert.ok(b.sec < 86400 && b.level === "bad");
});
ok("DNS : sans l'astuce Kaminsky, attendre le TTL rend l'attaque très lente", () => {
  assert.ok(X.dnsPoison("fixed", "ttl", 100, false).sec > 365 * 86400);
});
ok("DNS : DNSSEC validé rend l'empoisonnement impossible dans toutes les combinaisons", () => {
  for (const p of ["fixed", "random"]) for (const m of ["kaminsky", "ttl"]) for (const k of [100, 10000]) {
    const r = X.dnsPoison(p, m, k, true); assert.ok(r.sec === Infinity && r.level === "ok");
    const s = X.dnsPoison(p, m, k, false); assert.ok(s.p > 0 && s.p <= 1 && isFinite(s.sec));
  }
});

/* ---------------------------------------------------------------- ARP spoofing */
const TRAF = ["http", "nohsts", "hsts", "clickthrough"];
ok("ARP : DAI ou ARP statique empêchent l'empoisonnement pour tout trafic", () => {
  for (const t of TRAF) for (const ids of [false, true]) {
    assert.strictEqual(X.arpRun(t, { dai: true, ids }).outcome, "ok");
    assert.strictEqual(X.arpRun(t, { static: true, ids }).res, "direct");
  }
});
ok("ARP : empoisonné, seul HTTPS + HSTS sans clic sur l'avertissement protège le contenu", () => {
  for (const t of TRAF) assert.strictEqual(X.arpRun(t, {}).outcome, t === "hsts" ? "ok" : "bad", t);
});
ok("ARP : la détection signale sans bloquer", () => {
  const r = X.arpRun("http", { ids: true });
  assert.ok(r.detected && r.poisoned && r.outcome === "bad");
  assert.strictEqual(X.arpRun("http", { dai: true, ids: true }).detected, false);
  assert.strictEqual(X.arpRun("ftp", {}), null);
  for (const t of TRAF) for (const lg of ["fr", "en", "es", "pt", "de", "ru"]) assert.ok(X.AMSG.res[t][lg]);
});

/* ---------------------------------------------------------------- règle Sigma */
const sg = (o) => X.sigmaEval(o).counts;
ok("Sigma : règle minimale (-EncodedCommand, powershell.exe) = 1 détection, 1 faux positif (Azure)", () => {
  assert.deepStrictEqual(sg({}), { tp: 1, fp: 1, fn: 4, tn: 4 });
});
ok("Sigma : les abréviations attrapent -enc/-e mais déclenchent sur -Encoding", () => {
  const c = sg({ abbr: true });
  assert.strictEqual(c.tp, 3);
  assert.strictEqual(c.fp, 2);
  assert.strictEqual(sg({ abbr: true, fEnc: true }).fp, 1);
});
ok("Sigma : règle complète = 5/5, zéro faux positif ; jamais de détection sur cmd.exe ou notepad", () => {
  assert.deepStrictEqual(sg({ pwsh: true, ofn: true, abbr: true, fEnc: true, fAzure: true }), { tp: 5, fp: 0, fn: 0, tn: 5 });
  for (let m = 0; m < 32; m++) {
    const o = { pwsh: !!(m & 1), ofn: !!(m & 2), abbr: !!(m & 4), fEnc: !!(m & 8), fAzure: !!(m & 16) };
    const r = X.sigmaEval(o).events;
    assert.ok(!r[8].m && !r[9].m && !r[5].m, JSON.stringify(o));
  }
});
ok("Sigma : le YAML généré reflète la configuration", () => {
  const y = X.sigmaYaml({ pwsh: true, abbr: true, fEnc: true });
  assert.ok(y.includes("\\pwsh.exe") && y.includes("' -enco'") && y.includes("not 1 of filter_*") && !y.includes("OriginalFileName"));
  assert.ok(X.sigmaYaml({}).includes("condition: all of selection_*\n"));
});

/* ---------------------------------------------------------------- exercice de crise */
ok("Réponse à incident : score et niveaux", () => {
  assert.strictEqual(X.irScore([null, "ok", null, null, null, null]).level, "pending");
  assert.strictEqual(X.irScore(Array(6).fill("ok")).level, "ok");
  assert.strictEqual(X.irScore(["ok", "ok", "ok", "ok", "warn", "bad"]).level, "warn");
  assert.strictEqual(X.irScore(["ok", "ok", "ok", "bad", "warn", "bad"]).level, "bad");
  assert.strictEqual(X.irScore(["ok", "warn", null]).answered, 2);
});

/* ---------------------------------------------------------------- débordement de pile */
const A = (n) => "A".repeat(n);
ok("Pile : 15 caractères tiennent, le 16e ne pose le zéro que sur un octet déjà nul (avec canari)", () => {
  assert.strictEqual(X.bofRun(A(15), "strcpy", {}).res, "fits");
  assert.strictEqual(X.bofRun(A(16), "strcpy", { canary: true }).res, "nulOnly");
  assert.strictEqual(X.bofRun(A(17), "strcpy", { canary: true }).res, "smash");
});
ok("Pile : sans canari, RBP puis adresse de retour ; 0x4141… lue par ret", () => {
  assert.strictEqual(X.bofRun(A(17), "strcpy", {}).res, "rbp");
  const r = X.bofRun(A(32), "strcpy", {});
  assert.strictEqual(r.res, "ret");
  assert.strictEqual(r.retHex, "0x4141414141414141");
  assert.strictEqual(X.bofRun(A(24), "strcpy", {}).retHex, "0x0000555555555100"); /* le zéro final suffit à modifier l'octet de poids faible */
  assert.strictEqual(X.bofRun(A(40), "strcpy", {}).retHex, "0x4141414141414141");
  assert.strictEqual(X.bofRun(A(40), "strcpy", { nx: true, aslr: true }).res, "retHard");
  assert.strictEqual(X.bofRun(A(40), "strcpy", { nx: true }).outcome, "bad");
});
ok("Pile : copie bornée, jamais de débordement ; le canari détecte avant ret quelle que soit la longueur", () => {
  for (let n = 0; n <= 64; n++) {
    assert.strictEqual(X.bofRun(A(n), "bounded", {}).over, 0, "bounded " + n);
    const c = X.bofRun(A(n), "strcpy", { canary: true, nx: true, aslr: true });
    assert.ok(n <= 16 ? c.outcome === "ok" : c.res === "smash", "canary " + n);
  }
  assert.strictEqual(X.bofRun("x".repeat(100000), "strcpy", {}).mem.length, 32);
  assert.ok(X.bofRun("é\u0000<script>", "strcpy", {}).mem.every((m) => m.b >= 0 && m.b < 256));
});

/* ---------------------------------------------------------------- SQL (existant) */
ok("SQL : contournement par commentaire", () => {
  const sql = "SELECT * FROM users WHERE username = 'admin'--' AND password = ''";
  assert.strictEqual(X.evaluate(X.tokenize(sql, new Array(sql.length).fill(false))).length, 1);
});

console.log(`\n${n} tests passés`);
