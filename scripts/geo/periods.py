"""Faits géopolitiques du mois et de l'année, à partir de Wikipédia.

Les flux des médias ne remontent qu'à quelques jours : ils servent à la semaine. Pour les périodes
plus longues, deux sources tenues à la main par les contributeurs de Wikipédia (CC BY-SA 4.0) :
- « Portal:Current events » : une page par jour, événements rangés par sujet, avec liens de presse ;
- la page de l'année (« 2026 ») : liste des événements marquants.
Un fait = un sujet (l'article Wikipédia qui regroupe ses événements). Il est classé d'après le nombre
de jours où il est dans l'actualité, le nombre de médias cités et, pour l'année, le nombre de langues
où l'article existe et sa présence dans la page de l'année. Titres et résumés viennent des articles
dans chacune des 6 langues, quand ils existent.

Règles de l'API (https://www.mediawiki.org/wiki/API:Etiquette) : client identifié, requêtes l'une
après l'autre, regroupées par 50 titres, paramètre maxlag. Les textes sont des données NON FIABLES
(n'importe qui peut modifier Wikipédia) : bornés, sans balises, échappés à l'affichage.
"""
import datetime as dt
import hashlib
import html
import json
import math
import re
import time
import urllib.parse
from collections import Counter, defaultdict

import build_news as bn
import countries as geo
import kinds as kd

LANGS = bn.LANGS
MONTH_DAYS, YEAR_DAYS = 30, 365
MAX_EVENTS = 12          # événements affichés dans la chronologie d'une fiche
TEXT_MAX, INTRO_MAX = 400, 420
MONTHS = ("January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
          "November", "December")
SKIP_SECTIONS = re.compile(r"sport|arts? and culture|disaster|health|environment|recent deaths", re.I)
CORE_SECTIONS = re.compile(r"armed conflict|international relations|politics and elections", re.I)
# sujets trop larges pour être un fait : on prend le sujet du dessous
BROAD = re.compile(r"^(?:Middle Eastern crisis|(?:Economic |Humanitarian )?impact of|War on terror|Islamic State|Terrorism|Spillover of|List of|Timeline of)", re.I)
# un article qui décrit un événement (et non un pays, une personne ou un lieu)
EVENT = re.compile(
    r"\b(?:19|20)\d\d\b|\b(?:wars?|conflicts?|crisis|insurgency|elections?|referendum|strikes?|airstrikes?|attacks?|offensive|"
    r"protests?|coup|agreement|memorandum|treaty|accords?|summit|invasion|sanctions|assassination|killing|blockade|massacre|"
    r"intervention|operation|cyberattacks?|hack|dispute|talks|negotiations|genocide|occupation|tariffs?|trade war|ceasefire|"
    r"impeachment|trial|resignation|revolution|uprising|expansion|annexation|clashes|bombing|siege|raid)\b", re.I)



def is_event(title, year):
    """Vrai si l'article décrit un événement précis et actuel : ni un article général (« Cyberattack »),
    ni un événement d'une année passée (le référendum de 2019 pour un vote de 2026)."""
    if not EVENT.search(title):
        return False
    years = [int(y) for y in re.findall(r"\b(?:19|20)\d\d\b", title)]
    if years and "present" not in title and max(years) < year - 1:
        return False
    return bool(years or re.search(r"\s[A-Z]", title) or geo.countries(title))


# --------------------------------------------------------------------------- API
def api(host, **params):
    # Wikidata compte aussi le retard de son service de recherche, sans rapport avec nos quelques lectures
    params.update(format="json", formatversion="2", maxlag="60" if "wikidata" in host else "5")
    url = f"https://{host}/w/api.php?" + urllib.parse.urlencode(params)
    for attempt in range(3):
        data = json.loads(bn.fetch(url))
        if data.get("error", {}).get("code") != "maxlag":
            break
        time.sleep(5 * (attempt + 1))
    if "error" in data:
        raise ValueError(f"{host} : {str(data['error'].get('info'))[:120]}")
    return data


def batches(seq, n):
    seq = list(seq)
    return [seq[i:i + n] for i in range(0, len(seq), n)]


def query(host, **params):
    """Toutes les réponses d'une requête « query », suites comprises."""
    more = {}
    for _ in range(20):
        data = api(host, action="query", **params, **more)
        yield data.get("query", {})
        more = data.get("continue")
        if not more:
            return


def wikitext(titles):
    out = {}
    for group in batches(titles, 50):
        for q in query("en.wikipedia.org", prop="revisions", rvprop="content", rvslots="main", titles="|".join(group)):
            for page in q.get("pages", []):
                revs = page.get("revisions")
                if revs:
                    out[page["title"]] = revs[0]["slots"]["main"].get("content", "")
    return out


def resolve(titles):
    """Titre -> (titre après redirections, identifiant Wikidata)."""
    out = {}
    for group in batches(sorted(set(titles)), 50):
        alias, ids = {}, {}
        for q in query("en.wikipedia.org", prop="pageprops", ppprop="wikibase_item|disambiguation", redirects="1",
                       titles="|".join(group)):
            for r in q.get("normalized", []) + q.get("redirects", []):
                alias[r["from"]] = r["to"]
            for page in q.get("pages", []):
                props = page.get("pageprops", {})
                if not page.get("missing") and "disambiguation" not in props:
                    ids[page["title"]] = props.get("wikibase_item")
        for t in group:
            final = t
            for _ in range(4):
                final = alias.get(final, final)
            if final in ids:
                out[t] = (final, ids[final])
    return out


def sitelinks(ids):
    """Identifiant Wikidata -> {"n": nombre de Wikipédias, "fr": titre, …}."""
    out = {}
    for group in batches(sorted(set(ids)), 50):
        data = api("www.wikidata.org", action="wbgetentities", ids="|".join(group), props="sitelinks")
        for qid, ent in data.get("entities", {}).items():
            links = {k: v["title"] for k, v in ent.get("sitelinks", {}).items()
                     if k.endswith("wiki") and k not in ("commonswiki", "specieswiki", "metawiki", "wikidatawiki")}
            out[qid] = {"n": len(links), **{x: links[x + "wiki"] for x in LANGS if x + "wiki" in links}}
    return out


def intros(lang, titles):
    out = {}
    host = f"{lang}.wikipedia.org"
    for group in batches(sorted(set(titles)), 20):
        for q in query(host, prop="extracts", exintro="1", explaintext="1", exlimit="20", exchars="700", titles="|".join(group)):
            for page in q.get("pages", []):
                if page.get("extract"):
                    out[page["title"]] = tidy(page["extract"])
    return out


def tidy(text):
    """Introduction d'article : sans parenthèses (prononciations, traductions), coupée à la fin d'une phrase."""
    text = re.sub(r"\s+", " ", text or "").strip()
    for _ in range(3):
        text = re.sub(r"\s?\([^()]{0,300}\)", "", text)
    text = re.sub(r"\s+([,.;:])", r"\1", text)
    return cut(text, INTRO_MAX)


def cut(text, limit):
    text = re.sub(r"(?:\.\.\.|…)$", "", text).strip()
    if len(text) > limit or not re.search(r"[.!?»”\"]$", text):
        ends = [m.end() for m in re.finditer(r"(?<=\w{3})[.!?](?=\s|$)", text[:limit])]
        if ends and ends[-1] >= 60:
            return text[:ends[-1]]
        if len(text) > limit:
            return text[:limit - 1].rsplit(" ", 1)[0].rstrip(" ,;:-–—") + "…"
    return text


# --------------------------------------------------------------------------- lecture du wikicode
def drop_between(s, start, end):
    """Retire start…end (références, commentaires) en un seul passage."""
    out, pos = [], 0
    while True:
        a = s.find(start, pos)
        if a < 0:
            break
        b = s.find(end, a + len(start))
        out.append(s[pos:a])
        if b < 0:
            return "".join(out)
        pos = b + len(end)
    return "".join(out) + s[pos:]


def drop_refs(s):
    s = drop_between(s, "<!--", "-->")
    s = re.sub(r"<ref\b[^<>]{0,500}/>", "", s)
    return drop_between(s, "<ref", "</ref>")


def _template(m):
    parts = [p.strip() for p in m.group(1).split("|")]
    name, args = parts[0].lower(), [p for p in parts[1:] if p and "=" not in p]
    if name in ("nowrap", "flag", "flagcountry", "flagu", "lang", "transl") and args:
        return args[-1] if name in ("lang", "transl") else args[0]
    if name in ("uss", "hms", "ins") and args:
        return f"{name.upper()} {args[0]}"
    if name == "ship" and args:
        return " ".join(args[:2])
    return ""


def read_line(line):
    """Ligne de wikicode -> (texte, articles liés, sources de presse)."""
    line = line[:6000]
    for _ in range(4):
        line, n = re.subn(r"\{\{([^{}]{0,800})\}\}", _template, line)
        if not n:
            break
    sources, links = [], []

    def ext(m):
        url = bn.safe_url(m.group(1))
        name = re.sub(r"[\[\]'()]", "", (m.group(2) or "").split("|")[-1]).strip()
        if url and name:
            sources.append((name[:60], url))
        return ""

    def wiki(m):
        target, _, label = m.group(1).partition("|")
        target = target.split("#")[0].replace("_", " ").strip().lstrip(":")
        if re.match(r"(?:File|Image|Category):", target, re.I):
            return ""
        if target:
            links.append(target[:1].upper() + target[1:])
        return label or target

    line = re.sub(r"\[(https?://[^\s\[\]]{1,1500})(?:\s+((?:[^\[\]]|\[\[[^\[\]]{0,200}\]\]){0,300}))?\]", ext, line)
    line = re.sub(r"\[\[([^\[\]]{1,400})\]\]", wiki, line)
    text = html.unescape(re.sub(r"<[^<>]{0,300}>", "", line)).replace("'''", "").replace("''", "")
    text = re.sub(r"\s+", " ", text).strip(" *:;")
    text = re.sub(r"\s+([,.;:])", r"\1", text)
    return cut(text, TEXT_MAX) if len(text) > TEXT_MAX else text, links, sources


def iso(day):
    return dt.datetime(day.year, day.month, day.day, 12, tzinfo=dt.timezone.utc).isoformat()


def parse_day(text, day):
    """Page d'un jour -> événements {day, section, topics, text, links, sources}."""
    out, section, stack = [], "", {}
    for line in drop_refs(text).splitlines():
        line = line.strip()
        head = re.fullmatch(r"(?:;|''')\s*([^']{3,60}?)\s*(?:'''|:)?", line)
        if head and not line.startswith("*"):
            section, stack = head.group(1), {}
            continue
        m = re.match(r"(\*+)\s*(.*)", line)
        if not m or SKIP_SECTIONS.search(section):
            continue
        depth = len(m.group(1))
        body, links, sources = read_line(m.group(2))
        stack = {d: t for d, t in stack.items() if d < depth}
        if sources:
            if body:
                out.append({"day": day, "section": section, "topics": [stack[d] for d in sorted(stack)],
                            "text": body, "links": links, "sources": sources})
        elif links or body:
            stack[depth] = links[0] if links else body[:120]
    return out


DATE = re.compile(r"^(" + "|".join(MONTHS) + r")\s+(\d{1,2})\b(?:\s*(?:[–—-]|to|and)\s*(?:(?:" + "|".join(MONTHS)
                  + r")\s+)?\d{1,2}\b)?\s*[–—:-]?\s*(.*)$")


def parse_year(text, year):
    """Page d'une année -> événements datés {day, text, links}."""
    text = drop_refs(text)
    start = re.search(r"^==\s*Events\s*==\s*$", text, re.M)
    if start:
        text = text[start.end():]
    stop = re.search(r"^==\s*(?!Events)[^=\n]+==\s*$", text, re.M) if start else re.search(
        r"^==+\s*(?:Births|Deaths|Predicted|Scheduled|Nobel|See also|References)\b", text, re.M)
    if stop:
        text = text[:stop.start()]
    out, day = [], None
    for line in text.splitlines():
        m = re.match(r"(\*+)\s*(.*)", line.strip())
        if not m:
            continue
        body, links, _ = read_line(m.group(2))
        links = [x for x in links if not re.fullmatch(r"(?:" + "|".join(MONTHS) + r") \d{1,2}", x)]
        d = DATE.match(body)
        if d:
            try:
                day = dt.date(year, MONTHS.index(d[1]) + 1, int(d[2]))
            except ValueError:
                day = None
            body = d[3]
        if day and len(body) > 20:
            out.append({"day": day, "text": body[:1].upper() + body[1:], "links": links})
    return out


# --------------------------------------------------------------------------- faits
def topic_of(ev):
    """Article qui regroupe l'événement : le sujet le plus haut qui ne soit pas trop large."""
    topics = [t for t in ev["topics"] if not BROAD.match(t)]
    for t in topics + ev["links"]:
        if is_event(t, ev["day"].year) and not BROAD.match(t):
            return t
    return None


def relevant(ev, bg):
    text = ev["text"] + " " + " ".join(ev.get("topics", []))
    if bg.SPORT.search(text) or bg.CULTURE.search(text):
        return False
    if not (geo.countries(text) or geo.organisations(text)):
        return False
    if CORE_SECTIONS.search(ev.get("section", "")):
        return True
    # une avancée technologique compte même sans mot politique (« Artemis II… »)
    return bool(bg.GEO.search(text)) or kd.kind_of([{"title": ev["text"]}]) in ("cyber", "ai", "tech")


def make_fact(title, events, bg, prefix, title_is_article=True, curated=None):
    """Assemble un fait à partir de ses événements (triés par date)."""
    events = sorted(events, key=lambda x: x["day"])
    weights, orgs = Counter(), Counter()
    for c, k in geo.countries(title).items():
        weights[c] += 3 * len(events)
    for ev in events:
        for c, k in geo.countries(ev["text"]).items():
            weights[c] += min(k, 2)
        for o in geo.organisations(ev["text"]):
            orgs[o] += 1
    involved, core, region = bg.locate(weights, orgs)
    title_orgs = geo.organisations(title)
    if title_orgs and not geo.countries(title):  # élection à l'ONU : les pays cités sont ceux des candidats
        involved, core, region = [], [], geo.ORG_REGION[title_orgs[0]]
    kind = kd.kind_of([{"title": title, "x": ""}] * max(1, len(events) // 4) + [{"title": x["text"]} for x in events])
    # le nom de l'article tranche : une élection reste une élection, même marquée par des violences
    if re.search(r"\b(?:political violence|unrest|protests?|riots?)\b", title, re.I):
        kind = "protest"
    elif re.search(r"\b(?:elections?|referendum)\b", title, re.I):
        kind = "election"
    elif re.search(r"\b(?:wars?|insurgency|(?:armed|civil) conflict)\b", title, re.I) and not re.search(
            r"trade|cyber|disinformation|econom|internet|protest", title, re.I):
        kind = "conflict"
    elif title_orgs and not geo.countries(title) and kind not in kd.THEMES:
        kind = "diplomacy"
    names = Counter(n for ev in events for n in {s[0] for s in ev.get("sources", [])})
    days = {ev["day"] for ev in events}
    return {"id": prefix + hashlib.sha1(title.encode()).hexdigest()[:14], "article": title if title_is_article else None,
            "title": {"en": title}, "intro": {}, "wiki": {}, "all": events, "countries": involved,
            "primary": core[0] if core else None, "region": region, "orgs": [o for o, _ in orgs.most_common(3)],
            "kind": kind, "cat": kd.CATEGORY[kind], "days": len(days), "outlets": [n for n, _ in names.most_common()],
            "first": iso(min(days)), "date": iso(max(days)), "curated": curated,
            "geo_title": bool(bg.GEO.search(title) or any(bg.GEO.search(x["text"]) for x in events[:3]))}


def key_events(events, since):
    """Événements affichés : le plus sourcé de chaque tranche de la période, du plus ancien au plus récent."""
    events = sorted((x for x in events if x["day"] >= since), key=lambda x: x["day"])
    if len(events) <= MAX_EVENTS:
        chosen = events
    else:
        t0, span = events[0]["day"], max(1, (events[-1]["day"] - events[0]["day"]).days + 1)
        slots = defaultdict(list)
        for ev in events:
            slots[(ev["day"] - t0).days * MAX_EVENTS // span].append(ev)
        first = [events[0]] if (t0 - since).days > 10 else []   # le début, s'il a eu lieu pendant la période
        chosen = first + [max(v, key=lambda x: (bool(x.get("curated")), len(x.get("sources", [])), len(x["links"]))) for _, v in sorted(slots.items())]
        chosen = [x for i, x in enumerate(chosen) if x not in chosen[:i]]
    return [{"d": iso(x["day"]), "t": x["text"], "s": x.get("sources", [])[:3]} for x in chosen]


def month_candidates(events, bg):
    groups = defaultdict(list)
    for ev in events:
        if relevant(ev, bg):
            groups[topic_of(ev) or "=" + ev["text"]].append(ev)
    out = []
    for t, evs in groups.items():
        alone = t.startswith("=")
        f = make_fact(t[1:] if alone else t, evs, bg, "f-m-", not alone)
        f["score"] = f["days"] + 0.5 * min(len(f["outlets"]), 12)
        f["solid"] = f["days"] >= 2 or len(f["outlets"]) >= 2
        # une nouvelle économique isolée et nationale (une banque qui ferme) n'est pas géopolitique
        if not (alone and f["cat"] == "industry" and len(f["countries"]) < 2):
            out.append(f)
    return out


def enrich(facts):
    """Redirections, langues : complète titres et résumés, fusionne les sujets qui sont le même article."""
    known = resolve([f["article"] for f in facts if f["article"]])
    links = sitelinks([q for _, q in known.values() if q])
    merged = {}
    for f in facts:
        hit = known.get(f["article"]) if f["article"] else None
        if f["article"] and not hit:
            f["article"] = None
        if hit:
            f["article"] = hit[0]
            f["title"]["en"] = hit[0]
            f["wiki"] = {x: t for x, t in links.get(hit[1], {}).items() if x != "n"}
            f["wiki"].setdefault("en", hit[0])
            f["langs"] = links.get(hit[1], {}).get("n", 1)
        # « Russo-Ukrainian war » et « Russo-Ukrainian war (2022–present) » : le même fait
        merged.setdefault(re.sub(r"\s*\([^()]*\)$", "", f["article"] or "") or f["id"], []).append(f)
    return merged


def localise(facts):
    """Titre et introduction dans chaque langue où l'article existe."""
    for lang in LANGS:
        texts = intros(lang, [f["wiki"][lang] for f in facts if lang in f["wiki"]])
        for f in facts:
            t = f["wiki"].get(lang)
            if t:
                f["title"][lang] = re.sub(r"\s*\([^()]*\)$", "", t) if lang != "ru" else t
                if texts.get(t):
                    f["intro"][lang] = texts[t]


def finish(f, since):
    """Forme enregistrable (JSON) et affichable d'un fait."""
    f["events"] = key_events(f.pop("all"), since)
    f["n_outlets"], f["outlets"] = len(f["outlets"]), f["outlets"][:12]
    for k in ("curated", "article", "langs", "geo_title"):
        f.pop(k, None)
    return f


def build(now, bg, log=print):
    today = now.date()
    days = [today - dt.timedelta(days=i) for i in range(YEAR_DAYS)]
    name = {f"Portal:Current events/{d.year} {MONTHS[d.month - 1]} {d.day}": d for d in days}
    pages = wikitext(name)
    events = [ev for t, d in name.items() if t in pages for ev in parse_day(pages[t], d)]
    log(f"Wikipédia : {len(pages)} jours lus sur {len(days)}, {len(events)} événements")
    if len(events) < 100:
        raise ValueError("trop peu d'événements lus sur Wikipédia")

    # ---- mois
    since = today - dt.timedelta(days=MONTH_DAYS)
    cands = month_candidates([x for x in events if x["day"] >= since], bg)
    cands.sort(key=lambda f: -f["score"])
    month = combine(enrich(cands[:200]), bg, "f-m-")
    log(f"mois : {len(cands)} sujets")
    month = bg.select(month, relax=True)

    # ---- année : sujets suivis dans la durée + événements retenus dans la page de l'année
    since_y = days[-1]
    groups = defaultdict(list)
    for ev in events:
        t = topic_of(ev)
        if t and relevant(ev, bg):
            groups[t].append(ev)
    cands = [make_fact(t, evs, bg, "f-y-") for t, evs in groups.items()]
    cands = [f for f in cands if f["days"] >= 3 or (f["cat"] in kd.THEMES and f["days"] >= 2)]
    cands.sort(key=lambda f: -f["days"])
    curated = []
    for y in sorted({days[-1].year, today.year}):
        page = wikitext([str(y)]).get(str(y), "")
        got = [x for x in parse_year(page, y) if since_y <= x["day"] <= today]
        kept = [x for x in got if relevant(x, bg) and not (bg.MISHAP.search(x["text"]) and not bg.GEO.search(x["text"]))]
        log(f"page {y} : {len(got)} événements dans la période, {len(kept)} géopolitiques")
        curated += kept
    for x in curated:
        x["curated"] = True
        article = next((t for t in x["links"] if is_event(t, x["day"].year)), None)
        cands.append(make_fact(article or x["text"], [x], bg, "f-y-", bool(article), curated=x["text"]))
    year = combine(enrich(cands[:350] + [c for c in cands[350:] if c["curated"]]), bg, "f-y-")
    for f in year:
        f["score"] = 2 * math.log2(1 + f["days"]) + 3 * math.log2(1 + f.get("langs", 0)) + (9 if f["curated"] else 0)
        f["solid"] = True
    log(f"année : {len(year)} sujets")
    year = bg.select(year, relax=True)
    localise(month + year)
    return {"month": [finish(f, since) for f in month], "year": [finish(f, since_y) for f in year]}


def combine(merged, bg, prefix):
    out = []
    for fs in merged.values():
        fs = sorted(fs, key=lambda x: -x["days"])
        f = fs[0]
        if len(fs) > 1:
            curated = next((x["curated"] for x in fs if x["curated"]), None)
            evs = [ev for x in fs for ev in x["all"]]
            g = make_fact(f["title"]["en"], evs, bg, prefix, True, curated)
            g.update(wiki=f["wiki"], langs=f.get("langs", 1), article=f["article"])
            f = g
        if "score" not in f or len(fs) > 1:
            f["score"] = f["days"] + 0.5 * min(len(f["outlets"]), 12)
            f["solid"] = f["days"] >= 2 or len(f["outlets"]) >= 2
        if f["countries"] or f["orgs"]:
            out.append(f)
    return out
