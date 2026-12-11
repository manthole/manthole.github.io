"""Tests hors ligne du générateur d'actualités : python3 -m unittest scripts/news/test_build_news.py"""
import datetime as dt
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_news as bn  # noqa: E402

NOW = dt.datetime(2026, 11, 5, 20, 0, tzinfo=dt.timezone.utc)
ROOT = Path(__file__).resolve().parents[2]


def rss(*items):
    body = "".join(
        f"<item><title>{t}</title><link>{l}</link><pubDate>{d}</pubDate><description>{s}</description></item>"
        for t, l, d, s in items)
    return f'<?xml version="1.0"?><rss version="2.0"><channel><title>x</title>{body}</channel></rss>'.encode()


def item(title, source, day, zero=False, attack=True, url=None):
    url = url or f"https://{source}.example/{abs(hash((title, source))) % 10**8}"
    return {"id": bn.hashlib.sha1(url.encode()).hexdigest()[:16], "title": title, "url": url, "source": source,
            "date": dt.datetime(2026, 11, day, 12, tzinfo=dt.timezone.utc).isoformat(), "zero_day": zero, "attack": attack}


class Feeds(unittest.TestCase):
    def test_rss_classification(self):
        data = rss(
            ("Zyxel fixes zero-day exploited to hack 1,000 switches", "https://a.example/1", "Wed, 04 Nov 2026 15:58:19 -0500", "x"),
            ("Ransomware gang hits hospital chain", "https://a.example/2", "Wed, 04 Nov 2026 10:00:00 +0000", ""),
            ("Cyberattaque contre les frigos de l'EFS", "https://a.example/3", "Thu, 05 Nov 2026 16:36:51 +0000", ""),
            ("New AI feature for developers", "https://a.example/4", "Wed, 04 Nov 2026 10:00:00 +0000", "productivity"),
            ("Weekly Recap: breach, ransomware and more", "https://a.example/5", "Wed, 04 Nov 2026 10:00:00 +0000", ""),
        )
        got = {x["url"]: x for x in bn.items_from_feed({"id": "bleeping"}, data, NOW)}
        self.assertTrue(got["https://a.example/1"]["zero_day"])
        self.assertTrue(got["https://a.example/2"]["attack"])
        self.assertTrue(got["https://a.example/3"]["attack"], "titre français")
        self.assertNotIn("https://a.example/4", got, "hors sujet")
        self.assertNotIn("https://a.example/5", got, "récapitulatif exclu")

    def test_atom(self):
        data = (b'<?xml version="1.0"?><feed xmlns="http://www.w3.org/2005/Atom"><entry><title>Data breach at Acme</title>'
                b'<link rel="alternate" href="https://b.example/x"/><updated>2026-11-04T10:00:00Z</updated></entry></feed>')
        got = bn.items_from_feed({"id": "record"}, data, NOW)
        self.assertEqual(got[0]["url"], "https://b.example/x")

    def test_hostile_feed(self):
        data = rss(
            ("&lt;script&gt;alert(1)&lt;/script&gt; ransomware", "javascript:alert(1)", "Wed, 04 Nov 2026 10:00:00 +0000", ""),
            ("Breach with quote", 'https://c.example/"onmouseover="x', "Wed, 04 Nov 2026 10:00:00 +0000", ""),
            ("Ransomware from the future", "https://c.example/f", "Wed, 04 Nov 2027 10:00:00 +0000", ""),
            ("Ransomware with bad date", "https://c.example/d", "pas une date", ""),
        )
        self.assertEqual(bn.items_from_feed({"id": "thn"}, data, NOW), [], "liens dangereux, dates futures ou invalides rejetés")
        bomb = b'<?xml version="1.0"?><!DOCTYPE r [<!ENTITY a "aaaa"><!ENTITY b "&a;&a;">]><rss><channel><item><title>&b;</title></item></channel></rss>'
        with self.assertRaises(ValueError):
            bn.parse_feed(bomb)

    def test_merge_prunes_and_validates(self):
        old = item("Old ransomware", "thn", 1)
        old["date"] = "2024-01-01T00:00:00+00:00"
        bad = {"id": "x", "title": "t", "url": "javascript:1", "source": "thn", "date": "2026-11-01T00:00:00+00:00", "zero_day": False, "attack": True}
        new = item("Fresh ransomware", "thn", 4)
        merged = bn.merge([old, bad, new], [new], NOW)
        self.assertEqual([x["title"] for x in merged], ["Fresh ransomware"])


class Clustering(unittest.TestCase):
    def test_same_story_grouped(self):
        items = [
            item("Zyxel fixes zero-day exploited to hack nearly 1,000 network switches", "bleeping", 4, zero=True),
            item("Zyxel Patches Actively Exploited Zero-Day in Network Switches", "thn", 4, zero=True),
            item("Apple fixes WebKit bug in Safari", "securityweek", 4),
            item("Apple pays record bug bounty", "record", 3),
            item("Amadeus breach: more Asian airlines notify passengers", "record", 4),
            item("Japanese airline confirms Amadeus incident", "bleeping", 5),
            item("Attackers exploit CVE-2026-111357 in Ivanti gateways", "thn", 2),
            item("Ivanti Connect Secure flaw CVE-2026-111357 under attack", "securityweek", 3),
        ]
        clusters = bn.cluster(items)
        sizes = sorted((len(c["sources"]), c["lead"]["title"][:10]) for c in clusters)
        by_lead = {c["lead"]["title"].split()[0]: len(c["sources"]) for c in clusters}
        self.assertEqual(by_lead.get("Zyxel"), 2, sizes)
        self.assertEqual(sum(1 for c in clusters if c["lead"]["title"].startswith("Apple")), 2, "deux sujets Apple distincts")
        self.assertTrue(any(len(c["sources"]) == 2 and "Amadeus" in c["lead"]["title"] + " ".join(s["title"] for s in c["sources"]) for c in clusters), sizes)
        self.assertTrue(any(len(c["sources"]) == 2 and "CVE-2026-111357" in c["lead"]["title"] for c in clusters), sizes)
        self.assertEqual(len(clusters[0]["sources"]), 2, "les sujets multi-sources en premier")

    def test_common_word_does_not_merge(self):
        # trouvé sur l'aperçu : « network » rapprochait à tort deux sujets sans rapport
        items = [
            item("Zyxel fixes zero-day exploited to hack nearly 1,000 network switches", "bleeping", 4, zero=True),
            item("Zyxel Patches Actively Exploited Zero-Day in Network Switches", "thn", 4, zero=True),
            item("Ransomware attack disrupts Jaguar dealer network across Europe", "bleeping", 1),
            item("Jaguar Dealer Network Hit by Ransomware, Systems Offline", "thn", 1),
        ]
        clusters = bn.cluster(items, max_gap_days=14)
        self.assertEqual(sorted(len(c["sources"]) for c in clusters), [2, 2], [c["lead"]["title"] for c in clusters])

    def test_entities(self):
        self.assertIn("dreamhost", bn.entities("DreamHost confirms breach of support systems"))
        self.assertIn("efs", bn.entities("Cyberattaque contre les frigos de l'EFS : le plasma visé"))
        self.assertNotIn("network", bn.entities("Zyxel Patches Actively Exploited Zero-Day in Network Switches"))
        self.assertIn("zyxel", bn.entities("Attackers hit Zyxel switches"))
        self.assertIn("zyxel", bn.entities("Zyxel fixes zero-day exploited to hack switches"), "premier mot d'un titre en phrase")
        self.assertEqual(bn.entities("Zyxel Patches Actively Exploited Zero-Day"), set(), "Title Case : rien, et surtout pas zero-day")

    def test_cross_language(self):
        items = [item("Zyxel fixes zero-day exploited to hack nearly 1,000 network switches", "bleeping", 4, zero=True),
                 item("Zyxel : une faille zero-day exploitée sur des commutateurs", "zataz", 4, zero=True)]
        self.assertEqual(len(bn.cluster(items)), 1, "même sujet en français et en anglais")
        same_lang = [item("Apple fixes WebKit bug in Safari", "securityweek", 4), item("Apple pays record bug bounty", "record", 4)]
        self.assertEqual(len(bn.cluster(same_lang)), 2)

    def test_real_titles_from_first_run(self):
        # titres réels du 5 novembre 2026 : un titre en phrase suffit à reconnaître le nom propre
        items = [item("Zyxel Switch Hacks Blamed on Patched Flaw Actually Exploited a Zero-Day", "securityweek", 5, zero=True),
                 item("Zyxel GS1900 Patch Fails to Block Zero-Day Exploit Allowing Root Command Execution", "thn", 5, zero=True),
                 item("Zyxel fixes zero-day exploited to hack nearly 1,000 network switches", "bleeping", 4, zero=True),
                 item("Siemens IoT2050 flaw exploited to plant backdoors", "thn", 3)]
        self.assertEqual(sorted(len(c["sources"]) for c in bn.cluster(items)), [1, 3])

    def test_cti_reports_skipped(self):
        self.assertIsNone(bn.classify("certfr-cti", "Panorama de la cybermenace 2025 (11 mars 2026)", "", "https://x/cti/1"))
        self.assertIsNotNone(bn.classify("certfr-cti", "Ciblage d'entités françaises par Turla", "", "https://x/cti/2"))
        old = item("Panorama de la cybermenace 2025", "certfr-cti", 2)
        self.assertEqual(bn.merge([old], [], NOW), [], "règle appliquée aussi à l'archive")

    def test_zero_day_alone_does_not_merge(self):
        items = [item("Apple fixes zero-day exploited in attacks", "bleeping", 4, zero=True),
                 item("Chrome zero-day exploited in the wild", "record", 4, zero=True)]
        self.assertEqual(len(bn.cluster(items)), 2)

    def test_far_apart_not_grouped(self):
        items = [item("Amadeus breach disclosed", "record", 1), item("Amadeus breach disclosed", "thn", 1)]
        items[1]["date"] = "2026-09-01T00:00:00+00:00"
        self.assertEqual(len(bn.cluster(items, max_gap_days=7)), 2)


class Page(unittest.TestCase):
    def test_render_escapes_and_no_lang_on_titles(self):
        x = item('<img src=x onerror=alert(1)> "ransomware"', "thn", 4)
        html = bn.render_clusters(bn.cluster([x]), 10, "vide", "empty")
        self.assertNotIn("<img", html)
        self.assertIn("&lt;img", html)
        self.assertNotIn('<span class="news-title" lang', html)

    def test_kev(self):
        kev = {"vulnerabilities": [
            {"cveID": "CVE-2026-0001", "vendorProject": "Acme", "product": "Gate", "vulnerabilityName": "Acme <b>RCE</b>",
             "dateAdded": "2026-11-03", "knownRansomwareCampaignUse": "Known"},
            {"cveID": "CVE-2025-0002", "vendorProject": "Old", "product": "X", "vulnerabilityName": "old",
             "dateAdded": "2025-01-03", "knownRansomwareCampaignUse": "Unknown"},
            {"cveID": "pas-un-cve", "vendorProject": "Evil", "product": "X", "vulnerabilityName": "x", "dateAdded": "2026-11-04"},
        ]}
        html = bn.render_kev(kev, NOW)
        self.assertIn("CVE-2026-0001", html)
        self.assertNotIn("CVE-2025-0002", html)
        self.assertNotIn("pas-un-cve", html)
        self.assertIn("&lt;b&gt;RCE", html)
        self.assertIn("news-badge--ransom", html)

    def test_offline_build(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            (tmp / "about").mkdir()
            shutil.copy(ROOT / "about" / "index.html", tmp / "about" / "index.html")
            self.assertEqual(bn.main(["--root", str(tmp), "--offline"]), 0)
            page = (tmp / "news" / "index.html").read_text(encoding="utf-8")
            self.assertIn("Content-Security-Policy", page, "gabarit du site avec sa CSP")
            self.assertIn('<link rel="canonical" href="https://manthole.github.io/news/" />', page)
            self.assertNotIn("style=", page)
            archive = json.loads((tmp / "data" / "news-archive.json").read_text())
            self.assertEqual(archive["items"], [])


class Fiches(unittest.TestCase):
    def test_playbooks_complete_and_techniques_real(self):
        techs = bn.fx.ref()["techniques"]
        for kind in bn.fx.KINDS:
            pb = bn.fx.PLAYBOOKS[kind]
            self.assertTrue(all(pb["label"]) and all(pb["phrase"]) and all(pb["def"]), kind)
            self.assertGreaterEqual(len(pb["phases"]), 4, kind)
            self.assertEqual(len(pb["protect"]), 3, kind)
            for tfr, ten, xfr, xen, ids in pb["phases"]:
                self.assertTrue(tfr and ten and xfr and xen, kind)
                for t in ids:
                    self.assertIn(t, techs, f"{kind} : {t} absent du référentiel MITRE ATT&CK")

    def test_kind_detection(self):
        cases = {
            "Synology NAS Devices Targeted in Ransomware Attacks Exploiting Patched DSM Flaw": "ransomware",
            "Russian state-linked hackers target iPhone, Android devices in zero-click espionage campaign": "espionage",
            "Cyberattaque contre les frigos de l'EFS : le plasma visé": "ot",
            "NIKKE PC game launcher hacked to spread remote access, data-stealing malware": "supply_chain",
            "Pro-Russian hacktivists claim DDoS attacks on French city websites": "ddos",
            "Microsoft 365 phishing kit bypasses MFA with adversary-in-the-middle proxy": "phishing",
            "DigiCert data breach exposes customer information, identity documents": "breach",
            "Zyxel fixes zero-day exploited to hack nearly 1,000 network switches": "exploit",
            "Lazarus hackers steal $40 million from crypto exchange": "crypto",
            "Acme confirms incident": "intrusion",
            "Attackers Exploit Critical Siemens IoT2050 Flaw to Plant Remote Command Backdoors": "exploit",
        }
        for title, kind in cases.items():
            self.assertEqual(bn.fx.rank_kinds(bn.fx.kind_scores(title))[0], kind, title)
        # le résumé compte moins que le titre, mais apparaît en type secondaire
        self.assertEqual(bn.fx.rank_kinds(bn.fx.kind_scores("Acme patches flaw", "used by ransomware gangs")), ["exploit", "ransomware"])

    def test_actor_sets_kind(self):
        x = bn.normalise(item("Ciblage et compromission d'entités françaises au moyen du mode opératoire d'attaque Turla", "certfr-cti", 4))
        self.assertEqual(bn.cluster([x])[0]["kinds"][0], "espionage")
        y = bn.normalise(item("Hôpital régional : Qilin revendique l'attaque", "zataz", 4))
        self.assertEqual(bn.cluster([y])[0]["kinds"][0], "ransomware")

    def test_actors(self):
        found = lambda t: [a["name"] for _, a in bn.fx.find_actors([t])]
        self.assertIn("APT29", found("APT29-Linked Hackers Hijack Web Analytics Script"))
        self.assertIn("Turla", found("Ciblage d'entités françaises par Turla"))
        self.assertEqual(found("Google removes apps from Play Store after Snake game scam"), [], "mots courants ignorés")
        self.assertEqual(found("turla in lowercase is not a match"), [])

    def _fiche(self, title, kev=None):
        x = item(title, "thn", 4, zero=True)
        x["cves"] = ["CVE-2026-0001"]
        x["actors"] = ["G0016"]
        c = bn.cluster([bn.normalise(x)])[0]
        return bn.render_fiche("f-" + x["id"], c, bn.kev_index(kev))

    def test_render_fiche(self):
        kev = {"vulnerabilities": [{"cveID": "CVE-2026-0001", "vendorProject": "Acme<script>", "product": "Gate",
                                    "vulnerabilityName": "x", "dateAdded": "2026-11-03", "knownRansomwareCampaignUse": "Known",
                                    "shortDescription": "<img src=x onerror=alert(1)>", "requiredAction": "patch", "dueDate": "2026-11-24"}]}
        html = self._fiche('<img src=x onerror=alert(1)> Ransomware hits "Acme"', kev)
        self.assertNotIn("<img", html)
        self.assertNotIn("<script", html)
        self.assertNotIn("style=", html)
        self.assertIn('class="fiche fiche--ransomware"', html)
        self.assertEqual(html.count('class="chain__step"'), 6)
        self.assertIn("attack.mitre.org/techniques/T1486", html)
        self.assertIn("APT29", html, "groupe retrouvé par son identifiant")
        self.assertIn("y compris par des rançongiciels", html)
        self.assertNotIn('<h3 class="fiche__title" id="f-', html.split("lang=")[0] + "x", "titre sans attribut lang")
        kev_html = bn.render_kev_fiche("k-cve-2026-0001", kev["vulnerabilities"][0], [])
        self.assertNotIn("<img", kev_html)
        self.assertIn("24/11/2026", kev_html)

    def test_names_skip_sentence_start(self):
        x = item("Hôpital régional : le rançongiciel Qilin revendique l'attaque", "zataz", 4)
        c = bn.cluster([bn.normalise(x)])[0]
        html = bn.render_fiche("f-x", c, {})
        self.assertNotIn("Hôpital", html.split("Noms cités")[-1].split("</dd>")[0] if "Noms cités" in html else "")
        self.assertIn("Qilin", html)

    def test_normalise_cleans_archive(self):
        x = item("Acme ransomware", "thn", 4)
        x.update({"kinds": {"evil": 9}, "cves": ["<b>"], "actors": ["<script>"]})
        y = bn.normalise(x)
        self.assertEqual(y["kinds"], {"ransomware": 3})
        self.assertEqual(y["cves"], [])
        self.assertEqual(y["actors"], [])

    def test_page_with_fiches(self):
        now = NOW
        items = [bn.normalise(item("Zyxel fixes zero-day exploited to hack switches", "bleeping", 4, zero=True))]
        fiches = {}
        body = bn.build_body(items, None, [], {}, now, fiches)
        self.assertEqual(len(fiches), 1)
        fid = next(iter(fiches))
        self.assertIn(f'href="#{fid}"', body)
        page = bn.retarget((ROOT / "about" / "index.html").read_text(encoding="utf-8"), body, bn.render_fiches(fiches, None, items))
        self.assertIn(f'id="{fid}"', page)
        self.assertIn('<script src="/js/news.js" defer></script>', page)
        self.assertNotIn("style=", page)


class Home(unittest.TestCase):
    def test_home_block(self):
        items = [bn.normalise(item('Zyxel <b>fixes</b> zero-day exploited to hack switches', "bleeping", 4, zero=True)),
                 bn.normalise(item("Qilin ransomware hits hospital", "zataz", 4))]
        fiches, top = {}, []
        bn.build_body(items, None, [], {}, NOW, fiches, top)
        html = bn.render_home(top)
        self.assertNotIn("<b>", html)
        for c in top:
            fid = "f-" + c["lead"]["id"]
            self.assertIn(f"/news/#{fid}", html)
            self.assertIn(fid, fiches, "le lien de l'accueil ouvre une fiche qui existe")
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp) / "index.html"
            home.write_text("<p>a</p><!-- news:home --><p>ancien</p><!-- /news:home --><p>b</p>", encoding="utf-8")
            self.assertTrue(bn.update_home(home, html))
            out = home.read_text(encoding="utf-8")
            self.assertNotIn("ancien", out)
            self.assertTrue(out.startswith("<p>a</p><!-- news:home --><ol") and out.endswith("<!-- /news:home --><p>b</p>"))
            self.assertFalse(bn.update_home(home, ""), "encart vide : l'accueil garde son texte")
        self.assertIn("<!-- news:home -->", (ROOT / "index.html").read_text(encoding="utf-8"), "balises présentes sur l'accueil")


class France(unittest.TestCase):
    def test_detection(self):
        oui_grand_compte = {
            "Intermarché victime d'une fuite de données après une cyberattaque": "Intermarché",
            "Cyberattack on French bank BRED exposes customer data, disrupts transactions": "BRED",
            "French Telecom Firm Bouygues Says Data Breach Affects 6.4M Customers": "Bouygues",
            "Data Breach at La Poste Subsidiary Maileva Affects 22 Million People in France": "Groupe La Poste",
            "Cyberattaques contre le fisc : la CNIL dénonce les faiblesses de Bercy": "Finances publiques",
            "Le ministère de l'Éducation nationale ciblé par une attaque": "Éducation nationale",
            "Orange says cyberattack disrupted services, no customer data stolen": "Orange",
            "Free Mobile : fuite de données chez l'opérateur": "Free",
            "Thales confirms data leak after ransomware gang claims attack": "Thales",
        }
        for titre, org in oui_grand_compte.items():
            self.assertIn(org, bn.fr.organisations(titre), titre)
        oui_autre = ["Cyberattack disrupts blood storage refrigeration systems in France",
                     "Un hôpital de Cannes victime d'une cyberattaque",
                     "La mairie de Saint-Nazaire victime d'un rançongiciel",
                     "macompta.fr victime d'une cyberattaque",
                     "Pro-Russian hacktivists launch DDoS attacks on French government websites"]
        for titre in oui_autre:
            self.assertEqual(bn.fr.match(titre), ([], True), titre)
        non = ["Orange Cyberdefense report: ransomware victims up 30% in Europe",
               "Orange Belgium data breach impacts 850,000 customers",
               "Orange County hospital hit by ransomware",
               "Thales researchers uncover new Chinese espionage campaign",
               "Free tool helps defenders detect ransomware",
               "Ransomware gang threatens to leak data stolen from Suez Canal Authority",
               "Da Vinci ransomware decryptor released",
               "CAF Champions League site hacked",
               "French police arrest teen suspected of hacking federation databases",
               "Ransomware attacks on French companies rose 20% in 2026, report says",
               "Des hôpitaux américains paralysés par un rançongiciel",
               "Un CHU belge victime d'un rançongiciel",
               "La Commission européenne victime d'une cyberattaque",
               "Cyberattaques : le modèle ouvert Kimi K3.1 Pro rivalise avec Claude Mythos 5",
               "Les cyberattaques paralysent les usines et perturbent les opérations financières en Asie",
               "Paris Hilton deepfake used in crypto scam",
               "Microsoft Store App Found Delivering Vinci RAT Capable of Remote System Control",
               "NIS 2 et DORA : un accord parlementaire débloque la transposition française"]
        for titre in non:
            self.assertEqual(bn.fr.match(titre), ([], False), titre)

    def test_sources_francaises(self):
        url = "https://www.lemagit.fr/x"
        self.assertIsNone(bn.classify("lemagit", "Cyberhebdo du 5 décembre : 12 cyberattaques dans le monde", "", url),
                          "récapitulatif hebdomadaire écarté")
        self.assertIsNotNone(bn.classify("lmi", "Le ministère de l'Éducation nationale ciblé par une attaque", "", url))
        self.assertIsNotNone(bn.classify("lmi", "La commune de Vannes victime d'une attaque informatique", "", url))
        self.assertEqual(bn.FR_ONLY, {"lmi", "lemagit"})

    def section(self, body):
        import re
        m = re.search(r'<section class="news-section news-section--fr" id="en-france">(.*?)</section>', body, re.S)
        self.assertIsNotNone(m, "section « En France » présente")
        return m.group(1)

    def test_section(self):
        import re
        items = [bn.normalise(x) for x in [
            item("Cyberattack on French bank BRED exposes customer data, disrupts transactions", "record", 3),
            item("BRED : fuite de données clients après une cyberattaque", "zataz", 3),
            item("La BRED confirme une cyberattaque et le vol de données de clients", "lmi", 4),
            item("Un hôpital de Cannes victime d'une cyberattaque", "lmi", 2),
            item("French retailer Decathlon discloses data breach at a third-party provider", "bleeping", 2),
            item("Orange Belgium data breach impacts 850,000 customers", "bleeping", 4),
            item("Cyberattaques : le modèle ouvert Kimi K3.1 Pro rivalise avec Claude Mythos 5", "lmi", 4),
            item("Intermarché victime d'une fuite de données", "zataz", 1, attack=True),
        ]]
        items[-1]["date"] = (NOW - dt.timedelta(days=bn.FR_DAYS + 5)).isoformat()  # trop ancien
        fiches = {}
        body = bn.build_body(items, None, [], {}, NOW, fiches, [])
        fr = self.section(body)
        big, other = fr.split('class="news-subtitle"')[1:3]
        # grands comptes : BRED (3 sources regroupées, étiquette), puis Decathlon (plus ancien)
        self.assertIn('<span class="news-org">BRED</span>', big)
        self.assertIn('<span lang="fr">3 sources</span>', big)
        self.assertLess(big.index("BRED"), big.index("Decathlon"), "les plus récents d'abord")
        self.assertEqual(big.count('<li class="news-row'), 2, "« French » ne relie pas BRED et Decathlon")
        self.assertIn("Cannes", other)
        self.assertNotIn("Cannes", big)
        for absent in ("Orange Belgium", "Kimi", "Intermarché"):
            self.assertNotIn(absent, fr)
        # la presse française ne nourrit que la section « En France »
        hors_fr = body.replace(fr, "")
        self.assertNotIn("Kimi", hors_fr)
        self.assertNotIn("Cannes", hors_fr)
        self.assertIn("Orange Belgium", hors_fr, "les autres sections ne changent pas")
        # recherche : filtre rapide « France » et mots en 6 langues sur chaque ligne
        self.assertIn('news-chip--fr', body)
        self.assertIn("frankreich", re.search(r'data-q="([^"]*bred[^"]*)"', fr).group(1))
        self.assertIn("Le Monde Informatique", body)
        self.assertIn('>LeMagIT</a> (<span lang="fr">section « En France »</span>', body)
        # langues
        html = body + bn.render_fiches(fiches, None, items)
        counts = {x: len(re.findall(f'lang="{x}"', html)) for x in bn.LANGS}
        self.assertEqual(len(set(counts.values())), 1, counts)
        self.assertIn('<span lang="de">In Frankreich</span>', fr)
        self.assertIn('<span lang="ru">Во Франции</span>', fr)

    def test_regroupement_et_titres(self):
        import re
        items = [bn.normalise(x) for x in [
            item("Cyberattaque contre les frigos de l'EFS : le plasma visé", "zataz", 3),
            item("Cyberattack Hits French Blood Bank Site but No Blood Products Are Compromised", "securityweek", 3),
            item("France blames Iran for fridge cyberattacks, says some caused fires", "record", 1),
            item("France blames Iranian hackers for supermarket attacks that sparked fires", "securityweek", 1),
            item("NoName vise Free, La Poste Mobile et Danfoss", "zataz", 1),
            item("Cyberattaque Maileva, 22 millions de personnes touchées", "zataz", 4, attack=True),
            # classé « attaque » d'après son résumé seulement : sans grand compte, il ne passe pas
            item("Grenoble : un accès à un pare-feu Fortinet mis en vente", "zataz", 2),
        ]]
        big, other = bn.france_clusters(items, NOW)
        efs = [c for c in big if "EFS" in c["orgs"]]
        self.assertEqual(len(efs), 1, "EFS et « French blood bank » : un seul sujet")
        self.assertEqual(len(efs[0]["sources"]), 2)
        self.assertEqual(len(other), 1, "les deux titres « France blames Iran… » forment un seul sujet")
        poste = [c for c in big if "Groupe La Poste" in c["orgs"]]
        self.assertEqual(len(poste), 2, "deux incidents de La Poste à 3 jours d'écart restent séparés")
        self.assertFalse(any("Grenoble" in c["lead"]["title"] for c in other))

    def test_section_vide(self):
        body = bn.build_body([], None, [], {}, NOW, {}, [])
        fr = self.section(body)
        self.assertIn("Aucune attaque contre un grand compte français", fr)
        self.assertNotIn("news-chip--fr", body, "pas de filtre France sans sujet")


class Langues(unittest.TestCase):
    def test_catalogue_couvre_les_fiches(self):
        cat = bn.catalog()
        for kind in bn.fx.KINDS:
            pb = bn.fx.PLAYBOOKS[kind]
            textes = [pb["def"][0]] + [p[0] for p in pb["phases"]] + [p[2] for p in pb["phases"]] + [x[0] for x in pb["protect"]]
            for fr in textes:
                self.assertIn(fr, cat, f"{kind} : traduction manquante pour « {fr[:50]} »")
                self.assertTrue(all(cat[fr].get(x) for x in bn.XL), fr)
            for x in bn.XL:
                self.assertTrue(bn.fx.kind_text(kind, x, 0) and bn.fx.kind_text(kind, x, 1))

    def test_cinq_langues_partout(self):
        import re
        items = [bn.normalise(item("Qilin ransomware hits hospital", "zataz", 4)),
                 bn.normalise(item("Qilin ransomware gang claims hospital attack", "bleeping", 4))]
        fiches, top = {}, []
        body = bn.build_body(items, None, [], {}, NOW, fiches, top)
        html = body + bn.render_fiches(fiches, None, items) + bn.render_home(top)
        counts = {x: len(re.findall(f'lang="{x}"', html)) for x in bn.LANGS}
        self.assertEqual(len(set(counts.values())), 1, counts)
        self.assertIn("Am 4. November 2026 berichten 2 Medien", html)
        self.assertIn("El 4 de noviembre de 2026, 2 medios", html)
        self.assertIn("Em 4 de novembro de 2026, 2 meios de comunicação", html)
        self.assertIn('<span lang="de">2 Quellen</span>', html)
        self.assertIn("Typischer Ablauf: Erstzugriff → ", html)

    def test_traduction_echappee(self):
        out = bn.L(bn.e("Choix du maillon faible"), "Weak link")
        self.assertIn('<span lang="es">Elección del eslabón débil</span>', out)
        self.assertIn('<span lang="de">Präparierter Code</span>', bn.L(bn.e("Code piégé"), "Poisoned code"))
        self.assertIn('<span lang="pt">inconnu</span>', bn.L("inconnu", "inconnu"), "repli sur l'anglais")


if __name__ == "__main__":
    unittest.main()
