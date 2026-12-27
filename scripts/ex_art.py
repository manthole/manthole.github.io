"""Schémas des cartes des onglets Exercices et Outils : un petit dessin par sujet, qui montre le mécanisme.
Pour obtenir le SVG d'un outil : python3 -c "import sys; sys.path.insert(0, 'scripts'); from ex_art import art; print(art('tools/hash'))"
SVG de 240 × 112, sans aucun attribut style (CSP). Les couleurs viennent de css/cyber.css (section
« Hub Exercices ») : gris pour le décor, couleur du thème pour ce que fait l'attaque ou la défense.
Classes : a-l trait, a-k trait coloré, a-flow trait coloré qui défile au survol, a-b boîte, a-s boîte
colorée, a-f plein, a-m plein gris, a-t texte, a-x texte coloré.
Les textes sont des mots techniques communs aux 6 langues : rien à traduire ici."""
from html import escape


def T(x, y, s, c="a-t", mid=False, big=False):
    return (f'<text x="{x}" y="{y}" class="{c}{" a-big" if big else ""}"'
            f'{" text-anchor=" + chr(34) + "middle" + chr(34) if mid else ""}>{escape(s, quote=False)}</text>')


def box(x, y, w, h, c="a-b", r=4):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" class="{c}"/>'


def path(d, c="a-l"):
    return f'<path d="{d}" class="{c}"/>'


def line(x1, y1, x2, y2, c="a-l"):
    return path(f"M{x1} {y1}L{x2} {y2}", c)


def dot(x, y, r, c="a-b"):
    return f'<circle cx="{x}" cy="{y}" r="{r}" class="{c}"/>'


def head(x, y, way="r", c="a-f"):
    """Pointe de flèche, l'extrémité en (x, y) ; way : « r », « l » ou un angle en degrés."""
    a = {"r": 0, "l": 180}.get(way, way)
    return f'<path d="M{x} {y}l-8-4.5v9Z" class="{c}"{f' transform="rotate({a} {x} {y})"' if a else ""}/>'


def ticket(x, y, w, h, c="a-s"):
    """Billet à encoches."""
    v = h / 2 - 7
    return path(f"M{x} {y}H{x + w}V{y + v}a7 7 0 0 0 0 14V{y + h}H{x}V{y + h - v}a7 7 0 0 0 0-14Z", c)


def _window(x, y, w, h):
    return box(x, y, w, h) + line(x, y + 13, x + w, y + 13) + "".join(dot(x + 8 + 7 * i, y + 6.5, 1.8, "a-m") for i in range(3))


def _sql():
    leak = "".join(box(24 + 42 * c, 70 + 13 * r, 37, 8, "a-s", 2) for r in range(2) for c in range(4))
    return (T(24, 30, "SELECT * FROM users") + T(24, 52, "WHERE name='") + box(105, 40, 82, 17, "a-s", 3)
            + T(109, 52, "' OR 1=1 --", "a-x") + leak)


def _xss():
    return (_window(38, 16, 164, 80) + T(52, 48, "<p>hello</p>") + box(48, 58, 134, 18, "a-s", 3)
            + T(52, 71, "<script>…</script>", "a-x") + dot(196, 86, 13, "a-stop") + line(187, 95, 205, 77, "a-k"))


def _csrf():
    return (_window(18, 26, 62, 48) + _window(160, 26, 62, 48) + T(49, 92, "evil", mid=True) + T(191, 92, "bank", mid=True)
            + line(28, 52, 64, 52) + line(28, 61, 54, 61) + box(172, 48, 38, 15, "a-s", 3)
            + path("M80 54H152", "a-flow") + head(160, 54) + dot(118, 54, 13, "a-stop")
            + "".join(dot(a, b, 2, "a-f") for a, b in ((113, 50), (122, 49), (117, 58), (124, 57))))


def _ssrf():
    rows = "".join(box(150, y, 70, 18) + T(185, y + 13, s, mid=True) for y, s in ((20, "admin"), (74, "metadata")))
    return (path("M72 12H230V100H72Z", "a-dash") + dot(28, 56, 9) + path("M37 56H76", "a-flow") + head(84, 56)
            + box(84, 36, 40, 40) + line(92, 48, 116, 48) + line(92, 57, 116, 57) + dot(94, 67, 2, "a-m") + rows
            + path("M124 56H142", "a-flow") + head(150, 56) + box(150, 46, 70, 20, "a-s") + T(185, 60, "10.0.0.5", "a-x", True))


def _pwhash():
    fast = "".join(f"M{x} 26V46" for x in range(74, 224, 4))
    return (T(20, 40, "MD5", "a-x") + path(fast, "a-k a-thin") + line(20, 58, 220, 58, "a-dash")
            + T(20, 86, "bcrypt") + path("M74 72V92M146 72V92M218 72V92", "a-l a-bold"))


def _jwt():
    return (box(18, 38, 62, 28) + T(49, 56, "header", mid=True) + dot(86, 64, 1.8, "a-m") + box(92, 38, 62, 28)
            + T(123, 56, "payload", mid=True) + dot(160, 64, 1.8, "a-m") + path("M170 38H218a4 4 0 0 1 4 4V62a4 4 0 0 1-4 4H170a4 4 0 0 1-4-4V42a4 4 0 0 1 4-4Z", "a-flow")
            + path("M49 66V76", "a-k") + T(49, 90, "alg: none", "a-x", True) + T(194, 90, "?", "a-x", True))


def _oauth():
    return (box(18, 28, 46, 42) + T(41, 53, "app", mid=True) + box(176, 28, 46, 42) + T(199, 53, "auth", mid=True)
            + path("M176 40H74", "a-l") + head(66, 40, "l", "a-m") + T(120, 33, "code", mid=True)
            + path("M64 58H166", "a-flow") + head(174, 58) + T(120, 74, "verifier", "a-x", True)
            + T(120, 98, "S256(verifier) = challenge", mid=True))


def _kerb():
    return (ticket(58, 24, 124, 54) + line(142, 30, 142, 72, "a-dash") + T(70, 57, "TGS", "a-x", big=True) + T(149, 55, "RC4", "a-x")
            + path("M118 18L112 34L122 44L110 56L120 68L114 84", "a-crack") + T(120, 100, "svc_sql", mid=True))


def _ntlm():
    return (dot(34, 56, 15) + T(34, 60, "A", mid=True) + dot(120, 56, 17, "a-s") + dot(206, 56, 15) + T(206, 60, "B", mid=True)
            + path("M46 45Q76 22 101 39", "a-flow") + head(107, 43.5, 36) + path("M134 45Q163 22 188 39", "a-flow") + head(194, 43.5, 36)
            + path("M108 70Q78 88 48 68") + path("M192 70Q164 88 134 70")
            + path("M112 52H128M124 48L128 52L124 56M128 61H112M116 57L112 61L116 65", "a-k a-thin") + T(120, 100, "NTLM", mid=True))


def _golden():
    ends = [(30, y) for y in (24, 56, 88)] + [(210, y) for y in (24, 56, 88)]
    return ("".join(path(f"M120 56L{x} {y}", "a-flow") for x, y in ends) + "".join(box(x - 10, y - 8, 20, 16, r=3) for x, y in ends)
            + path("M76 36H164V76H76Z", "a-mask") + ticket(76, 36, 88, 40) + T(120, 60, "krbtgt", "a-x", True))


def _tls():
    return (path("M52 14V100M188 14V100") + path("M52 30H180") + head(188, 30, "r", "a-m") + T(120, 25, "ClientHello", mid=True)
            + path("M188 52H60") + head(52, 52, "l", "a-m") + T(120, 47, "ServerHello", mid=True)
            + box(52, 68, 136, 20, "a-s", 0) + path("M60 78H106M134 78H180", "a-flow")
            + box(112, 75, 16, 12, "a-f", 2) + path("M115.5 75V71a4.5 4.5 0 0 1 9 0V75", "a-k"))


def _dmarc():
    ok = "M{x} {y}l4 4l8-9"
    return (box(18, 32, 82, 50) + path("M20 34L59 62L98 34") + T(124, 36, "SPF") + path(ok.format(x=196, y=32)) + line(124, 45, 220, 45)
            + T(124, 61, "DKIM") + path(ok.format(x=196, y=57)) + line(124, 70, 220, 70)
            + T(124, 87, "DMARC", "a-x") + path("M197 78L207 88M207 78L197 88", "a-k"))


def _dns():
    fan = "".join(path(f"M44 78L190 {y}", "a-flow") for y in (48, 56, 64))
    return (box(18, 18, 32, 20) + T(34, 32, "NS", mid=True) + path("M50 28H112") + head(120, 28, "r", "a-m") + fan + head(194, 56)
            + dot(34, 78, 11, "a-s") + dot(206, 56, 13) + T(206, 60, "?", "a-x", True) + T(120, 100, "0x4f2a", mid=True))


def _arp():
    return (box(18, 28, 40, 26) + line(12, 60, 64, 60) + box(182, 34, 40, 22) + path("M190 34V24M214 34V24") + dot(191, 45, 2, "a-m") + dot(199, 45, 2, "a-m")
            + path("M62 44H178", "a-dash") + path("M64 52C92 54 84 84 104 84", "a-flow") + path("M136 84C156 84 150 56 172 52", "a-flow")
            + head(180, 50, -12) + dot(120, 84, 14, "a-s") + dot(120, 81, 3.5, "a-f") + path("M113 91a7 6 0 0 1 14 0", "a-k"))


def _sigma():
    bad = {(0, 0), (0, 1), (1, 0), (1, 1), (4, 0)}
    dots = "".join(dot(40 + 40 * c, 38 + 36 * r, 7, "a-f" if (c, r) in bad else "a-b") for r in range(2) for c in range(5))
    return path("M30 18H130a8 8 0 0 1 8 8V86a8 8 0 0 1-8 8H30a8 8 0 0 1-8-8V26a8 8 0 0 1 8-8Z", "a-flow") + dots


def _ir():
    out = path("M18 50H216", "a-flow") + head(226, 50)
    for i in range(6):
        x = 34 + 33 * i
        up = i % 2
        out += path(f"M{x} 50L{x + 15} {26 if up else 74}") + dot(x + 15, 26 if up else 74, 2.5, "a-m")
        out += path(f"M{x} 42L{x + 8} 50L{x} 58L{x - 8} 50Z", "a-s a-solid")
    return out + T(34, 98, "0 h", mid=True) + T(100, 98, "24 h", mid=True) + T(166, 98, "72 h", mid=True)


def _bof():
    cells = "".join(box(22 + 14 * i, 40, 14, 24, "a-s" if i < 13 else "a-b", 0) + (T(29 + 14 * i, 56, "A", "a-x", True) if i < 13 else "") for i in range(14))
    return (cells + path("M22 28H202", "a-flow") + head(210, 28) + path("M22 72V77H131V72M137 72V77H218V72")
            + T(76, 94, "buf[16]", mid=True) + T(178, 94, "ret", "a-x", True) + path("M134 34V70", "a-k"))


def _cipher():
    out = T(18, 60, "−3", "a-x")
    for i, (a, b) in enumerate(zip("DSSDUX", "APPARU")):
        x = 62 + 29 * i
        out += box(x - 10, 18, 20, 24) + T(x, 34, a, mid=True) + path(f"M{x} 46V64", "a-flow") + box(x - 10, 70, 20, 24, "a-s") + T(x, 86, b, "a-x", True)
    return out


# ---------------------------------------------------------------- outils (page /tools/)
def _t_generator():
    return (box(30, 32, 180, 30, "a-s") + T(120, 52, "7k#Qv!m2Zx&9", "a-x", True)
            + "".join(box(30 + 46 * i, 76, 42, 6, "a-f", 3) for i in range(4)))


def _t_checker():
    return (box(18, 38, 92, 30) + "".join(dot(34 + 12 * i, 53, 3.2, "a-m") for i in range(6)) + path("M112 53H142", "a-flow") + head(150, 53)
            + box(152, 38, 70, 30, "a-s") + T(187, 57, "5BAA6…", "a-x", True) + "".join(box(18 + 24 * i, 80, 20, 5, "a-f" if i < 2 else "a-m a-soft", 2.5) for i in range(4))
            + T(187, 86, "k-anon", mid=True))


def _t_jwt():
    return (T(120, 28, "eyJhbGciOiJSUzI1…", mid=True) + path("M120 38V54", "a-flow") + head(120, 62, 90)
            + box(46, 64, 148, 30, "a-s") + T(120, 83, '{"alg": "RS256"}', "a-x", True))


def _t_hash():
    return (path("M26 26H54L66 38V86H26Z", "a-b") + path("M54 26V38H66") + path("M34 50H58M34 60H58M34 70H50") + path("M78 56H106", "a-flow") + head(114, 56)
            + box(118, 40, 104, 32, "a-s") + T(170, 60, "9f86d081…", "a-x", True) + T(170, 90, "SHA-256", mid=True))


def _t_encoder():
    return (box(18, 38, 72, 34) + T(54, 59, "cyber", mid=True) + box(148, 38, 74, 34, "a-s") + T(185, 59, "Y3liZXI=", "a-x", True)
            + path("M94 48H134", "a-flow") + head(142, 48) + path("M144 63H104") + head(96, 63, "l", "a-m") + T(119, 92, "base64", mid=True))


def _t_headers():
    srv = "".join(box(x, 30, 30, 34, "a-b") + path(f"M{x + 7} 40H{x + 23}M{x + 7} 48H{x + 23}") + dot(x + 9, 56, 1.8, "a-m") for x in (20, 78))
    return (srv + path("M50 47H70", "a-flow") + head(78, 47) + path("M108 47H132", "a-flow") + head(140, 47)
            + box(142, 26, 78, 46, "a-s") + path("M144 28L181 53L218 28", "a-k") + T(35, 88, "+2 s", mid=True) + T(93, 88, "+41 s", "a-x", True) + T(181, 90, "Received", mid=True))


def _t_dns():
    rows = "".join(path(f"M78 56C100 56 96 {y} 118 {y}", "a-flow") + box(118, y - 9, 104, 18, "a-b") + T(127, y + 4, n)
                   + path(f"M202 {y}l4 4l8-8", "a-k") for y, n in ((21, "MX"), (44, "SPF"), (67, "DKIM"), (90, "DMARC")))
    return rows + box(14, 42, 64, 28, "a-s") + T(46, 60, "domain", "a-x", True)


def _t_ioc():
    rows = ((24, ((22, 40, 0), (66, 34, 1))), (38, ((22, 64, 0),)), (52, ((22, 24, 0), (50, 50, 1))), (66, ((22, 52, 0),)), (80, ((22, 78, 1),)))
    text = "".join(box(x, y, w, 8, "a-f" if k else "a-m a-soft", 3) for y, segs in rows for x, w, k in segs)
    tags = "".join(path(f"M108 {y}H146", "a-flow") + head(154, y) + box(156, y - 10, 62, 20, "a-s") + T(187, y + 4, n, "a-x", True)
                   for y, n in ((28, "URL"), (56, "IP"), (84, "CVE")))
    return text + tags


def _t_deobf():
    return (box(66, 14, 108, 24) + T(120, 30, "SQBFAFgA", mid=True) + path("M120 40V56", "a-flow") + head(120, 64, 90)
            + box(42, 66, 156, 30, "a-s") + T(120, 85, "IEX", "a-x", True) + T(20, 30, "-enc") + path("M54 81H92M148 81H186", "a-dash"))


ART = {"sql-injection": _sql, "xss-csp": _xss, "csrf-samesite": _csrf, "ssrf": _ssrf, "password-hashing": _pwhash, "jwt": _jwt,
       "oauth-pkce": _oauth, "kerberoasting": _kerb, "ntlm-relay": _ntlm, "golden-ticket": _golden, "tls": _tls,
       "spf-dkim-dmarc": _dmarc, "dns-poisoning": _dns, "arp-spoofing": _arp, "sigma-rule": _sigma, "incident-response": _ir,
       "stack-overflow": _bof, "crytp": _cipher,
       "tools/password-generator": _t_generator, "tools/password-checker": _t_checker, "tools/jwt-decoder": _t_jwt,
       "tools/hash": _t_hash, "tools/encoder": _t_encoder, "tools/email-headers": _t_headers, "tools/dns-check": _t_dns,
       "tools/ioc": _t_ioc, "tools/deobfuscator": _t_deobf}


def art(slug):
    return f'<svg class="ex-art" viewBox="0 0 240 112" aria-hidden="true" focusable="false">{ART[slug]()}</svg>'
