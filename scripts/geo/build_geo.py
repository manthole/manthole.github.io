#!/usr/bin/env python3
"""Génère la page « Géopolitique » du site : geopolitics/index.html et data/geo-archive.json.

Lancé par GitHub Actions (toutes les 6 heures et à chaque publication), après la page Actus :
1. télécharge les flux « monde » de médias internationaux de tous les continents ;
2. garde les articles géopolitiques (guerres, diplomatie, élections, sanctions, manifestations…)
   qui citent au moins un pays ou une organisation internationale ;
3. fusionne avec l'archive déjà publiée sur le site (la mémoire de la semaine, sans commit) ;
4. regroupe les articles qui racontent le même fait et classe les faits par nombre de médias ;
5. retient 20 faits au plus sur 7 jours, avec au moins un fait par grande région du monde quand il
   y en a un, 6 au plus par région et 3 au plus par pays ;
6. écrit la page : titres, dates, liens et, dans la fiche de chaque fait, de très courts extraits
   attribués (EXTRACT_MAX caractères) ; le contenu reste chez les médias.

Sécurité : les flux sont des données NON FIABLES (mêmes protections que build_news.py :
taille et durée bornées, DTD refusées, tout le texte échappé, seuls les liens http(s) gardés).
Une source en panne n'empêche jamais la publication.

Usage : python3 scripts/geo/build_geo.py [--root .] [--offline]
"""
import argparse
import concurrent.futures
import datetime as dt
import hashlib
import json
import math
import re
import sys
import urllib.error
import urllib.parse
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "news"))
import build_news as bn  # noqa: E402  (téléchargement, lecture des flux, langues, échappement)
import countries as geo  # noqa: E402
import kinds as kd  # noqa: E402
import periods  # noqa: E402

from build_news import L5, LD, LANGS, e, parse_date  # noqa: E402

SITE = bn.SITE
PAGE_URL = SITE + "/geopolitics/"
PERIODS_URL = SITE + "/data/geo-periods.json"
ARCHIVE_URL = SITE + "/data/geo-archive.json"
KEEP_DAYS = 10
WEEK_DAYS = 7
MAX_FACTS = 20
MAX_PER_REGION = {"world": 3}   # 6 par défaut
DEFAULT_PER_REGION = 6
MAX_PER_COUNTRY = 2
MIN_PER_CATEGORY = 2             # faits visés pour chaque catégorie demandée, quand il y en a
MAX_PER_CATEGORY = {"war": 6}    # 4 par défaut
DEFAULT_PER_CATEGORY = 4
EXTRACT_MAX = 180    # longueur maximale d'un extrait du résumé fourni dans le flux
LINK_DAYS = 3        # écart maximal entre un article et le reste de son fait
SIM_JOIN = 0.30      # similarité minimale pour rattacher un article à un fait
SIM_MERGE = 0.42     # similarité minimale pour fusionner deux faits
SIM_TOPIC = 0.20     # … ou deux faits qui concernent exactement les mêmes pays (une même crise)

# Médias internationaux, flux « monde » en anglais (une seule langue : le regroupement compare
# les mots des titres). « cc » : pays du média, affiché dans la liste des sources.
SOURCES = [
    {"id": "bbc", "name": "BBC News", "cc": "GB", "home": "https://www.bbc.com/news/world",
     "feeds": ["https://feeds.bbci.co.uk/news/world/rss.xml", "https://feeds.bbci.co.uk/news/technology/rss.xml",
               "https://feeds.bbci.co.uk/news/business/rss.xml"]},
    {"id": "guardian", "name": "The Guardian", "cc": "GB", "home": "https://www.theguardian.com/world",
     "feeds": ["https://www.theguardian.com/world/rss"]},
    {"id": "aljazeera", "name": "Al Jazeera", "cc": "QA", "home": "https://www.aljazeera.com",
     "feeds": ["https://www.aljazeera.com/xml/rss/all.xml"]},
    {"id": "dw", "name": "DW", "cc": "DE", "home": "https://www.dw.com/en/world/s-1429",
     "feeds": ["https://rss.dw.com/xml/rss-en-world", "https://rss.dw.com/xml/rss-en-bus"]},
    {"id": "france24", "name": "France 24", "cc": "FR", "home": "https://www.france24.com/en/",
     "feeds": ["https://www.france24.com/en/rss"]},
    {"id": "lemonde", "name": "Le Monde (English)", "cc": "FR", "home": "https://www.lemonde.fr/en/international/",
     "feeds": ["https://www.lemonde.fr/en/international/rss_full.xml"]},
    {"id": "euronews", "name": "Euronews", "cc": None, "home": "https://www.euronews.com",
     "feeds": ["https://www.euronews.com/rss?level=theme&name=news"]},
    {"id": "npr", "name": "NPR", "cc": "US", "home": "https://www.npr.org/sections/world/",
     "feeds": ["https://feeds.npr.org/1004/rss.xml"]},
    {"id": "globalnews", "name": "Global News", "cc": "CA", "home": "https://globalnews.ca/world/",
     "feeds": ["https://globalnews.ca/world/feed/"]},
    {"id": "mercopress", "name": "MercoPress", "cc": "UY", "home": "https://en.mercopress.com",
     "feeds": ["https://en.mercopress.com/rss/"]},
    {"id": "africanews", "name": "Africanews", "cc": "CG", "home": "https://www.africanews.com",
     "feeds": ["https://www.africanews.com/feed/rss"]},
    {"id": "hindu", "name": "The Hindu", "cc": "IN", "home": "https://www.thehindu.com/news/international/",
     "feeds": ["https://www.thehindu.com/news/international/feeder/default.rss"]},
    {"id": "cna", "name": "CNA", "cc": "SG", "home": "https://www.channelnewsasia.com",
     "feeds": ["https://www.channelnewsasia.com/api/v1/rss-outbound-feed?_format=xml&category=6511",
               "https://www.channelnewsasia.com/api/v1/rss-outbound-feed?_format=xml&category=6311",
               "https://www.channelnewsasia.com/api/v1/rss-outbound-feed?_format=xml&category=6936"]},
    {"id": "yonhap", "name": "Yonhap", "cc": "KR", "home": "https://en.yna.co.kr", "domestic": True,
     "feeds": ["https://en.yna.co.kr/RSS/news.xml"]},
    {"id": "japantimes", "name": "The Japan Times", "cc": "JP", "home": "https://www.japantimes.co.jp", "domestic": True,
     "feeds": ["https://www.japantimes.co.jp/feed/"]},
    {"id": "rnz", "name": "RNZ", "cc": "NZ", "home": "https://www.rnz.co.nz/news/world",
     "feeds": ["https://www.rnz.co.nz/rss/world.xml", "https://www.rnz.co.nz/rss/pacific.xml"]},
    {"id": "un", "name": "UN News", "cc": None, "home": "https://news.un.org/en/",
     "feeds": ["https://news.un.org/feed/subscribe/en/news/all/rss.xml"]},
    # médias spécialisés : les rubriques « monde » parlent peu de cybersécurité, d'IA et de technologies
    {"id": "scmp", "name": "South China Morning Post", "cc": "HK", "home": "https://www.scmp.com/tech",
     "feeds": ["https://www.scmp.com/rss/36/feed"]},
    {"id": "therecord", "name": "The Record", "cc": "US", "home": "https://therecord.media",
     "feeds": ["https://therecord.media/feed"]},
    {"id": "cyberscoop", "name": "CyberScoop", "cc": "US", "home": "https://cyberscoop.com",
     "feeds": ["https://cyberscoop.com/feed/"]},
    {"id": "restofworld", "name": "Rest of World", "cc": None, "home": "https://restofworld.org",
     "feeds": ["https://restofworld.org/feed/latest"]},
]
SOURCE_NAMES = {s["id"]: s["name"] for s in SOURCES}
# médias nationaux (« domestic ») : un titre comme « Lee chairs meeting… » parle de leur pays
DOMESTIC = {s["id"]: s["cc"] for s in SOURCES if s.get("domestic")}
PRIORITY = {s["id"]: i for i, s in enumerate(SOURCES)}

# --------------------------------------------------------------------------- tri des articles
# Rubriques sans rapport (adresse de l'article) : sport, culture, vidéos, galeries, tribunes…
EXCLUDE_URL = re.compile(
    r"/(?:sports?|football|soccer|cricket|tennis|golf|rugby|formula-?1|f1|motorsport|athletics|olympics?|"
    r"lifestyle|lifeandstyle|life|life-and-style|culture|arts?|entertainment|music|film|films|movies?|tv|tv-and-radio|"
    r"television|travel|food|fashion|style|books|games|gaming|science|weather|obituaries|crosswords?|"
    r"quiz(?:zes)?|newsletters?|podcasts?|videos?|gallery|galleries|in-pictures|pictures|photos?|"
    r"opinions?|commentisfree|comment|commentary|editorials?|letters|programmes?|programs?|audio|shows)(?:/|$)",
    re.I)
EXCLUDE_TITLE = re.compile(
    r"^(?:photos?|in pictures|pictures|video|watch|listen|podcast|quiz|opinion|editorial|letters?|crossword)\b|"
    r"\b(?:briefing|newsletter|week in pictures|the week in|recap|horoscope|live score|top \d+|best of|year in review|interviews|q&a|explainer)\b", re.I)
SPORT = re.compile(
    r"\b(?:football|soccer|premier league|champions league|la liga|serie a|bundesliga|nba|nfl|mlb|nhl|"
    r"cricket|test match|t20|ipl|tennis|wimbledon|grand slam|golf|rugby|formula one|formula 1|grand prix|"
    r"olympi\w*|paralympi\w*|athletics|marathon|boxing|ufc|cycling|tour de france|striker|midfielder|"
    r"goalkeeper|keeper|transfer window|semi-final|quarter-final|matchday)\b", re.I)
CULTURE = re.compile(
    r"\b(?:film|movie|box office|actor|actress|singer|rapper|album|concert|oscars?|grammys?|celebrity|"
    r"k-pop|netflix|hollywood|bollywood|fashion|recipe|restaurant|chef|horoscope)\b", re.I)
# Ce qui fait un fait géopolitique : relations entre États, pouvoir, conflits, droits, frontières.
# Drames, accidents, catastrophes, épidémies, crimes : écartés quand le titre ne dit rien de politique
# (« Stampede at Christmas charity event… », « Retirement home fire kills 14… »).
MISHAP = re.compile(
    r"\b(?:fires?|blaze|stampede|crush|crash\w*|collid\w*|collision|derail\w*|earthquake|quake|floods?|flooding|"
    r"landslides?|storms?|cyclone|hurricane|typhoon|tornado|wildfires?|heatwave|drought|volcan\w*|eruption|"
    r"avalanche|explosion|blast|outbreak|epidemic|ebola|cholera|measles|virus|disease|shooting|shooter|"
    r"stabbing|murder\w*|homicide|drown\w*|accident)\b", re.I)
GEO = re.compile(r"\b(?:" + "|".join([
    r"wars?", r"wartime", r"warplanes?", r"warships?", r"ceasefires?", r"cease-fire", r"truce", r"armistice",
    r"peace", r"talks", r"negotiat\w*", r"mediat\w*", r"summits?", r"treat(?:y|ies)", r"accords?", r"pacts?",
    r"alliances?", r"all(?:y|ies)", r"sanction\w*", r"tariffs?", r"embargo\w*", r"export controls?",
    r"trade (?:war|deal|talks|pact|dispute)", r"elections?", r"electoral", r"votes?", r"voted", r"voting",
    r"voters?", r"ballots?", r"polls?", r"referendum\w*", r"president\w*", r"presidency", r"prime minister\w*",
    r"premier", r"chancellor", r"ministers?", r"ministry", r"government\w*", r"cabinet", r"parliament\w*",
    r"lawmakers?", r"legislat\w*", r"senate", r"senators?", r"congress\w*", r"opposition", r"coalition",
    r"ruling party", r"juntas?", r"coups?", r"regimes?", r"dictator\w*", r"authoritarian\w*", r"martial law",
    r"state of emergency", r"constitution\w*", r"impeach\w*", r"resign\w*", r"sworn in", r"inaugurat\w*",
    r"military", r"army", r"armies", r"armed forces", r"troops?", r"soldiers?", r"navy", r"naval", r"air force",
    r"missiles?", r"rockets?", r"drones?", r"air ?strikes?", r"strikes?", r"struck", r"bomb\w*", r"shelling",
    r"artillery", r"offensive", r"invasion", r"invad\w*", r"occupation", r"occupied", r"annex\w*",
    r"incursions?", r"rebels?", r"rebellion", r"militia\w*", r"militants?", r"insurgen\w*", r"jihadi\w*",
    r"terror\w*", r"hostages?", r"captives?", r"prisoners?", r"detainees?", r"protest\w*", r"demonstrat\w*",
    r"unrest", r"riots?", r"crackdown", r"dissidents?", r"activists?", r"diplomat\w*", r"embass(?:y|ies)",
    r"ambassadors?", r"envoys?", r"foreign (?:minister|ministry|policy|secretary)", r"secretary of state",
    r"nuclear", r"uranium", r"enrichment", r"warheads?", r"borders?", r"refugees?", r"migrants?", r"migration",
    r"asylum", r"deport\w*", r"humanitarian", r"aid", r"famine", r"genocide", r"war crimes?", r"atrocit\w*",
    r"massacres?", r"tribunal", r"indict\w*", r"extradit\w*", r"independence", r"separatis\w*", r"secession",
    r"sovereign\w*", r"territor\w*", r"blockade", r"strait", r"espionage", r"spy", r"spies", r"spying",
    r"assassinat\w*", r"leaders?", r"geopoliti\w*", r"clashes", r"fighting", r"conflicts?", r"combat",
    r"front ?line", r"battles?", r"siege",
    # français
    r"guerre", r"cessez-le-feu", r"trêve", r"paix", r"pourparlers", r"négociation\w*", r"sommet", r"traité",
    r"élection\w*", r"électora\w*", r"scrutin", r"président\w*", r"premier ministre", r"ministres?",
    r"gouvernement\w*", r"parlement\w*", r"députés?", r"coup d'[ée]tat", r"junte", r"régime", r"armée",
    r"militaires?", r"troupes", r"soldats", r"frappes?", r"bombard\w*", r"rebelles", r"milices?",
    r"terroris\w*", r"otages?", r"prisonniers?", r"manifest\w*", r"ambassad\w*", r"nucléaire", r"frontières?",
    r"réfugiés?", r"humanitaire", r"génocide", r"indépendance", r"souveraineté", r"conflits?", r"combats?",
    r"affrontements?",
    # rivalités technologiques et industrielles
    r"rivalry", r"national security", r"state-(?:backed|sponsored|linked)", r"regulators?", r"regulations?", r"export (?:curbs?|bans?)",
]) + r")\b", re.I)
LIVE = re.compile(r"\blive\b|/live/|en direct", re.I)
SOFT_LEAD = re.compile(r"^(?:why|how|what|who|is|are|can|could|will|should)\b|\?|what we know|explained|explainer", re.I)

TERM = re.compile(r"[a-z0-9][a-z0-9\-]{1,40}")
STOP = set("""
a an the of to in on at for from by with and or but as is are was were be been being has have had do does did it its
this that these those after before over into about against via new more most than up out not no all any can could will
would may might must says say said saying tell tells told report reports reported warn warns warned call calls called
urge urges urged amid how why what who whom when where which while also just now still yet again back since during under
between among across around near off per vs versus here there their them they he she his her him we our us you your me
my mr mrs ms dr one two three four five six seven eight nine ten first second third last latest live update updates
breaking video watch photos week weeks day days year years month months today yesterday tomorrow time times people
news know want wants get gets got make makes made take takes took come comes came go goes went see seen set way part
many much few other others some such own same top big biggest major key s t don won didn isn amp quot
le la les un une des du de d l au aux et ou en dans sur par pour avec sans sous chez est sont ont été être plus moins
qui que quoi dont où ce cet cette ces son sa ses leur leurs se ne pas après avant contre selon face entre lors depuis vers
""".split())


def stem(w):
    """Racine grossière d'un mot en minuscules (strikes = strike, killed = kill, talks = talk)."""
    if len(w) > 5 and w.endswith("ies"):
        return w[:-3] + "y"
    if len(w) > 5 and w.endswith(("ches", "shes", "sses", "xes")):
        return w[:-2]
    if len(w) > 6 and w.endswith("ing"):
        return w[:-3]
    if len(w) > 5 and w.endswith("ed") and not w.endswith("eed"):
        return w[:-2] if not w.endswith("ied") else w[:-3] + "y"
    if len(w) > 3 and w.endswith("s") and not w.endswith(("ss", "us", "is")):
        return w[:-1]
    return w


def words(text):
    """Mots significatifs, en minuscules, sans accents, ramenés à leur racine. Tous les mots sont
    traités de la même façon, noms propres compris : certains médias écrivent leurs titres
    Avec Une Majuscule À Chaque Mot, et les mots doivent se comparer d'un média à l'autre."""
    out = []
    for raw in re.findall(r"[A-Za-zÀ-ÿ0-9][A-Za-zÀ-ÿ0-9'’\-]*", text or ""):
        raw = raw.replace("’", "'").split("'")[0].strip("-")  # Israel's -> Israel
        w = geo.strip_accents(raw.lower())
        if not TERM.fullmatch(w) or w in STOP or len(w) < 3 or w.isdigit():
            continue
        w = stem(w)
        if w not in STOP:
            out.append(w)
    return out


def excluded(title, url):
    """Rubrique ou sujet hors géopolitique (sport, culture, vidéos, tribunes, drame sans politique…).
    Ne dépend que du titre et de l'adresse : la règle s'applique aussi aux articles de l'archive."""
    try:
        path = urllib.parse.urlsplit(url).path
    except ValueError:
        path = ""
    return bool(EXCLUDE_URL.search(path) or EXCLUDE_TITLE.search(title) or SPORT.search(title) or CULTURE.search(title)
                or (MISHAP.search(title) and not GEO.search(title)))


def classify(title, summary, url):
    """None si l'article n'est pas géopolitique, sinon les pays et organisations cités."""
    if excluded(title, url):
        return None
    head = summary[:600]
    ct, cs = geo.countries(title), geo.countries(head)
    ot, os_ = geo.organisations(title), geo.organisations(head)
    if not (ct or cs or ot or os_):
        return None
    if not (GEO.search(title) or GEO.search(summary[:500])):
        return None
    return {"cs": [c for c, _ in cs.most_common(6)], "os": os_[:4]}


# --------------------------------------------------------------------------- lecture des flux
RSS1 = "{http://purl.org/rss/1.0/}"


def parse_feed(data):
    out = bn.parse_feed(data)
    if out:
        return out
    root = ET.fromstring(data)  # RSS 1.0 (RDF) : DTD déjà refusées par bn.parse_feed
    for item in root.iter(RSS1 + "item"):
        out.append((item.findtext(RSS1 + "title"), item.findtext(RSS1 + "link"),
                    item.findtext(bn.DC + "date"), item.findtext(RSS1 + "description")))
    return out


DATELINE = re.compile(r"^[A-Z][A-Za-z .,/'-]{2,40}\d{0,2} ?\((?:Yonhap|Reuters|AP|AFP|Kyodo)\) ?(?:--|—|–|-) ?")
SENTENCE_END = re.compile(r"(?<=[a-z0-9)]{3})[.!?][\"”’']?(?=\s+[A-Z“\"‘])")


def extract(summary, title):
    """Très court extrait du résumé du flux : la première phrase, coupée à EXTRACT_MAX caractères."""
    t = DATELINE.sub("", summary or "").strip()
    if t[:1] in "\"“‘'":  # une citation sans son auteur ne dit pas ce qui s'est passé
        return ""
    end = SENTENCE_END.search(t, 40)
    if end and end.end() <= EXTRACT_MAX:
        t = t[:end.end()]
    elif len(t) > EXTRACT_MAX:
        t = t[:EXTRACT_MAX - 1].rsplit(" ", 1)[0].rstrip(" ,;:-–—") + "…"
    # trop court, ou simple répétition du titre : aucun intérêt
    new = set(words(t)) - set(words(title))
    return t if len(t) >= 40 and len(new) >= 3 else ""


def items_from_feed(source, data, now):
    items = []
    for title, link, date, summary in parse_feed(data):
        title = bn.clean_text(title)
        url = bn.safe_url(link)
        d = parse_date(date)
        if not title or not url or not d or d > now + dt.timedelta(days=1) or d < now - dt.timedelta(days=KEEP_DAYS):
            continue
        summary = bn.clean_text(summary, 1200)
        tags = classify(title, summary, url)
        if not tags:
            continue
        home = DOMESTIC.get(source["id"])
        if home and not (set(geo.countries(title)) - {"US"}) and home not in tags["cs"]:
            tags["cs"] = [home] + tags["cs"][:5]
        # du résumé, on ne garde que des faits extraits (pays, organisations, mots-clés) et un court extrait
        tw = set(words(title))
        terms = []
        for w in words(summary[:600]):
            if w not in tw and w not in terms:
                terms.append(w)
        items.append({"id": hashlib.sha1(url.encode()).hexdigest()[:16], "title": title, "url": url,
                      "source": source["id"], "date": d.isoformat(timespec="seconds"), **tags, "ts": terms[:20],
                      "x": extract(summary, title)})
    return items




def valid_item(x):
    return (isinstance(x, dict) and isinstance(x.get("id"), str) and re.fullmatch(r"[0-9a-f]{16}", x["id"])
            and isinstance(x.get("title"), str) and 0 < len(x["title"]) <= 400 and bn.safe_url(x.get("url"))
            and x.get("source") in SOURCE_NAMES and parse_date(x.get("date"))
            and isinstance(x.get("cs"), list) and all(isinstance(c, str) and c in geo.COUNTRIES for c in x["cs"])
            and isinstance(x.get("os"), list) and all(isinstance(o, str) and o in geo.ORG_REGION for o in x["os"])
            and isinstance(x.get("ts"), list) and all(isinstance(t, str) and TERM.fullmatch(t) for t in x["ts"])
            # absent des articles archivés avant l'ajout des fiches
            and isinstance(x.get("x", ""), str) and len(x.get("x", "")) <= EXTRACT_MAX)


def merge(archive, fresh, now):
    by_id = {}
    for x in archive:
        if valid_item(x):
            by_id[x["id"]] = x
    for x in fresh:
        by_id[x["id"]] = x
    limit = now - dt.timedelta(days=KEEP_DAYS)
    kept = []
    for x in by_id.values():
        d = parse_date(x["date"])
        # les règles de tri s'appliquent aussi à l'archive : une règle ajoutée nettoie l'historique
        if d >= limit and not excluded(x["title"], x["url"]):
            kept.append(x)
    kept.sort(key=lambda x: x["date"], reverse=True)
    return kept[:8000]


# --------------------------------------------------------------------------- regroupement par fait
def title_countries(x):
    if "_ct" not in x:
        x["_ct"] = geo.countries(x["title"])
        x["_ot"] = geo.organisations(x["title"])
    return x["_ct"]


def features(x):
    """Mots pondérés d'un article : titre (2), mots-clés du résumé (1), pays et organisations."""
    f = Counter()
    for w in words(x["title"]):
        f[w] = 2.0
    for w in x.get("ts", []):
        f[w] = max(f[w], 1.0)
    for c in title_countries(x):
        f["#" + c] = 1.5
    for c in x.get("cs", []):
        f["#" + c] = max(f["#" + c], 0.75)
    for o in x["_ot"] + x.get("os", []):
        f["@" + o] = 1.0
    return f


def _norm(v):
    return math.sqrt(sum(a * a for a in v.values())) or 1.0


def _cos(a, na, b, nb):
    if len(a) > len(b):
        a, b, na, nb = b, a, nb, na
    return sum(v * b.get(k, 0.0) for k, v in a.items()) / (na * nb)


def cluster(items):
    """Regroupe les articles d'un même fait. Chaque article rejoint le fait le plus proche
    (similarité cosinus des mots pondérés par leur rareté dans la semaine) s'il dépasse SIM_JOIN
    et date de moins de LINK_DAYS jours ; sinon il ouvre un nouveau fait. Puis les faits très
    proches sont fusionnés (un même fait raconté avec d'autres mots selon les jours)."""
    items = sorted(items, key=lambda x: x["date"])
    n = len(items)
    feats = [features(x) for x in items]
    df = Counter()
    for f in feats:
        df.update(f.keys())
    idf = {t: math.log((1 + n) / (1 + c)) + 1 for t, c in df.items()}
    common = max(4, 0.2 * n)  # mots trop fréquents : ils ne servent pas à trouver des candidats
    vecs = []
    for f in feats:
        v = {t: w * idf[t] for t, w in f.items()}
        nv = _norm(v)
        vecs.append({t: w / nv for t, w in v.items()})
    dates = [parse_date(x["date"]) for x in items]

    groups = []   # {"members": [i…], "sum": {…}, "last": date}
    index = {}
    for i, v in enumerate(vecs):
        cands = set()
        for t in v:
            if df[t] <= common:
                cands.update(index.get(t, ()))
        best, best_sim = None, 0.0
        for g in cands:
            G = groups[g]
            if (dates[i] - G["last"]).total_seconds() > LINK_DAYS * 86400:
                continue
            s = _cos(v, 1.0, G["sum"], _norm(G["sum"]))
            if s > best_sim:
                best, best_sim = g, s
        if best is not None and best_sim >= SIM_JOIN:
            G = groups[best]
            G["members"].append(i)
            for t, w in v.items():
                G["sum"][t] = G["sum"].get(t, 0.0) + w
            G["last"] = max(G["last"], dates[i])
            g = best
        else:
            groups.append({"members": [i], "sum": dict(v), "first": dates[i], "last": dates[i]})
            g = len(groups) - 1
        for t in v:
            if df[t] <= common:
                index.setdefault(t, set()).add(g)

    # fusion des faits très proches (union-find), seulement entre faits qui partagent un mot rare
    parent = list(range(len(groups)))

    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a

    norms = [_norm(G["sum"]) for G in groups]
    seen = set()
    for t, gs in index.items():
        gs = sorted(gs)
        if len(gs) < 2 or len(gs) > 60:
            continue
        for a in range(len(gs)):
            for b in range(a + 1, len(gs)):
                p, q = gs[a], gs[b]
                if (p, q) in seen:
                    continue
                seen.add((p, q))
                A, B = groups[p], groups[q]
                gap = max((A["first"] - B["last"]).total_seconds(), (B["first"] - A["last"]).total_seconds())
                if gap > LINK_DAYS * 86400 or find(p) == find(q):
                    continue
                if _cos(A["sum"], norms[p], B["sum"], norms[q]) >= SIM_MERGE:
                    parent[find(p)] = find(q)
    merged = {}
    for g, G in enumerate(groups):
        merged.setdefault(find(g), []).extend(G["members"])
    groups = [sorted(ms) for ms in merged.values()]

    # Une même crise racontée plusieurs jours sous des angles différents (« navire américain au large
    # de Cuba », « Cuba ne se rendra pas ») : mêmes pays concernés et vocabulaire proche → un seul fait.
    facts = [describe([items[i] for i in ms], [vecs[i] for i in ms]) for ms in groups]
    sums = []
    for ms in groups:
        acc = {}
        for i in ms:
            for t, w in vecs[i].items():
                acc[t] = acc.get(t, 0.0) + w
        sums.append(acc)
    norms = [_norm(a) for a in sums]
    parent = list(range(len(groups)))
    by_set = {}
    for k, f in enumerate(facts):
        if f["countries"]:
            by_set.setdefault(frozenset(f["countries"]), []).append(k)
    for ks in by_set.values():
        for a in range(len(ks)):
            for b in range(a + 1, len(ks)):
                p, q = ks[a], ks[b]
                # même pays, mais un thème différent (une puce et une frappe) : deux faits
                if facts[p]["cat"] != facts[q]["cat"] and {facts[p]["cat"], facts[q]["cat"]} & kd.THEMES:
                    continue
                if find(p) != find(q) and _cos(sums[p], norms[p], sums[q], norms[q]) >= SIM_TOPIC:
                    parent[find(p)] = find(q)
    final = {}
    for k in range(len(groups)):
        final.setdefault(find(k), []).append(k)
    out = []
    for ks in final.values():
        if len(ks) == 1:
            out.append(facts[ks[0]])
        else:
            ms = sorted(i for k in ks for i in groups[k])
            out.append(describe([items[i] for i in ms], [vecs[i] for i in ms]))
    return out


def locate(weights, orgs):
    """Pays concernés, pays qui situent le fait, région."""
    involved = []
    if weights:
        top = weights.most_common(1)[0][1]
        involved = [c for c, w in weights.most_common() if w >= 0.3 * top][:4]
    # Les États-Unis agissent partout : quand un autre pays est concerné, c'est lui qui situe le fait
    # (navires américains au large de Cuba : Amérique latine ; trêve commerciale avec la Chine : Asie).
    core = [c for c in involved if c != "US"] or involved
    region = geo.WORLD
    if core:
        by_region = Counter()
        for c in core:
            by_region[geo.COUNTRIES[c]] += weights[c]
        ranked = by_region.most_common()
        region = ranked[0][0]
        if len(ranked) > 1 and ranked[1][1] >= 0.8 * ranked[0][1]:
            region = geo.WORLD
    elif orgs:
        region = geo.ORG_REGION[orgs.most_common(1)[0][0]]
    return involved, core, region


def describe(members, vecs):
    """Un fait : sources distinctes, dates, pays concernés, région, titre affiché."""
    total = {}
    for v in vecs:
        for t, w in v.items():
            total[t] = total.get(t, 0.0) + w
    nt = _norm(total)
    sources, seen = [], set()
    for m in sorted(members, key=lambda x: (PRIORITY.get(x["source"], 99), x["date"])):
        name = SOURCE_NAMES[m["source"]]
        if name not in seen:
            seen.add(name)
            sources.append(m)
    weights, orgs = Counter(), Counter()
    for m in members:
        for c, k in title_countries(m).items():
            weights[c] += 2 * min(k, 2)
        for c in m.get("cs", []):
            weights[c] += 1
        for o in m["_ot"] + m.get("os", []):
            orgs[o] += 1
    involved, core, region = locate(weights, orgs)

    def lead_score(pair):
        m, v = pair
        s = _cos(v, 1.0, total, nt)
        if LIVE.search(m["title"]) or LIVE.search(m["url"]):
            s -= 0.5
        if SOFT_LEAD.search(m["title"]):
            s -= 0.2
        if len(m["title"]) > 140:
            s -= 0.1
        return (s, -PRIORITY.get(m["source"], 99))

    lead = max(zip(members, vecs), key=lead_score)[0]
    kind = kd.kind_of(members)
    return {
        "kind": kind,
        "cat": kd.CATEGORY[kind],
        "lead": lead,
        "members": sorted(members, key=lambda x: x["date"]),
        "sources": sources,
        "countries": involved,
        "primary": core[0] if core else None,
        "region": region,
        "orgs": [o for o, _ in orgs.most_common(3)],
        "first": min(m["date"] for m in members),
        "date": max(m["date"] for m in members),
        "geo_title": any(GEO.search(m["title"]) for m in members),
    }


def rank_key(c):
    if "score" in c:   # faits du mois et de l'année (periods.py)
        return (c["score"], 0, c["date"])
    return (len(c["sources"]), len(c["members"]), c["date"])


def select(facts, limit=MAX_FACTS, relax=False):
    """Au plus `limit` faits : d'abord le plus repris de chaque région (pour couvrir tous les
    continents), puis de quoi remplir chaque catégorie, puis les plus repris, sans dépasser les
    plafonds par région, par pays et par catégorie (relax : le plafond par catégorie cède s'il
    empêche d'atteindre `limit`)."""
    ranked = sorted(facts, key=rank_key, reverse=True)
    chosen, per_region, per_country, per_cat = [], Counter(), Counter(), Counter()

    def fits(c):
        cap = MAX_PER_REGION.get(c["region"], DEFAULT_PER_REGION)
        return (per_region[c["region"]] < cap and (c["primary"] is None or per_country[c["primary"]] < MAX_PER_COUNTRY)
                and per_cat[c["cat"]] < MAX_PER_CATEGORY.get(c["cat"], DEFAULT_PER_CATEGORY))

    def take(c):
        chosen.append(c)
        per_region[c["region"]] += 1
        per_cat[c["cat"]] += 1
        if c["primary"]:
            per_country[c["primary"]] += 1

    def multi(c):
        return c["solid"] if "solid" in c else len(c["sources"]) >= 2

    def solid(c):
        # un seul média suffit pour représenter une région ou une catégorie, si le titre parle
        # bien de géopolitique ou si le fait oppose ou relie plusieurs pays
        return multi(c) or c["geo_title"]

    for region in geo.REGIONS:
        for c in ranked:
            if len(chosen) < limit and c["region"] == region and solid(c):
                take(c)
                break
    for cat in kd.CATEGORIES[:-1]:
        # les plafonds par région et par pays cèdent si rien d'autre ne remplit la catégorie
        for strict in (True, False):
            for c in ranked:
                if per_cat[cat] >= MIN_PER_CATEGORY or len(chosen) >= limit:
                    break
                if (c["cat"] == cat and c not in chosen and (solid(c) or len(c["countries"]) >= 2)
                        and (fits(c) or not strict)):
                    take(c)
    for c in ranked:
        if len(chosen) >= limit:
            break
        if c in chosen or not multi(c) or not fits(c):
            continue
        take(c)
    for c in ranked if relax else ():
        if len(chosen) >= limit:
            break
        if (c not in chosen and multi(c) and per_region[c["region"]] < MAX_PER_REGION.get(c["region"], DEFAULT_PER_REGION)
                and (c["primary"] is None or per_country[c["primary"]] < MAX_PER_COUNTRY)
                and per_cat[c["cat"]] < DEFAULT_PER_REGION + 2):
            take(c)
    return sorted(chosen, key=rank_key, reverse=True)


# --------------------------------------------------------------------------- page
REGION_NAMES = {
    "eu": ("Europe", "Europe", "Europa", "Europa", "Europa", "Европа"),
    "mena": ("Moyen-Orient et Afrique du Nord", "Middle East and North Africa", "Oriente Medio y Norte de África",
             "Médio Oriente e Norte de África", "Naher Osten und Nordafrika", "Ближний Восток и Северная Африка"),
    "af": ("Afrique subsaharienne", "Sub-Saharan Africa", "África subsahariana", "África Subsariana",
           "Subsahara-Afrika", "Африка южнее Сахары"),
    "as": ("Asie", "Asia", "Asia", "Ásia", "Asien", "Азия"),
    "na": ("Amérique du Nord", "North America", "América del Norte", "América do Norte", "Nordamerika", "Северная Америка"),
    "la": ("Amérique latine et Caraïbes", "Latin America and the Caribbean", "América Latina y el Caribe",
           "América Latina e Caraíbas", "Lateinamerika und Karibik", "Латинская Америка и Карибы"),
    "oc": ("Océanie", "Oceania", "Oceanía", "Oceânia", "Ozeanien", "Океания"),
    "world": ("Monde", "World", "Mundo", "Mundo", "Welt", "Мир"),
}
# étiquette courte, dans chaque ligne
REGION_SHORT = dict(REGION_NAMES, **{
    "mena": ("Moyen-Orient", "Middle East", "Oriente Medio", "Médio Oriente", "Nahost", "Ближний Восток"),
    "af": ("Afrique", "Africa", "África", "África", "Afrika", "Африка"),
    "la": ("Amérique latine", "Latin America", "América Latina", "América Latina", "Lateinamerika", "Латинская Америка"),
})
_NAMES = None


def country_name(cc):
    global _NAMES
    if _NAMES is None:
        try:
            _NAMES = json.loads((HERE / "country_names.json").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            _NAMES = {}
    n = _NAMES.get(cc) or {}
    return LD({x: e(n.get(x) or n.get("en") or cc) for x in LANGS})


def flag(cc, root):
    f = cc.lower()
    if not re.fullmatch(r"[a-z]{2}", f) or not (root / "flags" / "4x3" / f"{f}.svg").exists():
        return ""
    return f'<img class="geo-flag" src="/flags/4x3/{f}.svg" alt="" width="20" height="15" loading="lazy" decoding="async">'


def short_day(iso):
    d = parse_date(iso)
    return d.astimezone(bn.PARIS).strftime("%d/%m") if d else ""


def span_days(c):
    a, b = short_day(c["first"]), short_day(c["date"])
    return a if a == b else f"{a} → {b}"


def n_media(n):
    s = "s" if n > 1 else ""
    return LD({"fr": f"{n} média{s}", "en": f"{n} outlet{s}", "es": f"{n} medio{s}", "pt": f"{n} meio{s}",
               "de": f"{n} Medi{'en' if n > 1 else 'um'}", "ru": f"{n} СМИ"})


def render_fact(c, root):
    lead = c["lead"]
    region = c["region"]
    places = "".join(f'<span class="geo-country">{flag(cc, root)}{country_name(cc)}</span>' for cc in c["countries"])
    srcs = " · ".join(bn.link(s["url"], SOURCE_NAMES[s["source"]]) for s in c["sources"])
    title_html = (f'<a class="news-open" href="#{fiche_id(c)}" aria-haspopup="dialog">'
                  f'<span class="news-title geo-title">{e(lead["title"])}</span>'
                  f'<span class="news-cta" aria-hidden="true">{bn.L("fiche", "details")} ›</span></a>')
    return (f'<li class="news-row geo-row geo-row--{region}" data-region="{region}">'
            f'<span class="geo-row__head"><span class="news-date">{span_days(c)}</span> '
            f'<span class="news-kind">{L5(*REGION_SHORT[region])}</span> '
            f'<span class="geo-countries">{places}</span></span>'
            f'{title_html}'
            f'<span class="news-meta"><span class="news-count">{n_media(len(c["sources"]))}</span> {srcs}</span></li>')


def fiche_id(c):
    return "f-" + re.sub(r"[^0-9a-f]", "", c["lead"]["id"])[:16]


ORG_NAMES = {
    "UN": ("ONU", "UN", "ONU", "ONU", "UNO", "ООН"), "NATO": ("OTAN", "NATO", "OTAN", "NATO", "NATO", "НАТО"),
    "EU": ("Union européenne", "European Union", "Unión Europea", "União Europeia", "Europäische Union", "Евросоюз"),
    "AU": ("Organisations africaines", "African organisations", "Organizaciones africanas", "Organizações africanas",
           "Afrikanische Organisationen", "Африканские организации"),
    "ASEAN": ("ASEAN",) * 5 + ("АСЕАН",),
    "ARAB": ("Organisations arabes", "Arab organisations", "Organizaciones árabes", "Organizações árabes",
             "Arabische Organisationen", "Арабские организации"),
    "G7": ("G7, G20, BRICS ou OPEP", "G7, G20, BRICS or OPEC", "G7, G20, BRICS u OPEP", "G7, G20, BRICS ou OPEP",
           "G7, G20, BRICS oder OPEC", "G7, G20, БРИКС или ОПЕК"),
    "WTO": ("OMC, FMI ou Banque mondiale", "WTO, IMF or World Bank", "OMC, FMI o Banco Mundial", "OMC, FMI ou Banco Mundial",
            "WTO, IWF oder Weltbank", "ВТО, МВФ или Всемирный банк"),
    "ICC": ("Justice internationale", "International courts", "Justicia internacional", "Justiça internacional",
            "Internationale Gerichte", "Международные суды"),
    "IAEA": ("AIEA", "IAEA", "OIEA", "AIEA", "IAEO", "МАГАТЭ"),
    "COP": ("Conférence climat (COP)", "Climate conference (COP)", "Conferencia del clima (COP)", "Conferência do clima (COP)",
            "Klimakonferenz (COP)", "Климатическая конференция (COP)"),
    "LATAM": ("Organisations latino-américaines", "Latin American organisations", "Organizaciones latinoamericanas",
              "Organizações latino-americanas", "Lateinamerikanische Organisationen", "Латиноамериканские организации"),
    "PIF": ("Forum des îles du Pacifique", "Pacific Islands Forum", "Foro de las Islas del Pacífico",
            "Fórum das Ilhas do Pacífico", "Pazifik-Insel-Forum", "Форум тихоокеанских островов"),
}
DEAD = ("Morts", "Killed", "Muertos", "Mortos", "Tote", "Погибшие")
HURT = ("Blessés", "Injured", "Heridos", "Feridos", "Verletzte", "Раненые")


def pick_extracts(c, limit=4):
    """Un extrait par média, sans répéter la même chose : l'article affiché d'abord, puis ceux qui
    apportent des mots nouveaux."""
    order = [c["lead"]] + [m for m in c["sources"] + c["members"][::-1] if m is not c["lead"]]
    out, used, known = [], set(), set()
    for m in order:
        name, text = SOURCE_NAMES[m["source"]], m.get("x", "")
        w = set(words(text))
        if not text or name in used or (known and len(w - known) < 0.4 * len(w)):
            continue
        out.append(m)
        used.add(name)
        known |= w
        if len(out) == limit:
            break
    return out


def figure_lines(fig):
    """« 56 (BBC News, DW) · 53 (NPR) » : les valeurs les plus citées, chacune avec ses médias."""
    top = sorted(fig.items(), key=lambda kv: (-len(kv[1]), -kv[0]))[:3]
    return " · ".join(f'<strong>{n}</strong> <span class="fiche__src">({e(", ".join(who[:4]))})</span>' for n, who in top)


def render_fiche(c, root):
    fid, region, kind = fiche_id(c), c["region"], c["kind"]
    label = L5(*kd.LABEL[kind])
    names = [SOURCE_NAMES[m["source"]] for m in c["sources"]]
    n = len(names)

    def row(lab, value):
        return f"<dt>{L5(*lab)}</dt><dd>{value}</dd>"

    cat = L5(*kd.CATEGORY_LABEL[c["cat"]])
    facts = [row(("Catégorie", "Category", "Categoría", "Categoria", "Kategorie", "Категория"),
                 cat if kd.CATEGORY_LABEL[c["cat"]] == kd.LABEL[kind] else f"{cat} · {label}"),
             row(("Période", "Period", "Período", "Período", "Zeitraum", "Период"), e(span_days(c)))]
    if c["countries"]:
        facts.append(row(("Pays concernés", "Countries involved", "Países implicados", "Países envolvidos",
                          "Beteiligte Länder", "Страны"),
                         '<span class="geo-countries">' + "".join(
                             f'<span class="geo-country">{flag(cc, root)}{country_name(cc)}</span>' for cc in c["countries"])
                         + "</span>"))
    if c["orgs"]:
        facts.append(row(("Organisations citées", "Organisations mentioned", "Organizaciones citadas",
                          "Organizações citadas", "Genannte Organisationen", "Организации"),
                         " · ".join(L5(*ORG_NAMES[o]) for o in c["orgs"])))
    fig = kd.figures(c["members"], SOURCE_NAMES, kind)
    for key, lab in (("dead", DEAD), ("hurt", HURT)):
        if fig[key]:
            facts.append(row(tuple(f"{a} ({b})" for a, b in zip(lab, (
                "chiffres cités", "figures quoted", "cifras citadas", "números citados", "genannte Zahlen", "по данным СМИ"))),
                figure_lines(fig[key])))
    if len(fig["dead"]) > 1 or len(fig["hurt"]) > 1:
        facts[-1] = facts[-1].replace("</dd>", '<span class="fiche__quote">' + L5(
            "Ces chiffres peuvent viser des groupes, des lieux ou des moments différents.",
            "These figures may refer to different groups, places or times.",
            "Estas cifras pueden referirse a grupos, lugares o momentos distintos.",
            "Estes números podem referir-se a grupos, locais ou momentos diferentes.",
            "Diese Zahlen können sich auf verschiedene Gruppen, Orte oder Zeitpunkte beziehen.",
            "Эти цифры могут относиться к разным группам, местам или моментам.") + "</span></dd>")
    facts.append(row(("Médias", "Outlets", "Medios", "Meios", "Medien", "СМИ"),
                     f'<span class="news-count">{n}</span> {e(", ".join(names))}'))

    def block(title, inner, cls=""):
        return f'<section class="fiche__block {cls}"><h4>{L5(*title)}</h4>{inner}</section>'

    body = ""
    quotes = pick_extracts(c)
    if quotes:
        lis = "".join(f'<li><q class="geo-quote">{e(m["x"])}</q> <span class="fiche__src">— '
                      f'{bn.link(m["url"], SOURCE_NAMES[m["source"]])}, {short_day(m["date"])}</span></li>' for m in quotes)
        note = L5("Courts extraits des médias, dans leur langue (anglais).", "Short extracts from the outlets.",
                  "Breves extractos de los medios, en su idioma (inglés).", "Breves excertos dos meios, na sua língua (inglês).",
                  "Kurze Auszüge aus den Medien, in ihrer Sprache (Englisch).", "Короткие цитаты из СМИ на языке оригинала (английском).")
        body += block(("Ce qui s'est passé", "What happened", "Qué ha pasado", "O que aconteceu", "Was passiert ist", "Что произошло"),
                      f'<p class="fiche__note">{note}</p><ul class="fiche__articles">{lis}</ul>')
    body += block(("Les faits", "The facts", "Los hechos", "Os factos", "Die Fakten", "Факты"),
                  f'<dl class="fiche__facts">{"".join(facts)}</dl>')

    shown = c["members"] if len(c["members"]) <= 14 else c["members"][:4] + c["members"][-10:]
    lis = "".join(f'<li><span class="news-date">{e(parse_date(m["date"]).astimezone(bn.PARIS).strftime("%d/%m %H:%M"))}</span> '
                  f'{bn.link(m["url"], m["title"])} <span class="fiche__src">{e(SOURCE_NAMES[m["source"]])}</span></li>' for m in shown)
    body += block(("Au fil des articles", "As it was reported", "Cronología de los artículos", "Cronologia dos artigos",
                   "Chronologie der Artikel", "Хронология публикаций"), f'<ul class="fiche__articles">{lis}</ul>')

    # résumé à réexpliquer : rédigé dans chaque langue à partir des seuls faits extraits
    a, b, same = bn.long_day(c["first"]), bn.long_day(c["date"]), short_day(c["first"]) == short_day(c["date"])
    country_name("FR")  # charge _NAMES
    texts = {}
    for i, x in enumerate(LANGS):
        src = bn.join_list([e(y) for y in names[:5]], x) + (" …" if n > 5 else "")
        where = ", ".join(e((_NAMES.get(cc) or {}).get(x, cc)) for cc in c["countries"])
        when = a[x] if same else f"{a[x]} – {b[x]}"
        t = f"{when} · {e(kd.LABEL[kind][i])}" + (f" · {where}" if where else "") + ". "
        t += {"fr": f"{n} média{'s en parlent' if n > 1 else ' en parle'} ({src}).",
              "en": f"Covered by {n} outlet{'s' if n > 1 else ''} ({src}).",
              "es": f"Lo cubre{'n' if n > 1 else ''} {n} medio{'s' if n > 1 else ''} ({src}).",
              "pt": f"Coberto por {n} meio{'s' if n > 1 else ''} ({src}).",
              "de": f"{n} {'Medien berichten' if n > 1 else 'Medium berichtet'} darüber ({src}).",
              "ru": f"Об этом пишут СМИ: {n} ({src})."}[x]
        for key, lab in (("dead", DEAD), ("hurt", HURT)):
            if fig[key]:
                best = min(fig[key], key=lambda v: (-len(fig[key][v]), -v))
                t += f" {lab[i]}{' ' if x == 'fr' else ''}: {best}" + {
                    "fr": " (chiffre le plus cité).", "en": " (most quoted figure).", "es": " (cifra más citada).",
                    "pt": " (número mais citado).", "de": " (meistgenannte Zahl).", "ru": " (самая частая цифра)."}[x]
        texts[x] = t + " " + e(kd.DEFINITION[kind][i])
    body += block(("Clés de lecture", "How to read it", "Claves de lectura", "Chaves de leitura", "Zur Einordnung", "Как это читать"),
                  '<ul class="fiche__protect">' + "".join(f"<li>{L5(*w)}</li>" for w in kd.WATCH[kind]) + "</ul>")
    body += block(("En 30 secondes", "In 30 seconds", "En 30 segundos", "Em 30 segundos", "In 30 Sekunden", "За 30 секунд"),
                  f'<div class="fiche__term"><div class="fiche__termbar"><span class="fiche__prompt" aria-hidden="true">$ explain --30s</span>'
                  f'<button class="fiche__copy" type="button">{bn.L("copier", "copy")}</button></div>'
                  f'<p class="fiche__pitch">{LD(texts)}<span class="fiche__caret" aria-hidden="true"></span></p></div>', "fiche__block--pitch")
    legal = L5("Fiche générée automatiquement à partir des titres et résumés des médias ; les clés de lecture sont générales et ne décrivent pas ce fait en particulier. Les chiffres peuvent avoir changé : vérifie auprès des sources.",
               "Automatically generated from the outlets' headlines and summaries; the reading tips are general and do not describe this event in particular. Figures may have changed: check the sources.",
               "Ficha generada automáticamente a partir de titulares y resúmenes de los medios; las claves de lectura son generales y no describen este hecho en particular. Las cifras pueden haber cambiado: verifica en las fuentes.",
               "Ficha gerada automaticamente a partir dos títulos e resumos dos meios; as chaves de leitura são gerais e não descrevem este facto em particular. Os números podem ter mudado: verifica nas fontes.",
               "Automatisch aus Überschriften und Zusammenfassungen der Medien erstellt; die Hinweise zur Einordnung sind allgemein und beschreiben nicht dieses Ereignis. Zahlen können sich geändert haben: Prüfe die Quellen.",
               "Карточка создана автоматически по заголовкам и аннотациям СМИ; пояснения общие и не описывают именно это событие. Цифры могли измениться: проверяй источники.")
    return f"""<section class="fiche geo-row--{region}" id="{fid}" role="dialog" aria-modal="true" aria-labelledby="{fid}-t">
<a class="fiche__backdrop" href="#_" data-fiche-close tabindex="-1" aria-hidden="true"></a>
<div class="fiche__panel" tabindex="-1">
<div class="fiche__bar"><a class="fiche__close" href="#_" data-fiche-close>{bn.L("Fermer", "Close")} <span aria-hidden="true">✕</span></a></div>
<header class="fiche__head">
<p class="fiche__kicker"><span class="fiche__type"><span class="fiche__dot" aria-hidden="true"></span>{label}</span> <span class="fiche__meta">{span_days(c)} · {n_media(n)}</span></p>
<h3 class="fiche__title" id="{fid}-t">{e(c["lead"]["title"])}</h3>
<p class="fiche__def">{L5(*kd.DEFINITION[kind])}</p>
</header>
{body}
<p class="fiche__legal">{legal}</p>
</div>
</section>"""


def render_fiches(facts, root, longer=()):
    return ('<div class="news-fiches">' + "\n".join([render_fiche(c, root) for c in facts]
                                                    + [render_period_fiche(c, root) for c in longer]) + "</div>")


ALL = ("Tout", "All", "Todo", "Tudo", "Alle", "Все")


def render_filter(facts, others=()):
    """Deux rangées de boutons, catégories puis régions ; js/geo.js combine les deux choix."""
    def chips(group, title, keys, names, field, cls):
        counts = Counter(c[field] for c in facts)
        ever = {c[field] for c in [*facts, *others]}   # js/geo.js recompte à chaque changement de période
        out = [f'<button type="button" class="news-chip" data-geo-{group}="all" aria-pressed="true">{L5(*ALL)} '
               f'<span class="geo-chip__n">{len(facts)}</span></button>']
        for k in keys:
            if k in ever or (group == "cat" and k != "politics"):
                out.append(f'<button type="button" class="news-chip {cls}{k}" data-geo-{group}="{k}" aria-pressed="false">'
                           f'{L5(*names[k])} <span class="geo-chip__n">{counts[k]}</span></button>')
        return (f'<div class="geo-filter" role="group" aria-labelledby="geo-{group}-label">'
                f'<span class="geo-filter__label" id="geo-{group}-label">{L5(*title)}</span>{"".join(out)}</div>')

    return (chips("cat", ("Catégorie", "Category", "Categoría", "Categoria", "Kategorie", "Категория"),
                  kd.CATEGORIES, kd.CATEGORY_LABEL, "cat", "geo-cat--")
            + chips("region", ("Région", "Region", "Región", "Região", "Region", "Регион"),
                    geo.REGIONS + (geo.WORLD,), REGION_NAMES, "region", "geo-row--"))


def render_categories(facts, root, row=None, prefix=""):
    """Les faits rangés par catégorie ; dans chacune, du plus repris au moins repris."""
    out = []
    for cat in kd.CATEGORIES:
        rows = [c for c in facts if c["cat"] == cat]
        if not rows and cat == "politics":
            continue
        inner = (f'<ol class="news-list geo-list">{"".join((row or render_fact)(c, root) for c in rows)}</ol>' if rows else
                 '<p class="news-empty">' + L5(
                     "Aucun fait marquant dans cette catégorie sur cette période.", "No major event in this category over this period.",
                     "Ningún hecho destacado en esta categoría en este periodo.", "Nenhum facto marcante nesta categoria neste período.",
                     "Kein wichtiges Ereignis in dieser Kategorie in diesem Zeitraum.", "За этот период в этой категории нет важных событий.") + "</p>")
        out.append(f'<section class="geo-cat geo-cat--{cat}" data-cat="{cat}" id="{prefix}{cat}">'
                   f'<h4 class="geo-cat__title">{L5(*kd.CATEGORY_LABEL[cat])}</h4>{inner}</section>')
    none = L5("Aucun fait pour ces deux filtres.", "No event matches both filters.", "Ningún hecho para estos dos filtros.",
              "Nenhum facto para estes dois filtros.", "Kein Ereignis für diese beiden Filter.", "Нет событий для этих двух фильтров.")
    return "".join(out) + f'<p class="news-empty geo-none" role="status" hidden>{none}</p>'


# --------------------------------------------------------------------------- mois et année (periods.py)
PERIOD_NAMES = {
    "week": ("Semaine", "Week", "Semana", "Semana", "Woche", "Неделя"),
    "month": ("Mois", "Month", "Mes", "Mês", "Monat", "Месяц"),
    "year": ("Année", "Year", "Año", "Ano", "Jahr", "Год"),
}
PERIOD_TITLES = {
    "week": ("Les faits de la semaine", "This week's events", "Los hechos de la semana", "Os factos da semana",
             "Die Ereignisse der Woche", "События недели"),
    "month": ("Les faits du mois", "This month's events", "Los hechos del mes", "Os factos do mês",
              "Die Ereignisse des Monats", "События месяца"),
    "year": ("Les faits de l'année", "This year's events", "Los hechos del año", "Os factos do ano",
             "Die Ereignisse des Jahres", "События года"),
}
PERIOD_IDS = {"week": "semaine", "month": "mois", "year": "annee"}
PERIOD_NOTES = {
    "month": ("Les 30 derniers jours, d'après Wikipédia : les sujets restés le plus longtemps dans l'actualité et les plus sourcés. Un fait peut avoir commencé plus tôt ; sa fiche montre ce qui s'est passé pendant le mois.",
              "The last 30 days, based on Wikipedia: the topics that stayed in the news longest with the most sources. An event may have started earlier; its sheet shows what happened during the month.",
              "Los últimos 30 días, según Wikipedia: los temas que más tiempo estuvieron en la actualidad y con más fuentes. Un hecho puede haber empezado antes; su ficha muestra lo ocurrido durante el mes.",
              "Os últimos 30 dias, segundo a Wikipédia: os temas que ficaram mais tempo na atualidade e com mais fontes. Um facto pode ter começado antes; a ficha mostra o que aconteceu durante o mês.",
              "Die letzten 30 Tage laut Wikipedia: die Themen, die am längsten und mit den meisten Quellen in den Nachrichten waren. Ein Ereignis kann früher begonnen haben; der Steckbrief zeigt, was im Monat geschah.",
              "Последние 30 дней по данным Википедии: темы, которые дольше всего были в новостях и имеют больше всего источников. Событие могло начаться раньше; в карточке показано, что произошло за месяц."),
    "year": ("Les 12 derniers mois, d'après Wikipédia : les faits les plus importants selon leur durée dans l'actualité et le nombre de langues où ils ont un article.",
             "The last 12 months, based on Wikipedia: the most important events by time in the news and by how many languages have an article on them.",
             "Los últimos 12 meses, según Wikipedia: los hechos más importantes por su duración en la actualidad y el número de idiomas con un artículo.",
             "Os últimos 12 meses, segundo a Wikipédia: os factos mais importantes pela duração na atualidade e pelo número de línguas com um artigo.",
             "Die letzten 12 Monate laut Wikipedia: die wichtigsten Ereignisse nach Dauer in den Nachrichten und Anzahl der Sprachen mit einem Artikel.",
             "Последние 12 месяцев по данным Википедии: самые важные события по длительности в новостях и числу языков, на которых есть статья."),
}


def period_title(c, x):
    t = c["title"].get(x) or c["title"]["en"]
    return t if len(t) <= 170 else t[:169].rsplit(" ", 1)[0] + "…"


def period_span(c):
    """Dates du premier et du dernier événement de la période : 28/02 → 24/12/2026."""
    a, b = (parse_date(c[k]).astimezone(bn.PARIS) for k in ("first", "date"))
    if a.date() == b.date():
        return b.strftime("%d/%m/%Y")
    return a.strftime("%d/%m" if a.year == b.year else "%d/%m/%Y") + " → " + b.strftime("%d/%m/%Y")


def n_days(n):
    s = "s" if n > 1 else ""
    return LD({"fr": f"{n} jour{s} dans l'actualité", "en": f"{n} day{s} in the news", "es": f"{n} día{s} en la actualidad",
               "pt": f"{n} dia{s} na atualidade", "de": f"{n} Tag{'e' if n > 1 else ''} in den Nachrichten",
               "ru": f"дней в новостях: {n}"})


def wiki_link(c, x, text):
    host = x if x in c["wiki"] else "en"
    t = c["wiki"].get(host)
    if not t:
        return e(text)
    return bn.link(f"https://{host}.wikipedia.org/wiki/" + urllib.parse.quote(t.replace(" ", "_"), safe="()_,:–"), text)


def render_period_fact(c, root):
    region = c["region"]
    places = "".join(f'<span class="geo-country">{flag(cc, root)}{country_name(cc)}</span>' for cc in c["countries"])
    # sous le titre : la première phrase de l'article, sinon le dernier événement
    last = c["events"][-1]["t"] if c["events"] else ""

    def lead(x):
        t = c["intro"].get(x) or ("" if c["title"].get(x, c["title"]["en"]) == last else last)
        return periods.cut(t, 210)

    subs = {x: e(lead(x)) for x in LANGS}
    sub = f'<span class="geo-sub">{LD(subs)}</span>' if any(subs.values()) else ""
    return (f'<li class="news-row geo-row geo-row--{region}" data-region="{region}">'
            f'<span class="geo-row__head"><span class="news-date">{period_span(c)}</span> '
            f'<span class="news-kind">{L5(*REGION_SHORT[region])}</span> <span class="geo-countries">{places}</span></span>'
            f'<a class="news-open" href="#{e(c["id"])}" aria-haspopup="dialog"><span class="news-title geo-title">'
            f'{LD({x: e(period_title(c, x)) for x in LANGS})}</span>'
            f'<span class="news-cta" aria-hidden="true">{bn.L("fiche", "details")} ›</span></a>{sub}'
            f'<span class="news-meta"><span class="news-count">{n_days(c["days"])}</span>'
            + (f' {n_media(c["n_outlets"])}' if c["n_outlets"] else "") + "</span></li>")


def render_period_fiche(c, root):
    fid, kind, region = e(c["id"]), c["kind"], c["region"]
    label, cat = L5(*kd.LABEL[kind]), L5(*kd.CATEGORY_LABEL[c["cat"]])

    def row(lab, value):
        return f"<dt>{L5(*lab)}</dt><dd>{value}</dd>"

    def block(title, inner, cls=""):
        return f'<section class="fiche__block {cls}"><h4>{L5(*title)}</h4>{inner}</section>'

    body = ""
    fallback = c["intro"].get("en") or (c["events"][-1]["t"] if c["events"] else "")
    if fallback:
        cells = {}
        for i, x in enumerate(LANGS):
            src = wiki_link(c, x if x in c["intro"] else "en", "Wikipedia" if x in ("en", "es", "de") else ("Википедия" if x == "ru" else "Wikipédia"))
            only_en = "" if x in c["intro"] or x == "en" else ("", "", " (en inglés)", " (em inglês)", " (auf Englisch)", " (на английском)")[i] or " (en anglais)"
            cells[x] = f'{e(c["intro"].get(x) or fallback)} <span class="fiche__src">— {src}{only_en}, CC BY-SA 4.0</span>'
        body += block(("De quoi s'agit-il", "What it is", "De qué se trata", "Do que se trata", "Worum es geht", "О чём речь"),
                      f'<p class="geo-intro">{LD(cells)}</p>')
    facts = [row(("Catégorie", "Category", "Categoría", "Categoria", "Kategorie", "Категория"),
                 cat if kd.CATEGORY_LABEL[c["cat"]] == kd.LABEL[kind] else f"{cat} · {label}"),
             row(("Dans la période", "Within the period", "En el periodo", "No período", "Im Zeitraum", "За период"),
                 f'{period_span(c)} · {n_days(c["days"])}')]
    if c["countries"]:
        facts.append(row(("Pays concernés", "Countries involved", "Países implicados", "Países envolvidos", "Beteiligte Länder", "Страны"),
                         '<span class="geo-countries">' + "".join(
                             f'<span class="geo-country">{flag(cc, root)}{country_name(cc)}</span>' for cc in c["countries"]) + "</span>"))
    if c["orgs"]:
        facts.append(row(("Organisations citées", "Organisations mentioned", "Organizaciones citadas", "Organizações citadas",
                          "Genannte Organisationen", "Организации"), " · ".join(L5(*ORG_NAMES[o]) for o in c["orgs"])))
    if c["outlets"]:
        more = c["n_outlets"] - len(c["outlets"])
        facts.append(row(("Médias cités", "Outlets cited", "Medios citados", "Meios citados", "Zitierte Medien", "СМИ"),
                         f'<span class="news-count">{c["n_outlets"]}</span> {e(", ".join(c["outlets"]))}' + (" …" if more > 0 else "")))
    body += block(("Les faits", "The facts", "Los hechos", "Os factos", "Die Fakten", "Факты"),
                  f'<dl class="fiche__facts">{"".join(facts)}</dl>')
    lis = ""
    for ev in c["events"]:
        d = parse_date(ev["d"])
        srcs = ", ".join(bn.link(u, n) for n, u in ev["s"])
        lis += (f'<li><span class="news-date">{d.strftime("%d/%m/%Y")}</span> {e(ev["t"])}'
                + (f' <span class="fiche__src">({srcs})</span>' if srcs else "") + "</li>")
    note = L5("Moments clés relevés par Wikipédia, en anglais, avec leurs sources de presse.", "Key moments recorded by Wikipedia, with their press sources.",
              "Momentos clave recogidos por Wikipedia, en inglés, con sus fuentes de prensa.", "Momentos-chave registados pela Wikipédia, em inglês, com as fontes de imprensa.",
              "Wichtige Momente laut Wikipedia, auf Englisch, mit Pressequellen.", "Ключевые моменты по данным Википедии, на английском, со ссылками на прессу.")
    body += block(("Ce qui s'est passé", "What happened", "Qué ha pasado", "O que aconteceu", "Was passiert ist", "Что произошло"),
                  f'<p class="fiche__note">{note}</p><ul class="fiche__articles">{lis}</ul>')
    body += block(("Clés de lecture", "How to read it", "Claves de lectura", "Chaves de leitura", "Zur Einordnung", "Как это читать"),
                  '<ul class="fiche__protect">' + "".join(f"<li>{L5(*w)}</li>" for w in kd.WATCH[kind]) + "</ul>")
    country_name("FR")
    texts = {}
    for i, x in enumerate(LANGS):
        where = ", ".join(e((_NAMES.get(cc) or {}).get(x, cc)) for cc in c["countries"])
        t = f"{e(period_title(c, x))} · {e(kd.CATEGORY_LABEL[c['cat']][i])}" + (f" · {where}" if where else "") + ". "
        texts[x] = t + e(c["intro"].get(x) or kd.DEFINITION[kind][i])
    body += block(("En 30 secondes", "In 30 seconds", "En 30 segundos", "Em 30 segundos", "In 30 Sekunden", "За 30 секунд"),
                  f'<div class="fiche__term"><div class="fiche__termbar"><span class="fiche__prompt" aria-hidden="true">$ explain --30s</span>'
                  f'<button class="fiche__copy" type="button">{bn.L("copier", "copy")}</button></div>'
                  f'<p class="fiche__pitch">{LD(texts)}<span class="fiche__caret" aria-hidden="true"></span></p></div>', "fiche__block--pitch")
    legal = L5("Fiche générée automatiquement. Textes : contributeurs de Wikipédia, licence CC BY-SA 4.0, raccourcis. Wikipédia est modifiable par tous et peut contenir des erreurs : vérifie auprès des sources de presse. Les clés de lecture sont générales.",
               "Automatically generated. Text: Wikipedia contributors, CC BY-SA 4.0 licence, shortened. Anyone can edit Wikipedia and it may contain errors: check the press sources. The reading tips are general.",
               "Ficha generada automáticamente. Textos: colaboradores de Wikipedia, licencia CC BY-SA 4.0, abreviados. Cualquiera puede editar Wikipedia y puede contener errores: verifica en las fuentes de prensa. Las claves de lectura son generales.",
               "Ficha gerada automaticamente. Textos: colaboradores da Wikipédia, licença CC BY-SA 4.0, abreviados. Qualquer pessoa pode editar a Wikipédia e pode haver erros: verifica nas fontes de imprensa. As chaves de leitura são gerais.",
               "Automatisch erstellt. Texte: Wikipedia-Autoren, Lizenz CC BY-SA 4.0, gekürzt. Wikipedia kann von allen bearbeitet werden und Fehler enthalten: Prüfe die Pressequellen. Die Hinweise zur Einordnung sind allgemein.",
               "Создано автоматически. Тексты: авторы Википедии, лицензия CC BY-SA 4.0, сокращены. Википедию может править каждый, и в ней бывают ошибки: проверяй по источникам в прессе. Пояснения общие.")
    return f"""<section class="fiche geo-row--{region}" id="{fid}" role="dialog" aria-modal="true" aria-labelledby="{fid}-t">
<a class="fiche__backdrop" href="#_" data-fiche-close tabindex="-1" aria-hidden="true"></a>
<div class="fiche__panel" tabindex="-1">
<div class="fiche__bar"><a class="fiche__close" href="#_" data-fiche-close>{bn.L("Fermer", "Close")} <span aria-hidden="true">✕</span></a></div>
<header class="fiche__head">
<p class="fiche__kicker"><span class="fiche__type"><span class="fiche__dot" aria-hidden="true"></span>{label}</span> <span class="fiche__meta">{period_span(c)}</span></p>
<h3 class="fiche__title" id="{fid}-t">{LD({x: e(period_title(c, x)) for x in LANGS})}</h3>
</header>
{body}
<p class="fiche__legal">{legal}</p>
</div>
</section>"""


def valid_period_fact(c):
    """Contrôle d'un fait relu depuis le site publié (secours quand Wikipédia ne répond pas)."""
    try:
        return (re.fullmatch(r"f-[my]-[0-9a-f]{14}", c["id"]) and c["kind"] in kd.LABEL and c["cat"] in kd.CATEGORIES
                and c["region"] in REGION_NAMES and all(x in geo.COUNTRIES for x in c["countries"])
                and all(o in ORG_NAMES for o in c["orgs"]) and isinstance(c["title"]["en"], str)
                and isinstance(c["days"], int) and isinstance(c["n_outlets"], int) and parse_date(c["first"]) and parse_date(c["date"])
                and all(parse_date(x["d"]) and isinstance(x["t"], str) and all(len(s) == 2 for s in x["s"]) for x in c["events"]))
    except (KeyError, TypeError, AttributeError):
        return False


def load_periods(now):
    """Mois et année : calculés depuis Wikipédia ; en cas de panne, dernière version publiée."""
    try:
        return periods.build(now, sys.modules[__name__]), True
    except Exception as exc:  # une source en panne n'arrête rien
        print(f"ERR   Wikipédia : {type(exc).__name__}: {str(exc)[:160]}")
    try:
        old = json.loads(bn.fetch(PERIODS_URL))
        kept = {k: [c for c in old.get(k, []) if valid_period_fact(c)] for k in ("month", "year")}
        print(f"mois et année : version publiée reprise ({len(kept['month'])} et {len(kept['year'])} faits)")
        return kept, False
    except Exception as exc:
        print(f"mois et année indisponibles : {type(exc).__name__}: {str(exc)[:100]}")
        return {}, False


def build_body(facts, archive, status, now, root, longer=None):
    longer = {k: v for k, v in (longer or {}).items() if v}
    updated = now.astimezone(bn.PARIS).strftime("%d/%m/%Y %H:%M")
    start, end = bn.long_day((now - dt.timedelta(days=WEEK_DAYS)).isoformat()), bn.long_day(now.isoformat())
    period = LD({"fr": f"Du {start['fr']} au {end['fr']}", "en": f"From {start['en']} to {end['en']}",
                 "es": f"Del {start['es']} al {end['es']}", "pt": f"De {start['pt']} a {end['pt']}",
                 "de": f"Vom {start['de']} bis {end['de']}", "ru": f"С {start['ru']} по {end['ru']}"})
    oldest = min((x["date"] for x in archive), default=None)
    history = ""
    if oldest and parse_date(oldest) > now - dt.timedelta(days=WEEK_DAYS - 0.5):
        d0 = bn.day(oldest)
        history = '<p class="tools-theme__desc">' + LD({
            "fr": f"Historique depuis le {d0} : la semaine se complète au fil des mises à jour.",
            "en": f"History since {d0}: the week fills up with each update.",
            "es": f"Historial desde el {d0}: la semana se completa con cada actualización.",
            "pt": f"Histórico desde {d0}: a semana completa-se a cada atualização.",
            "de": f"Verlauf seit dem {d0}: Die Woche füllt sich mit jeder Aktualisierung.",
            "ru": f"История с {d0}: неделя заполняется с каждым обновлением."}) + "</p>"
    listing = (render_categories(facts, root) if facts else '<p class="news-empty">' + L5(
        "Pas encore assez d'articles pour cette semaine.", "Not enough articles for this week yet.",
        "Todavía no hay suficientes artículos para esta semana.", "Ainda não há artigos suficientes para esta semana.",
        "Noch nicht genug Artikel für diese Woche.", "Пока недостаточно статей за эту неделю.") + "</p>")

    def src_line(s):
        where = f" ({country_name(s['cc'])})" if s.get("cc") else ""
        ok = "✓" if status.get(s["id"]) == "ok" else L5(
            "indisponible lors de la dernière mise à jour", "unavailable at last update",
            "no disponible en la última actualización", "indisponível na última atualização",
            "bei der letzten Aktualisierung nicht erreichbar", "недоступен при последнем обновлении")
        return f"<li>{bn.link(s['home'], s['name'])}{where} — {ok}</li>"

    src_list = "".join(src_line(s) for s in SOURCES) + ("" if not longer else (
        f"<li>{bn.link('https://en.wikipedia.org/wiki/Portal:Current_events', 'Wikipedia')} — "
        + L5("mois et année", "month and year", "mes y año", "mês e ano", "Monat und Jahr", "месяц и год") + ", CC BY-SA 4.0 — "
        + ("✓" if status.get("wikipedia", "ok") == "ok" else L5(
            "version précédente conservée", "previous version kept", "se conserva la versión anterior", "versão anterior mantida",
            "vorherige Version beibehalten", "сохранена предыдущая версия")) + "</li>"))
    tabs = panels = ""
    if longer:
        tabs = '<div class="geo-periods" role="group" aria-label="Période / Period">' + "".join(
            f'<button type="button" class="geo-period" data-geo-period="{k}" aria-pressed="{"true" if k == "week" else "false"}">'
            f'{L5(*PERIOD_NAMES[k])}</button>' for k in ("week", "month", "year") if k == "week" or k in longer) + "</div>"
        panels = "\n".join(
            f'<div class="geo-panel" data-period="{k}" id="{PERIOD_IDS[k]}"><section class="news-section">'
            f'<h3>{L5(*PERIOD_TITLES[k])}</h3><p class="tools-theme__desc">{L5(*PERIOD_NOTES[k])}</p>'
            f'{render_categories(longer[k], root, render_period_fact, k + "-")}</section></div>' for k in ("month", "year") if k in longer)
    regions = ", ".join(f"{REGION_NAMES[r][0]}" for r in geo.REGIONS)
    return f"""<p class="tools-intro">{LD({
        "fr": "Les faits géopolitiques marquants de la semaine, du mois et de l'année, dans le monde entier : une vingtaine au plus par période, choisis automatiquement d'après leur place dans l'actualité internationale, avec au moins un fait par grande région du monde quand il y en a un. Mise à jour toutes les 6 heures.",
        "en": "The key geopolitical events of the week, the month and the year, worldwide: twenty at most per period, picked automatically by their prominence in international news, with at least one event per major world region when there is one. Updated every 6 hours.",
        "es": "Los hechos geopolíticos más destacados de la semana, del mes y del año, en todo el mundo: una veintena como máximo por periodo, elegidos automáticamente según su peso en la actualidad internacional, con al menos un hecho por gran región del mundo cuando lo hay. Actualizado cada 6 horas.",
        "pt": "Os factos geopolíticos mais marcantes da semana, do mês e do ano, no mundo inteiro: uma vintena no máximo por período, escolhidos automaticamente pelo seu peso na atualidade internacional, com pelo menos um facto por grande região do mundo quando existe. Atualizado a cada 6 horas.",
        "de": "Die wichtigsten geopolitischen Ereignisse der Woche, des Monats und des Jahres weltweit: höchstens zwanzig pro Zeitraum, automatisch nach ihrem Gewicht in den internationalen Nachrichten ausgewählt, mit mindestens einem Ereignis pro Weltregion, wenn es eines gibt. Alle 6 Stunden aktualisiert.",
        "ru": "Главные геополитические события недели, месяца и года по всему миру: не больше двадцати за период, отобранных автоматически по их месту в международных новостях, и хотя бы по одному на каждый крупный регион мира, если такое событие есть. Обновление каждые 6 часов."})}</p>
<div class="l-dash">
<div class="l-rail">
<p class="news-updated">{bn.L("Dernière mise à jour", "Last update")} : {e(updated)} ({bn.L("heure de Paris", "Paris time")})</p>
{tabs}
{render_filter(facts, [c for v in longer.values() for c in v]) if facts or longer else ""}
</div>
<div class="l-feed">
<div class="geo-panel is-active" data-period="week" id="semaine">
<section class="news-section">
  <h3>{L5(*PERIOD_TITLES["week"])}</h3>
  <p class="news-updated">{period}</p>
  <p class="tools-theme__desc">{LD({
      "fr": "Rangés par catégorie, puis par nombre de médias qui en parlent. Les titres sont ceux des articles, dans leur langue de publication (l'anglais) ; clique dessus pour ouvrir la fiche du fait, ou sur un média pour lire son article.",
      "en": "Grouped by category, then ranked by how many outlets cover them. Headlines are the articles' own, in their language of publication (English); click it to open the event's sheet, or an outlet to read its article.",
      "es": "Agrupados por categoría y ordenados por número de medios que los cubren. Los titulares son los de los artículos, en su idioma de publicación (inglés); haz clic en él para abrir la ficha, o en un medio para leer su artículo.",
      "pt": "Agrupados por categoria e ordenados pelo número de meios que os cobrem. Os títulos são os dos artigos, na língua de publicação (inglês); clica nele para abrir a ficha, ou num meio para ler o artigo.",
      "de": "Nach Kategorie gruppiert, dann danach sortiert, wie viele Medien berichten. Die Überschriften stammen aus den Artikeln, in ihrer Erscheinungssprache (Englisch); klicke darauf für den Steckbrief oder auf ein Medium für dessen Artikel.",
      "ru": "Сгруппированы по категориям, затем отсортированы по числу СМИ, которые о них пишут. Заголовки взяты из статей, на языке публикации (английском); нажми на него, чтобы открыть карточку, или на СМИ, чтобы прочитать статью."})}</p>
  {history}
  {listing}
</section>
</div>
{panels}

<section class="news-section">
  <h3>{bn.L("Sources et méthode", "Sources and method")}</h3>
  <ul class="news-sources-list">{src_list}</ul>
  <p class="tools-theme__desc">{LD({
      "fr": "Un article est retenu s'il parle de pouvoir ou de relations entre États (guerre et cessez-le-feu, diplomatie, élections, sanctions, manifestations, coups d'État, migrations…) et s'il cite au moins un pays ou une organisation internationale. Le sport, la culture, les tribunes et les faits divers sans dimension politique sont écartés.",
      "en": "An article is kept if it is about power or relations between states (war and ceasefires, diplomacy, elections, sanctions, protests, coups, migration…) and names at least one country or international organisation. Sport, culture, opinion pieces and news items with no political dimension are left out.",
      "es": "Un artículo se conserva si trata del poder o de las relaciones entre Estados (guerra y alto el fuego, diplomacia, elecciones, sanciones, protestas, golpes de Estado, migraciones…) y cita al menos un país u organización internacional. Se descartan el deporte, la cultura, las tribunas y los sucesos sin dimensión política.",
      "pt": "Um artigo é mantido se falar de poder ou de relações entre Estados (guerra e cessar-fogo, diplomacia, eleições, sanções, protestos, golpes de Estado, migrações…) e citar pelo menos um país ou organização internacional. O desporto, a cultura, os artigos de opinião e os casos sem dimensão política ficam de fora.",
      "de": "Ein Artikel wird aufgenommen, wenn es um Macht oder um Beziehungen zwischen Staaten geht (Krieg und Waffenruhe, Diplomatie, Wahlen, Sanktionen, Proteste, Putsche, Migration …) und er mindestens ein Land oder eine internationale Organisation nennt. Sport, Kultur, Meinungsbeiträge und Meldungen ohne politische Dimension bleiben außen vor.",
      "ru": "Статья учитывается, если речь идёт о власти или отношениях между государствами (война и прекращение огня, дипломатия, выборы, санкции, протесты, перевороты, миграция…) и в ней названа хотя бы одна страна или международная организация. Спорт, культура, мнения и происшествия без политического измерения не учитываются."})}</p>
  <p class="tools-theme__desc">{LD({
      "fr": f"Les articles qui racontent le même fait sont regroupés d'après les mots, les noms et les pays qu'ils ont en commun ; un fait repris par des médias différents est classé plus haut. Pour couvrir tous les pays, chaque grande région ({regions}) a au moins un fait quand il y en a un, aucune région ne dépasse {DEFAULT_PER_REGION} faits et aucun pays {MAX_PER_COUNTRY}. La catégorie est déduite des mots des titres ; chacune vise au moins {MIN_PER_CATEGORY} faits, quitte à dépasser ces plafonds.",
      "en": f"Articles telling the same story are grouped by the words, names and countries they share; a story covered by different outlets ranks higher. To cover every country, each major region ({', '.join(REGION_NAMES[r][1] for r in geo.REGIONS)}) gets at least one event when there is one, no region gets more than {DEFAULT_PER_REGION} events and no country more than {MAX_PER_COUNTRY}. The category comes from the words in the headlines; each one aims for at least {MIN_PER_CATEGORY} events, even beyond those limits.",
      "es": f"Los artículos que cuentan el mismo hecho se agrupan según las palabras, los nombres y los países que comparten; un hecho cubierto por medios distintos sube en la clasificación. Para cubrir todos los países, cada gran región ({', '.join(REGION_NAMES[r][2] for r in geo.REGIONS)}) tiene al menos un hecho cuando lo hay, ninguna región supera los {DEFAULT_PER_REGION} hechos y ningún país los {MAX_PER_COUNTRY}. La categoría se deduce de las palabras de los titulares; cada una aspira a tener al menos {MIN_PER_CATEGORY} hechos, aunque se superen esos límites.",
      "pt": f"Os artigos que contam o mesmo facto são agrupados pelas palavras, nomes e países que partilham; um facto coberto por meios diferentes sobe na classificação. Para cobrir todos os países, cada grande região ({', '.join(REGION_NAMES[r][3] for r in geo.REGIONS)}) tem pelo menos um facto quando existe, nenhuma região passa de {DEFAULT_PER_REGION} factos e nenhum país de {MAX_PER_COUNTRY}. A categoria é deduzida das palavras dos títulos; cada uma procura ter pelo menos {MIN_PER_CATEGORY} factos, mesmo ultrapassando esses limites.",
      "de": f"Artikel über dasselbe Ereignis werden nach gemeinsamen Wörtern, Namen und Ländern gruppiert; ein Ereignis, über das verschiedene Medien berichten, steht weiter oben. Damit alle Länder vorkommen, erhält jede Weltregion ({', '.join(REGION_NAMES[r][4] for r in geo.REGIONS)}) mindestens ein Ereignis, wenn es eines gibt, keine Region mehr als {DEFAULT_PER_REGION} und kein Land mehr als {MAX_PER_COUNTRY}. Die Kategorie ergibt sich aus den Wörtern der Überschriften; jede soll mindestens {MIN_PER_CATEGORY} Ereignisse haben, notfalls über diese Grenzen hinaus.",
      "ru": f"Статьи об одном и том же событии группируются по общим словам, именам и странам; событие, о котором пишут разные СМИ, поднимается выше. Чтобы охватить все страны, каждый крупный регион ({', '.join(REGION_NAMES[r][5] for r in geo.REGIONS)}) получает хотя бы одно событие, если оно есть, ни один регион — больше {DEFAULT_PER_REGION}, ни одна страна — больше {MAX_PER_COUNTRY}. Категория определяется по словам заголовков; в каждой должно быть не меньше {MIN_PER_CATEGORY} событий, даже сверх этих пределов."})}</p>
  <p class="tools-theme__desc">{LD({
      "fr": "Sélection automatique, sans avis ni commentaire : les médias couvrent certaines régions plus que d'autres (le quota par région compense en partie ce biais) et le regroupement peut se tromper. Les titres et les liens sont ceux des médias ; vérifie toujours auprès des sources.",
      "en": "Automatic selection, with no opinion or commentary: outlets cover some regions more than others (the per-region quota partly offsets this bias) and the grouping can be wrong. Headlines and links are the outlets' own; always check the sources.",
      "es": "Selección automática, sin opinión ni comentario: los medios cubren unas regiones más que otras (la cuota por región compensa en parte ese sesgo) y la agrupación puede equivocarse. Los titulares y enlaces son de los medios; verifica siempre en las fuentes.",
      "pt": "Seleção automática, sem opinião nem comentário: os meios cobrem umas regiões mais do que outras (a quota por região compensa em parte esse enviesamento) e o agrupamento pode enganar-se. Os títulos e as ligações são dos meios; verifica sempre nas fontes.",
      "de": "Automatische Auswahl, ohne Meinung oder Kommentar: Medien berichten über manche Regionen mehr als über andere (die Quote pro Region gleicht das teilweise aus), und die Gruppierung kann sich irren. Überschriften und Links stammen von den Medien; prüfe immer die Quellen.",
      "ru": "Автоматический отбор, без мнений и комментариев: СМИ освещают одни регионы больше других (квота по регионам частично это компенсирует), а группировка может ошибаться. Заголовки и ссылки принадлежат СМИ; всегда проверяй источники."})}</p>
</section>
</div>
</div>"""


TITLE_TAG = ('<title data-fr="Géopolitique :: Manthole — Blog" data-es="Geopolítica :: Manthole — Blog" '
             'data-pt="Geopolítica :: Manthole — Blog" data-de="Geopolitik :: Manthole — Blog" '
             'data-ru="Геополитика :: Manthole — Blog">Geopolitics :: Manthole — Blog</title>')
DESC = ("Geopolitics of the week: up to twenty key events worldwide, picked automatically from international "
        "outlets on every continent, updated every 6 hours.")


def retarget(template, body, extra=""):
    s = re.sub(r"<title[^>]*>.*?</title>", lambda m: TITLE_TAG, template, count=1, flags=re.S)
    for attr in ['name="description"', 'itemprop="description"', 'name="twitter:description"', 'property="og:description"']:
        s = re.sub(rf'(<meta {attr} content=")[^"]*(")', lambda m: m.group(1) + DESC + m.group(2), s, count=1)
    for attr in ['itemprop="name"', 'name="twitter:title"', 'property="og:title"']:
        s = re.sub(rf'(<meta {attr} content=")[^"]*(")', lambda m: m.group(1) + "Geopolitics" + m.group(2), s, count=1)
    s = re.sub(r'<link rel="canonical" href="[^"]*" />', f'<link rel="canonical" href="{PAGE_URL}" />', s, count=1)
    s = re.sub(r'<meta property="og:url" content="[^"]*" />', f'<meta property="og:url" content="{PAGE_URL}" />', s, count=1)
    head = L5("Géopolitique", "Geopolitics", "Geopolítica", "Geopolítica", "Geopolitik", "Геополитика")
    main = f"""<main class="post">
        <article>
            <h2 class="post-title"><a href="{PAGE_URL}">{head}</a></h2>
            <div class="post-content">
{body}
            </div>
        </article>
{extra}
    </main>"""
    s = re.sub(r'<main class="post"[^>]*>.*?</main>', lambda m: main, s, count=1, flags=re.S)
    return s.replace("</body>", '<script src="/js/news.js" defer></script>\n<script src="/js/geo.js" defer></script>\n</body>', 1)


# --------------------------------------------------------------------------- programme principal
def fetch_source(src, now):
    got, errors = [], []
    for url in src["feeds"]:
        try:
            got += items_from_feed(src, bn.fetch(url), now)
        except Exception as exc:  # une source en panne n'arrête rien
            errors.append(f"{type(exc).__name__}: {str(exc)[:100]}")
    ok = len(errors) < len(src["feeds"])
    return src, got, ok, errors


def week_facts(items, now):
    since = now - dt.timedelta(days=WEEK_DAYS)
    week = [x for x in items if parse_date(x["date"]) >= since]
    return week, cluster(week)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=".")
    ap.add_argument("--offline", action="store_true", help="aucun accès réseau (page de secours, tests)")
    args = ap.parse_args(argv)
    root = Path(args.root)
    now = dt.datetime.now(dt.timezone.utc)
    status, fresh, archive = {}, [], []
    if not args.offline:
        # Même règle que la page Actus : une 404 = première exécution ; toute autre erreur arrête
        # tout, pour ne jamais publier une archive vide par accident.
        try:
            data = json.loads(bn.fetch(ARCHIVE_URL))
            archive = data.get("items", []) if isinstance(data, dict) else []
            print(f"archive publiée : {len(archive)} articles")
        except urllib.error.HTTPError as exc:
            if exc.code != 404:
                print(f"archive publiée inaccessible (HTTP {exc.code}) : arrêt pour ne pas perdre l'historique")
                return 1
            print("pas encore d'archive publiée : première exécution")
        bn.TIMEOUT = 40  # certains flux répondent lentement aux serveurs de GitHub
        with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
            for src, got, ok, errors in pool.map(lambda s: fetch_source(s, now), SOURCES):
                fresh += got
                status[src["id"]] = "ok" if ok else "erreur"
                print(f"{'ok ' if ok else 'ERR'}   {src['name']:<20} {len(got)} article(s) retenu(s)"
                      + (f"  [{' ; '.join(errors)}]" if errors else ""))
    items = merge(archive, fresh, now)
    week, facts = week_facts(items, now)
    chosen = select(facts)
    longer, live = ({}, False) if args.offline else load_periods(now)
    status["wikipedia"] = "ok" if live else "erreur"
    template = (root / "about" / "index.html").read_text(encoding="utf-8")
    page = retarget(template, build_body(chosen, items, status, now, root, longer),
                    render_fiches(chosen, root, [c for v in longer.values() for c in v]))
    out = root / "geopolitics" / "index.html"
    out.parent.mkdir(exist_ok=True)
    out.write_text(page, encoding="utf-8")
    (root / "data").mkdir(exist_ok=True)
    clean = [{k: v for k, v in x.items() if not k.startswith("_")} for x in items]
    (root / "data" / "geo-archive.json").write_text(
        json.dumps({"updated": now.isoformat(timespec="seconds"), "items": clean}, ensure_ascii=False,
                   separators=(",", ":")), encoding="utf-8")
    if longer:
        (root / "data" / "geo-periods.json").write_text(
            json.dumps({"updated": now.isoformat(timespec="seconds"), **longer}, ensure_ascii=False, separators=(",", ":")),
            encoding="utf-8")
    for k, v in longer.items():
        print(f"{k} : {len(v)} faits")
        for c in v:
            print(f"  {period_span(c):<24} {c['cat']}/{c['kind']} {c['region']} {','.join(c['countries']) or '-'} {c['days']}j "
                  f"{c['n_outlets']} médias  {period_title(c, 'fr')[:110]}")
    # journal du build : de quoi vérifier le tri et le regroupement sur les vraies données
    per_region = Counter(c["region"] for c in facts if len(c["sources"]) >= 2)
    print(f"semaine : {len(week)} articles, {len(facts)} faits dont {sum(per_region.values())} repris par "
          f"2 médias ou plus ({', '.join(f'{r} {n}' for r, n in per_region.most_common())})")
    for c in chosen:
        print(f"  {span_days(c):<14} {c['region']:<5} {','.join(c['countries']) or '-':<12} "
              f"{len(c['sources'])} médias  {c['lead']['title'][:100]}")
        fig = kd.figures(c["members"], SOURCE_NAMES, c["kind"])
        print(f"{'':>24}= {c['cat']}/{c['kind']}, morts {sorted(fig['dead'])}, blessés {sorted(fig['hurt'])}, "
              f"extraits : {' | '.join(m['x'][:70] for m in pick_extracts(c)) or 'aucun'}")
        for m in c["members"][:8]:
            if m is not c["lead"]:
                print(f"{'':>24}· {SOURCE_NAMES[m['source']]:<14} {m['title'][:90]}")
    print(f"page écrite : {out} ({len(chosen)} faits, {len(items)} articles en archive)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
