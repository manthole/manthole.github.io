"""Repère, d'après le seul titre, les sujets qui touchent la France (section « En France » de la page Actus).

Deux niveaux :
1. les grands comptes : une liste choisie de grandes organisations françaises (CAC 40 / SBF 120,
   banques, assurances et mutuelles, opérateurs, distribution, transport, énergie, défense,
   grands organismes publics). Le nom suffit : « Bouygues Telecom data breach » est retenu ;
2. les autres organisations en France : le titre cite la France (France, French, français…,
   une grande ville ou une région), ou, dans un titre en français, un mot de la sphère publique
   française (mairie, hôpital, CHU, ministère…) sans mention d'un autre pays.

C'est volontairement prudent : mieux vaut rater un sujet que d'en afficher un qui ne concerne
pas la France. Les noms ambigus sont bornés (Orange sans Orange Cyberdefense ni les filiales
étrangères, Free seulement comme opérateur, Suez sans le canal, Vinci sans Léonard…).
Aucune dépendance : bibliothèque standard seulement.
"""
import re
import unicodedata


def plain(s):
    """Titre sans accents ni apostrophes typographiques ; la casse est conservée."""
    s = unicodedata.normalize("NFKD", str(s)).replace("’", "'").replace("ʼ", "'")
    return "".join(ch for ch in s if not unicodedata.combining(ch))


# (nom affiché, motif sur le titre sans accents, motif sensible à la casse ?)
# Sensible à la casse pour les noms qui sont aussi des mots courants ou des sigles.
_ORGS = [
    # banques, assurances, mutuelles
    ("BNP Paribas", r"\bBNP\b", True),
    ("Société Générale", r"\bSociete Generale\b|\bSocGen\b", False),
    ("Crédit Agricole", r"\bCredit Agricole\b|\bLCL\b", False),
    ("Crédit Mutuel", r"\bCredit Mutuel\b|\bArkea\b", False),
    ("Groupe BPCE", r"\bBPCE\b|\bNatixis\b", False),
    ("BRED", r"\bBRED\b|\bBred Banque\b", True),
    ("Banque Populaire", r"\bBanque Populaire\b", False),
    ("Caisse d'Épargne", r"\bCaisse d'Epargne\b", False),
    ("La Banque Postale", r"\bBanque Postale\b", False),
    ("Banque de France", r"\bBanque de France\b|\bBank of France\b", False),
    ("Boursorama", r"\bBoursorama\b|\bBoursoBank\b", False),
    ("Bpifrance", r"\bBpifrance\b", False),
    ("AXA", r"\bAXA\b|\bAxa\b", True),
    ("CNP Assurances", r"\bCNP Assurances\b", False),
    ("Groupama", r"\bGroupama\b", False),
    ("MAIF", r"\bMAIF\b", True),
    ("MACIF", r"\bMACIF\b|\bMacif\b", True),
    ("MAAF", r"\bMAAF\b", True),
    ("Covéa", r"\bCovea\b", False),
    ("Matmut", r"\bMatmut\b", False),
    ("AG2R La Mondiale", r"\bAG2R\b", False),
    ("Malakoff Humanis", r"\bMalakoff Humanis\b", False),
    ("Harmonie Mutuelle", r"\bHarmonie Mutuelle\b", False),
    ("MGEN", r"\bMGEN\b", True),
    ("Viamedis", r"\bViamedis\b", False),
    ("Almerys", r"\bAlmerys\b", False),
    ("Worldline", r"\bWorldline\b", False),
    # opérateurs télécoms et médias
    ("Orange", r"\bOrange\b(?![\s-](?:Cyber[Dd]efen[cs]e|County|Tsai|Belgi|Polska|Romania|Roumanie|Espa|Spain|"
               r"Slovensko|Moldova|Egypt|Jordan|Maroc|Morocco|Tunisie|Cote|Cameroun|Senegal|Mali|Madagascar|"
               r"Botswana|Liberia|Sierra|Guinee|Burkina|RDC|Congo|Middle|Africa|Afrique|Luxembourg|Suisse))", True),
    ("SFR", r"\bSFR\b|\bAltice France\b", True),
    ("Bouygues", r"\bBouygues\b", False),
    ("Free", r"\bFree Mobile\b|\bFreebox\b|\bIliad\b|\bFree (?:ISP|[Tt]elecom|operator|subscribers|customers)\b|"
             r"\b(?:operateur|abonnes(?: de)?|chez|clients(?: de)?) Free\b", True),
    ("Canal+", r"\bCanal\+|\bCanal Plus\b", False),
    ("TF1", r"\bTF1\b", True),
    ("France Télévisions", r"\bFrance Televisions\b", False),
    ("Radio France", r"\bRadio France\b", False),
    ("Vivendi", r"\bVivendi\b", False),
    ("Publicis", r"\bPublicis\b", False),
    ("Ubisoft", r"\bUbisoft\b", False),
    ("AFP", r"\bAFP\b|\bAgence France-Presse\b", True),
    # distribution, luxe, grande consommation
    ("Carrefour", r"\bCarrefour\b", True),
    ("Auchan", r"\bAuchan\b", False),
    ("Intermarché", r"\bIntermarche\b|\bLes Mousquetaires\b", False),
    ("E.Leclerc", r"\bE\.? ?Leclerc\b|\bLeclerc\b", True),
    ("Système U", r"\bSysteme U\b|\b(?:Super|Hyper|Magasins) U\b|\bCooperative U\b", True),
    ("Groupe Casino", r"\bGroupe Casino\b|\bCasino Group\b|\bCasino Guichard\b", False),
    ("Monoprix", r"\bMonoprix\b", False),
    ("Franprix", r"\bFranprix\b", False),
    ("Decathlon", r"\bDecathlon\b", False),
    ("Fnac Darty", r"\bFnac\b|\bDarty\b", False),
    ("Boulanger", r"\bBoulanger\b", True),
    ("Leroy Merlin", r"\bLeroy Merlin\b", False),
    ("Castorama", r"\bCastorama\b", False),
    ("Cdiscount", r"\bCdiscount\b", False),
    ("Kiabi", r"\bKiabi\b", False),
    ("LVMH", r"\bLVMH\b|\bLouis Vuitton\b", False),
    ("Dior", r"\bDior\b", True),
    ("Chanel", r"\bChanel\b", True),
    ("Kering", r"\bKering\b", False),
    ("L'Oréal", r"\bL'Oreal\b|\bLoreal\b", False),
    ("Danone", r"\bDanone\b", False),
    ("Lactalis", r"\bLactalis\b", False),
    ("Pernod Ricard", r"\bPernod Ricard\b", False),
    ("Sodexo", r"\bSodexo\b", False),
    ("Accor", r"\bAccor\b", True),
    # transport et logistique
    ("SNCF", r"\bSNCF\b|\bOuigo\b|\bTGV\b", True),
    ("RATP", r"\bRATP\b", True),
    ("Air France", r"\bAir France\b", False),
    ("Groupe ADP", r"\bAeroports de Paris\b|\bParis Aeroport\b|\bGroupe ADP\b", False),
    ("Groupe La Poste", r"\bLa Poste\b|\bColissimo\b|\bChronopost\b|\bMaileva\b", False),
    ("CMA CGM", r"\bCMA CGM\b|\bCEVA Logistics\b", False),
    ("Geodis", r"\bGeodis\b", False),
    ("Transdev", r"\bTransdev\b", False),
    ("Keolis", r"\bKeolis\b", False),
    ("Getlink", r"\bGetlink\b|\bEurotunnel\b", False),
    # énergie, eau, industrie, défense
    ("EDF", r"\bEDF\b|\bEnedis\b", True),
    ("Engie", r"\bEngie\b|\bENGIE\b|\bGRDF\b|\bGRTgaz\b", True),
    ("TotalEnergies", r"\bTotalEnergies\b", False),
    ("Veolia", r"\bVeolia\b", False),
    ("Suez", r"\bSuez\b(?![\s-]Canal)(?<!Canal de Suez)", False),
    ("Orano", r"\bOrano\b", False),
    ("Framatome", r"\bFramatome\b", False),
    ("Renault", r"\bRenault\b", False),
    ("Stellantis", r"\bStellantis\b|\bPeugeot\b|\bCitroen\b", False),
    ("Michelin", r"\bMichelin\b", False),
    ("Valeo", r"\bValeo\b", False),
    ("Forvia", r"\bForvia\b|\bFaurecia\b", False),
    ("Saint-Gobain", r"\bSaint-Gobain\b", False),
    ("Schneider Electric", r"\bSchneider Electric\b", False),
    ("Legrand", r"\bLegrand\b", True),
    ("Air Liquide", r"\bAir Liquide\b", False),
    ("Arkema", r"\bArkema\b", False),
    ("Alstom", r"\bAlstom\b", False),
    ("Vinci", r"(?<!da )(?<!Da )\bVinci\b", True),
    ("Eiffage", r"\bEiffage\b", False),
    ("Sanofi", r"\bSanofi\b", False),
    ("Servier", r"\bServier\b", False),
    ("Cegedim", r"\bCegedim\b", False),
    ("Doctolib", r"\bDoctolib\b", False),
    ("Naval Group", r"\bNaval Group\b", False),
    ("Safran", r"\bSafran\b", True),
    ("Dassault", r"\bDassault\b", False),
    ("MBDA", r"\bMBDA\b", True),
    ("KNDS", r"\bKNDS\b|\bNexter\b|\bArquus\b", False),
    ("Thales", r"\bThales\b", False),
    ("Airbus", r"\bAirbus\b", False),
    ("Capgemini", r"\bCapgemini\b", False),
    ("Atos", r"\bAtos\b|\bATOS\b|\bEviden\b", True),
    ("Sopra Steria", r"\bSopra Steria\b", False),
    # organismes publics nationaux
    ("France Travail", r"\bFrance Travail\b|\bPole [Ee]mploi\b", False),
    ("Assurance maladie", r"\b[Aa]ssurance [Mm]aladie\b|\bAmeli\b|\bCPAM\b|\bCNAM\b", True),
    ("CAF", r"\bCNAF\b|\bCaisse d'allocations familiales\b|\b(?:[Ll]a|[Ll]es|[Dd]es|[Ll]eur) CAF\b|\bCAF (?:de|du|des)\b|\bFrench family benefits", True),
    ("Urssaf", r"\bURSSAF\b|\bUrssaf\b", True),
    ("Finances publiques", r"\bDGFiP\b|\bFinances publiques\b|\bimpots\.gouv|\bfisc\b|\bBercy\b|\bFICOBA\b|\bFicoba\b|"
                           r"\bFrench (?:tax|finance|economy) (?:authority|agency|office|ministry)\b", False),
    ("ANTS", r"\bANTS\b", True),
    ("Insee", r"\bInsee\b|\bINSEE\b", True),
    ("OFII", r"\bOFII\b", True),
    ("Service-Public.fr", r"\bService-[Pp]ublic\b|\b[Ss]ervice-public\.fr\b|\bFranceConnect\b", True),
    ("AP-HP", r"\bAP-HP\b|\bAPHP\b", True),
    ("EFS", r"\bEFS\b|\bEtablissement [Ff]rancais du [Ss]ang\b|\bFrench [Bb]lood (?:[Ee]stablishment|[Ss]ervice|[Aa]gency|[Bb]ank)\b", True),
    ("DGAC", r"\bDGAC\b", True),
    ("Institut national du cancer", r"\bInstitut [Nn]ational du [Cc]ancer\b|\bINCa\b|\bFrench [Nn]ational [Cc]ancer [Ii]nstitute\b", True),
    ("Éducation nationale", r"\bEducation nationale\b|\bParcoursup\b|\bPronote\b|\bFrench (?:Education|National Education) Ministry\b|\bFrench [Mm]inistry of (?:National )?Education\b", False),
    ("Ministère des Armées", r"\bministere des armees\b|\bFrench (?:Armed Forces|Defen[cs]e) ministry\b|"
                             r"\bFrench ministry of (?:the )?(?:Armed Forces|Defen[cs]e)\b", False),
    ("Ministère de l'Intérieur", r"\bministere de l'interieur\b|\bFrench interior ministry\b|"
                                 r"\bFrench ministry of (?:the )?interior\b|\bBeauvau\b", False),
]
ORGS = [(name, re.compile(rx) if case else re.compile(rx, re.I)) for name, rx, case in _ORGS]

# Organisations de la cybersécurité et du conseil : citées comme auteurs de rapports bien plus
# souvent que comme victimes. Elles ne comptent que si le titre ne ressemble pas à un rapport.
VENDOR_LIKE = {"Thales", "Airbus", "Capgemini", "Atos", "Sopra Steria", "Orange"}
STATS = (r"\breports? (?:says|finds|shows|reveals)\b|\bnew report\b|\bsurvey\b|\bstud(?:y|ies)\b|\bbarometre\b|"
         r"\bpanorama\b|\brapport\b|\betude\b|\bsondage\b|\bstatisti|\bclassement\b|\branking\b")
REPORT = re.compile(STATS + r"|\bresearchers?\b|\bchercheurs?\b|\bfinds\b|\bwarns?\b|\balerte\b|\bpartnership\b|"
                    r"\bpartenariat\b|\bacqui(?:res|sition|ert)\b|\brachat\b|\blaunch(?:es)?\b|\blance\b|\bcontrat\b|\bcontract\b", re.I)
STATS = re.compile(STATS, re.I)

# Nom suivi d'un mot de logiciel malveillant : c'est le nom du maliciel, pas l'organisation (« Vinci RAT »).
MALWARE_NAME = re.compile(r"[\s-]+(?:RAT|malware|stealer|loader|backdoor|trojan|ransomware|botnet|worm|wiper|infostealer)\b", re.I)

# Arrestations, condamnations, démantèlements, textes de loi : utiles, mais ce ne sont pas des attaques subies.
LAW = re.compile(
    r"\bNIS ?2\b|\bDORA\b|\btransposition\b|\bamendes?\b|\bfine[sd]?\b|\bsanctionn|"
    r"\barrest(?:s|ed)?\b|\bsentenced\b|\bcharged\b|\bconvicted\b|\bjailed\b|\bextradit|\bguilty\b|\btakedown\b|"
    r"\bdismantl|\bseiz(?:e|es|ed)\b|\binterpell|\bcondamn|\bmis en examen\b|\bgarde a vue\b|\barrete(?:e|s)?\b|"
    r"\bdemantel|\bproces\b|\bprison\b", re.I)

# Marqueurs forts : la France est citée explicitement (pays, adjectif, grandes villes, régions).
STRONG = re.compile(
    r"\bFrance\b|\bFrench\b|\b[Ff]rancais(?:e|es)?\b|\bHexagone\b|\bhexagona(?:l|le|les|ux)\b|"
    r"\b(?:Paris|Marseille|Lyon|Toulouse|Nantes|Strasbourg|Montpellier|Bordeaux|Lille|Rennes|Grenoble|Rouen|"
    r"Toulon|Dijon|Angers|Reims|Le Havre|Saint-Etienne|Clermont-Ferrand|Limoges|Caen|Amiens|Perpignan|"
    r"Besancon|Mulhouse|Avignon|Poitiers|La Rochelle|Annecy|Cannes|Nimes|Brest|Lorient|Quimper|Vannes|"
    r"Bretagne|Normandie|Occitanie|Hauts-de-France|Ile-de-France|Grand Est|Nouvelle-Aquitaine|"
    r"Auvergne|Provence|Alsace|Corse|Guadeloupe|Martinique|Guyane|Mayotte|La Reunion|Nouvelle-Caledonie|Polynesie)\b|"
    r"\b[a-z0-9][a-z0-9-]*\.(?:gouv\.)?fr\b")  # un site en .fr (macompta.fr, ameli.fr…)
# « Paris » seul est aussi un prénom ou une ville du Texas : exclu dans ces cas
NOT_PARIS = re.compile(r"\bParis (?:Hilton|Texas|TX)\b|\bParis Agreement\b|\bParis Saint-Germain\b|\bPSG\b")

# Marqueurs faibles (titres en français) : vocabulaire des administrations et services publics.
WEAK = re.compile(
    r"\bmairies?\b|\bcommunes?\b|\bcommunaute d'agglomeration\b|\bagglo(?:meration)?\b|\bmetropole\b|"
    r"\bdepartements?\b|\bconseils? (?:departementa|regiona)|\bregion\b|\bprefectures?\b|\bministeres?\b|"
    r"\bcollectivites?\b|\bhopita(?:l|ux)\b|\bCHU\b|\bcentres? hospitaliers?\b|\bcliniques?\b|\bGHT\b|"
    r"\buniversites?\b|\blycees?\b|\bcolleges?\b|\bmutuelles?\b|\bpolice municipale\b|\bgendarmerie\b", re.I)
FR_WORDS = re.compile(r"\b(?:le|la|les|des|une|du|aux|contre|par|chez|dans|apres|victime|cible[es]*)\b", re.I)
# Autres pays (titres en français), pour écarter « hôpitaux américains », « ministère ukrainien »…
ELSEWHERE_FR = re.compile(
    r"\b(?:americain|etats-unis|britannique|royaume-uni|anglais|allemand|allemagne|belge|belgique|suisse|"
    r"luxembourg(?:eois)?|canadien|canada|quebec(?:ois)?|montreal|italien|italie|espagnol|espagne|portugais|portugal|"
    r"neerlandais|pays-bas|ukrainien|ukraine|russe|russie|chinois|chine|japonais|japon|coreen|coree|israelien|israel|"
    r"iranien|iran|indien|inde|australien|australie|polonais|pologne|marocain|maroc|algerien|algerie|tunisien|"
    r"tunisie|senegalais|senegal|ivoirien|cote d'ivoire|camerounais|cameroun|africain|afrique|asie|asiatique|"
    r"bresilien|bresil|mexicain|mexique|turc|turquie|grec|grece|suedois|suede|norvegien|norvege|danois|danemark|"
    r"finlandais|finlande|autrichien|autriche|roumain|roumanie|tcheque|hongrois|europeen|taiwan|singapour|"
    r"vietnam|inde|emirats|saoudien|qatar|egypte|liban|libanais)(?:ne|nes|s|e|es)?\b", re.I)


def organisations(title):
    """Grands comptes cités dans le titre (noms affichés, sans doublon)."""
    t = plain(title)
    found = []
    for name, rx in ORGS:
        if name in found or not any(not MALWARE_NAME.match(t, m.end()) for m in rx.finditer(t)):
            continue
        if name in VENDOR_LIKE and REPORT.search(t):
            continue
        found.append(name)
    return found


def in_france(title):
    """Le titre parle-t-il d'une organisation en France (hors grands comptes) ?"""
    t = plain(title)
    if LAW.search(t) or STATS.search(t):
        return False
    strong = STRONG.search(NOT_PARIS.sub("", t))
    if strong:
        return True
    return bool(WEAK.search(t) and FR_WORDS.search(t) and not ELSEWHERE_FR.search(t))


def match(title):
    """(grands comptes cités, sujet en France) pour un titre."""
    orgs = organisations(title)
    return orgs, bool(orgs) or in_france(title)
