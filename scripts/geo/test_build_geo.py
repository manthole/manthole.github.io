"""Tests du générateur de la page Géopolitique (bibliothèque standard seule).

python3 -m unittest scripts/geo/test_build_geo.py
"""
import datetime as dt
import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import build_geo as bg  # noqa: E402
import countries as geo  # noqa: E402

ROOT = HERE.parent.parent
NOW = dt.datetime(2026, 12, 27, 12, 0, tzinfo=dt.timezone.utc)


def item(title, source, hours_ago=1, summary="", url=None):
    url = url or f"https://example.org/{source}/{hashlib.sha1(title.encode()).hexdigest()[:10]}"
    tags = bg.classify(title, summary, url)
    assert tags is not None, title
    tw = set(bg.words(title))
    terms = [w for w in dict.fromkeys(bg.words(summary)) if w not in tw][:20]
    return {"id": hashlib.sha1(url.encode()).hexdigest()[:16], "title": title, "url": url, "source": source,
            "date": (NOW - dt.timedelta(hours=hours_ago)).isoformat(timespec="seconds"), **tags, "ts": terms,
            "x": bg.extract(summary, title)}


class Countries(unittest.TestCase):
    def cc(self, text):
        return set(geo.countries(text))

    def test_names_adjectives_places_people(self):
        self.assertEqual(self.cc("Israeli strike kills Hezbollah commander near Beirut"), {"IL", "LB"})
        self.assertEqual(self.cc("Kremlin rejects Kyiv's proposal"), {"RU", "UA"})
        self.assertEqual(self.cc("US-led coalition; pro-Russian rally"), {"US", "RU"})
        self.assertEqual(self.cc("l'armée israélienne frappe le Liban"), {"IL", "LB"})
        self.assertEqual(self.cc("manifestations turques et ukrainiennes"), {"TR", "UA"})

    def test_longest_name_wins(self):
        self.assertEqual(self.cc("South Sudan"), {"SS"})
        self.assertEqual(self.cc("Equatorial Guinea and Guinea-Bissau"), {"GQ", "GW"})
        self.assertEqual(self.cc("Papua New Guinea"), {"PG"})
        self.assertEqual(self.cc("Northern Ireland"), {"GB"})
        self.assertEqual(self.cc("Republic of the Congo"), {"CG"})
        self.assertEqual(self.cc("DR Congo and M23 rebels"), {"CD"})
        self.assertEqual(self.cc("Dominican Republic and Dominica"), {"DO", "DM"})
        self.assertEqual(self.cc("Niger, Nigeria"), {"NE", "NG"})

    def test_ambiguous_names_are_not_countries(self):
        for text in ["Georgia governor race", "New Mexico wildfire", "Latin American leaders", "Indian Ocean storm",
                     "turkey prices before the holidays", "Jordan Bardella", "Gulf of Mexico", "Romanian? no: Romanticism"]:
            if text.startswith("Romanian"):
                continue
            self.assertEqual(self.cc(text), set(), text)
        self.assertEqual(self.cc("Francesca Albanese criticises Israel"), {"IL"})

    def test_organisations(self):
        self.assertEqual(geo.organisations("UN-backed talks after EU summit and NATO meeting"), ["UN", "EU", "NATO"])
        self.assertEqual(geo.organisations("ECOWAS suspends Guinea"), ["AU"])

    def test_every_country_has_a_region_name_and_flag(self):
        names = json.loads((HERE / "country_names.json").read_text(encoding="utf-8"))
        for iso, region in geo.COUNTRIES.items():
            self.assertIn(region, geo.REGIONS, iso)
            self.assertEqual(set(names[iso]), set(bg.LANGS), iso)
            self.assertTrue((ROOT / "flags" / "4x3" / f"{iso.lower()}.svg").exists(), iso)


class Classify(unittest.TestCase):
    def test_geopolitics_is_kept(self):
        for t in ["Serbia heads to presidential polls in shadow of deadly factory blasts",
                  "US ambassador says Cuba is the 'most isolated' it has ever been",
                  "Thousands flee Sudan's Gallabat as army, RSF battle near Ethiopia border",
                  "EU agrees new sanctions package against Russia"]:
            self.assertIsNotNone(bg.classify(t, "", "https://example.org/world/a"), t)

    def test_other_news_is_left_out(self):
        cases = [("City boss Maresca concedes error-prone keeper Donnarumma may need 'rest'", "https://example.org/sport/x"),
                 ("Las Vegas continues sporting transformation with NBA expansion franchise", "https://example.org/a"),
                 ("One killed as two trains collide in northern Egypt", "https://example.org/a"),
                 ("Crowd crushes at Christmas charity events kill dozens in Nigeria", "https://example.org/a"),
                 ("Trump has not lost his power to shape US politics", "https://example.org/opinions/a"),
                 ("Photos: Chaos lingers at Beirut airport", "https://example.org/a"),
                 ("From Xi-Trump-Putin trilateral to AI in maths: top 10 SCMP expert interviews in 2026", "https://example.org/a"),
                 ("Bollywood star's new film tops box office in India", "https://example.org/a")]
        for t, url in cases:
            self.assertIsNone(bg.classify(t, "", url), t)

    def test_mishaps_without_politics_are_left_out(self):
        summary = "Police said the government would investigate; the president sent condolences."
        for t in ["Stampede at Christmas charity event in Nigeria leaves at least 19 dead",
                  "Retirement home fire kills 14, injures eight in Brazil",
                  "Congo's fastest-growing Ebola outbreak tops 7,000 deaths"]:
            self.assertIsNone(bg.classify(t, summary, "https://example.org/a"), t)
        # un drame qui est aussi un fait politique reste
        self.assertIsNotNone(bg.classify("Serbia votes in presidential election in the wake of deadly factory blasts",
                                         "", "https://example.org/a"))

    def test_national_outlet_supplies_its_country(self):
        xml = (b'<?xml version="1.0"?><rss version="2.0"><channel><item>'
               b'<title>Lee chairs meeting to discuss follow-up measures from U.S. summit</title>'
               b'<link>https://en.yna.co.kr/view/AEN1</link><pubDate>Sat, 27 Dec 2026 08:00:00 +0900</pubDate>'
               b'<description>The president met ministers.</description></item></channel></rss>')
        yonhap = next(s for s in bg.SOURCES if s["id"] == "yonhap")
        got = bg.items_from_feed(yonhap, xml, NOW)
        self.assertEqual(got[0]["cs"], ["KR"])
        self.assertEqual(bg.cluster(got)[0]["region"], "as")

    def test_summary_can_supply_country_and_topic(self):
        tags = bg.classify("Talks collapse after midnight", "Negotiators from Armenia and Azerbaijan left Geneva.",
                           "https://example.org/a")
        self.assertEqual(set(tags["cs"]), {"AM", "AZ"})


def week():
    """Une semaine fictive : plusieurs médias racontent les mêmes faits avec d'autres mots."""
    return [
        # Israël / Liban : 4 médias
        item("Israel kills Hezbollah commander near Beirut", "aljazeera", 5,
             "An Israeli air strike killed a senior Hezbollah commander in the southern suburbs of Beirut, threatening the truce."),
        item("Israeli strike kills Hezbollah chief of staff in Beirut suburb", "bbc", 6,
             "The strike on the southern suburbs of Beirut killed Hezbollah's top military commander, Lebanese officials said."),
        item("Lebanon says Israeli air strike on Beirut threatens fragile ceasefire", "france24", 4,
             "Lebanese president condemned the strike that killed a Hezbollah commander in Beirut's southern suburbs."),
        item("Hezbollah vows response after commander killed in Beirut strike", "dw", 3,
             "The Iran-backed group said the killing of its commander by Israel in Beirut would not go unanswered."),
        # Soudan : 3 médias
        item("Thousands flee Sudan's Gallabat as army, RSF battle near Ethiopia border", "aljazeera", 30,
             "Fighting between the Sudanese army and the Rapid Support Forces has displaced thousands near the Ethiopian border."),
        item("Sudan army and RSF clash in Gallabat, civilians flee to Ethiopia", "africanews", 28,
             "Clashes between the army and paramilitary RSF in Gallabat sent civilians across the border into Ethiopia."),
        item("UN warns of new displacement as fighting reaches Sudan's eastern border", "un", 26,
             "The UN refugee agency said thousands fled Gallabat after clashes between the army and the RSF near Ethiopia."),
        # Serbie : 2 médias
        item("Serbia heads to presidential polls in shadow of deadly factory blasts", "aljazeera", 50,
             "Serbians vote in a presidential election overshadowed by protests over deadly factory explosions."),
        item("Serbians vote in presidential election after months of protests", "euronews", 48,
             "Voters in Serbia elect a president as protests over factory blasts continue."),
        # Océanie : 1 seul média, mais un vrai sujet géopolitique
        item("Bougainville independence talks stall as Papua New Guinea parliament delays vote", "rnz", 70,
             "The vote on Bougainville's independence has been delayed again by Papua New Guinea's parliament."),
        # Ukraine : 2 médias
        item("Russia launches massive drone attack on Kyiv overnight", "bbc", 10,
             "Russia fired hundreds of drones and missiles at Kyiv overnight, Ukrainian officials said."),
        item("Kyiv hit by hundreds of Russian drones and missiles", "guardian", 9,
             "Ukraine's air force said Russia launched hundreds of drones and missiles at Kyiv overnight."),
    ]


class Clustering(unittest.TestCase):
    def test_same_event_is_grouped_and_different_events_are_not(self):
        facts = bg.cluster(week())
        by_lead = {len(f["sources"]): f for f in facts}
        sizes = sorted((len(f["sources"]) for f in facts), reverse=True)
        self.assertEqual(sizes, [4, 3, 2, 2, 1], [[m["title"] for m in f["members"]] for f in facts])
        self.assertEqual(by_lead[4]["region"], "mena")
        self.assertEqual(set(by_lead[4]["countries"]) & {"IL", "LB"}, {"IL", "LB"})
        self.assertEqual(by_lead[3]["region"], "af")
        self.assertEqual(by_lead[3]["primary"], "SD")

    def test_same_crisis_on_several_days_is_one_fact(self):
        facts = bg.cluster([
            item("US warship spotted off Cuba as fears of military strike mount", "hindu", 30),
            item("US warship spotted off Cuban coast", "france24", 29),
            item("Cuban President says will not surrender in face of U.S. aggression", "lemonde", 8),
            item("Wave of US military aircraft deploy near Cuba as fears of strike grow", "cna", 6),
            item("Russian missiles target Kyiv as Christmas truce ends", "npr", 20),
        ] + week())   # le reste de la semaine : la rareté des mots se mesure sur tous les articles
        cuba = [f for f in facts if "CU" in f["countries"]]
        self.assertEqual([len(f["members"]) for f in cuba], [4], [[m["title"] for m in f["members"]] for f in cuba])
        self.assertEqual(len([f for f in facts if "UA" in f["countries"]]), 1)   # Kyiv : un seul fait
        cuba = cuba[0]
        self.assertEqual(cuba["region"], "la")

    def test_korea_abbreviations(self):
        f = bg.cluster([item("Top diplomats of S. Korea, U.S. reaffirm commitment to alliance", "yonhap", 2)])[0]
        self.assertEqual(f["region"], "as")

    def test_us_does_not_move_a_fact_to_north_america(self):
        f = bg.cluster([item("US ambassador says Cuba is the most isolated it has ever been", "aljazeera", 2)])[0]
        self.assertEqual(f["region"], "la")
        self.assertEqual(f["primary"], "CU")

    def test_live_pages_are_not_the_displayed_title(self):
        facts = bg.cluster([
            item("Middle East crisis live: Israel strikes Hezbollah commander in Beirut", "guardian", 2,
                 url="https://www.theguardian.com/world/live/2026/dec/27/middle-east-crisis-live"),
            item("Israel kills Hezbollah commander in Beirut strike", "bbc", 3,
                 "An Israeli strike killed a Hezbollah commander in Beirut."),
        ])
        self.assertEqual(len(facts), 1)
        self.assertNotIn("live", facts[0]["lead"]["title"].lower())


class Selection(unittest.TestCase):
    def fact(self, region, primary, n, i, cat="war"):
        lead = {"title": f"fact {i}", "url": f"https://example.org/{i}", "source": "bbc",
                "date": NOW.isoformat(), "id": f"{i:016x}"}
        return {"lead": lead, "members": [lead] * n, "sources": [dict(lead, source=s) for s in list(bg.SOURCE_NAMES)[:n]],
                "countries": [primary] if primary else [], "primary": primary, "region": region, "orgs": [], "cat": cat,
                "first": NOW.isoformat(), "date": NOW.isoformat(), "geo_title": True}

    def test_twenty_at_most_with_every_region_and_caps(self):
        facts = [self.fact("mena", "IL", 10 - (i % 3), i) for i in range(12)]          # beaucoup d'Israël
        facts += [self.fact("eu", "UA", 8, 100 + i) for i in range(5)]
        facts += [self.fact("eu", c, 6, 200 + i) for i, c in enumerate(["FR", "DE", "PL", "RS", "HU", "RO"])]
        facts += [self.fact("na", "US", 7, 300 + i) for i in range(5)]
        facts += [self.fact("as", c, 5, 400 + i) for i, c in enumerate(["CN", "IN", "JP", "KR"])]
        facts += [self.fact("af", "SD", 3, 500), self.fact("la", "VE", 2, 501), self.fact("oc", "PG", 1, 502)]
        chosen = bg.select(facts)
        self.assertLessEqual(len(chosen), 20)
        regions = [c["region"] for c in chosen]
        for r in geo.REGIONS:
            self.assertIn(r, regions, r)                       # chaque région représentée, Océanie comprise
        prim = [c["primary"] for c in chosen]
        self.assertLessEqual(prim.count("IL"), bg.MAX_PER_COUNTRY)
        self.assertLessEqual(prim.count("UA"), bg.MAX_PER_COUNTRY)
        self.assertLessEqual(regions.count("eu"), bg.DEFAULT_PER_REGION)
        counts = [len(c["sources"]) for c in chosen]
        self.assertEqual(counts, sorted(counts, reverse=True))

    def test_every_category_is_served_and_war_is_capped(self):
        facts = [self.fact("eu" if i % 2 else "mena", c, 9, i) for i, c in enumerate(
            ["UA", "IL", "PL", "LB", "FI", "SY", "RO", "YE", "EE", "IQ", "LT", "IR"])]
        facts += [self.fact("as", "CN", 1, 100 + i, cat) for i, cat in enumerate(
            ["cyber", "ai", "tech", "industry", "diplomacy"] * 3)]
        cats = [c["cat"] for c in bg.select(facts)]
        for cat in ("cyber", "ai", "tech", "industry", "diplomacy"):
            self.assertEqual(cats.count(cat), bg.MIN_PER_CATEGORY, cat)
        self.assertEqual(cats.count("war"), bg.MAX_PER_CATEGORY["war"])

    def test_single_source_only_to_represent_a_region(self):
        facts = [self.fact("eu", c, 1, i, "politics") for i, c in enumerate(["FR", "DE", "PL"])]
        self.assertEqual(len(bg.select(facts)), 1)


class Archive(unittest.TestCase):
    def test_invalid_entries_are_dropped(self):
        good = week()[0]
        bad = [dict(good, id="x"), dict(good, url="javascript:alert(1)"), dict(good, source="inconnu"),
               dict(good, cs=["ZZ"]), dict(good, ts=["<b>"]), "texte", None]
        kept = bg.merge(bad + [good], [], NOW)
        self.assertEqual([x["id"] for x in kept], [good["id"]])

    def test_old_and_excluded_items_are_removed(self):
        old = dict(week()[0], date=(NOW - dt.timedelta(days=bg.KEEP_DAYS + 1)).isoformat())
        sport = dict(week()[1], id="0" * 16, url="https://example.org/sport/x")
        # retenu par une ancienne version des règles : la règle actuelle nettoie l'archive
        stampede = dict(week()[2], id="1" * 16, title="Stampede at Christmas charity event in Nigeria leaves 19 dead")
        self.assertEqual(bg.merge([old, sport, stampede], [], NOW), [])


class Fiches(unittest.TestCase):
    def test_every_kind_is_written_in_six_languages(self):
        for k in bg.kd.KINDS:
            for t in (bg.kd.LABEL[k], bg.kd.DEFINITION[k], *bg.kd.WATCH[k]):
                self.assertEqual(len(t), 6, k)
        self.assertEqual(set(bg.kd.CATEGORY), set(bg.kd.KINDS))
        self.assertEqual(set(bg.kd.CATEGORY.values()), set(bg.kd.CATEGORIES))
        for cat in bg.kd.CATEGORIES:
            self.assertEqual(len(bg.kd.CATEGORY_LABEL[cat]), 6, cat)
        self.assertEqual(set(bg.ORG_NAMES), set(geo.ORG_REGION))

    def test_kind(self):
        for title, kind in [("Boko Haram kills 56 Chadian soldiers", "conflict"),
                            ("Serbia votes in presidential election", "election"),
                            ("US and China extend trade truce despite tariffs", "economy"),
                            ("US warship spotted off Cuba as fears of military strike mount", "tension"),
                            ("Japan agrees in principle to raise US troop-hosting payments by 57%", "diplomacy"),
                            ("North Korea's Kim opens ski resort in tourism drive", "economy"),
                            ("Thousands flee Sudan's Gallabat as army, RSF battle near Ethiopia border", "conflict"),
                            ("Russian hackers attack Ukrainian army network", "cyber"),
                            ("US-China AI rivalry spreads to training data", "ai"),
                            ("Netherlands tightens semiconductor export controls", "tech"),
                            ("EU agrees new sanctions package against Russia", "diplomacy")]:
            self.assertEqual(bg.kd.kind_of([{"title": title}]), kind, title)

    def test_figures(self):
        def fig(t):
            f = bg.kd.figures([{"title": t, "source": "bbc"}], bg.SOURCE_NAMES)
            return sorted(f["dead"]), sorted(f["hurt"])
        self.assertEqual(fig("Boko Haram attack killed 56 Chadian soldiers, wounded 145"), ([56], [145]))
        self.assertEqual(fig("Seven killed, 60 wounded in drone strike"), ([7], [60]))
        self.assertEqual(fig("Israeli strikes on Gaza kill at least 11, including child"), ([11], []))
        self.assertEqual(fig("More than 1,200 people were killed"), ([1200], []))
        for t in ["Man killed 3 days ago", "Strike kills 12-year-old child", "Leader killed 2024 rival", "Deal worth 57% more"]:
            self.assertEqual(fig(t), ([], []), t)

    def test_unrelated_toll_in_an_extract_is_ignored(self):
        m = [{"title": "Pakistan bans Al Jazeera", "x": "Coverage of a raid that killed 8 people", "source": "bbc"}]
        self.assertEqual(bg.kd.figures(m, bg.SOURCE_NAMES, "justice")["dead"], {})
        self.assertEqual(list(bg.kd.figures(m, bg.SOURCE_NAMES, "conflict")["dead"]), [8])

    def test_extract_never_starts_inside_a_quote(self):
        self.assertEqual(bg.extract("“The risk of unintended escalation is real. We must act now,” he said.", "Finland"), "")

    def test_extract_is_short(self):
        x = bg.extract("SEOUL, Dec. 27 (Yonhap) -- " + "The president met ministers from several countries " * 10, "Lee chairs meeting")
        self.assertTrue(x.startswith("The president"))
        self.assertLessEqual(len(x), bg.EXTRACT_MAX)
        self.assertEqual(bg.extract("Same title here", "Same title here"), "")

    def test_each_fact_opens_its_sheet(self):
        facts = bg.select(bg.cluster(week()))
        rows = bg.render_categories(facts, ROOT)
        self.assertEqual(rows.count('class="geo-cat '), 7)
        self.assertEqual(rows.count('data-region='), len(facts))
        sheets = bg.render_fiches(facts, ROOT)
        for c in facts:
            self.assertIn(f'href="#{bg.fiche_id(c)}"', rows)
            self.assertEqual(sheets.count(f'id="{bg.fiche_id(c)}"'), 1)
        self.assertIn("Ce qui s'est passé", sheets)

    def test_sheet_escapes_feed_text(self):
        it = item("Israel and Lebanon ceasefire talks", "bbc", 2,
                  "Negotiators <img src=x onerror=alert(1)> from several countries gathered in Geneva on Sunday evening")
        self.assertNotIn("<img src=x", bg.render_fiches(bg.cluster([it]), ROOT))


class Page(unittest.TestCase):
    def test_render_escapes_and_has_six_languages(self):
        it = item("Israel and <script>alert(1)</script> Lebanon ceasefire talks", "bbc", 2)
        facts = bg.select(bg.cluster([it]))
        html = bg.build_body(facts, [it], {"bbc": "ok"}, NOW, ROOT)
        self.assertNotIn("<script>alert", html)
        self.assertIn("&lt;script&gt;", html)
        for lang in bg.LANGS:
            self.assertIn(f'<span lang="{lang}">', html)
        self.assertIn('data-region="mena"', html)
        self.assertIn("/flags/4x3/il.svg", html)
        self.assertIn('data-geo-region="all"', html)

    def test_offline_build_writes_the_page(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / "about").mkdir()
            (root / "about" / "index.html").write_text(
                (ROOT / "about" / "index.html").read_text(encoding="utf-8"), encoding="utf-8")
            self.assertEqual(bg.main(["--root", d, "--offline"]), 0)
            page = (root / "geopolitics" / "index.html").read_text(encoding="utf-8")
            self.assertIn('<link rel="canonical" href="https://manthole.github.io/geopolitics/" />', page)
            self.assertIn('data-fr="Géopolitique :: Manthole — Blog"', page)
            self.assertIn('<script src="/js/geo.js" defer></script>', page)
            self.assertEqual(page.count("<main"), 1)


if __name__ == "__main__":
    unittest.main()
