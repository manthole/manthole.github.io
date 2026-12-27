"""Pays et organisations internationales cités dans un titre ou un résumé d'article.

Aucune dépendance. Détection par liste écrite à la main : noms de pays et adjectifs (anglais et
français), capitales et lieux employés pour désigner un État (« Kyiv », « le Kremlin »), quelques
dirigeants et organisations armées très liés à un pays. Les noms ambigus sont écartés ou bornés :
« Georgia » seul (État américain) n'est pas compté, « New Mexico » n'est pas le Mexique, « Indian
Ocean » n'est pas l'Inde, « Latin American » n'est pas américain.

Les dirigeants changent : la liste des personnes sert seulement à rattacher un titre comme
« X says… » à son pays, et un ancien dirigeant reste lié au même pays. À compléter au besoin.

Régions (pour le quota « au moins un fait par région ») :
  eu Europe (Russie, Caucase compris) · mena Moyen-Orient et Afrique du Nord (Turquie comprise)
  af Afrique subsaharienne · as Asie (centrale, du Sud, de l'Est, du Sud-Est)
  na Amérique du Nord (États-Unis, Canada, Groenland) · la Amérique latine et Caraïbes · oc Océanie
"""
import re
import unicodedata
from collections import Counter

REGIONS = ("eu", "mena", "af", "as", "na", "la", "oc")
WORLD = "world"

# ISO | région | noms anglais, lieux, personnes (sensibles à la casse) | adjectifs anglais (pluriel en s accepté)
#     | noms français (sensibles à la casse) | adjectifs français au masculin singulier (féminin et pluriel acceptés)
_TABLE = """
AL|eu|Albania,Tirana|Albanian|Albanie|albanais
AD|eu|Andorra|Andorran|Andorre|andorran
AM|eu|Armenia,Yerevan|Armenian|Arménie,Erevan|arménien
AT|eu|Austria|Austrian|Autriche|autrichien
AZ|eu|Azerbaijan,Baku,Aliyev|Azerbaijani,Azeri|Azerbaïdjan,Bakou|azerbaïdjanais
BY|eu|Belarus,Minsk,Lukashenko|Belarusian|Biélorussie,Bélarus,Loukachenko|biélorusse
BE|eu|Belgium|Belgian|Belgique|belge
BA|eu|Bosnia,Herzegovina,Sarajevo,Republika Srpska|Bosnian|Bosnie,Bosnie-Herzégovine|bosnien
BG|eu|Bulgaria|Bulgarian|Bulgarie|bulgare
HR|eu|Croatia,Zagreb|Croatian|Croatie|croate
CY|eu|Cyprus,Nicosia|Cypriot|Chypre|chypriote
CZ|eu|Czech Republic,Czechia,Prague|Czech|Tchéquie,République tchèque|tchèque
DK|eu|Denmark,Copenhagen|Danish|Danemark,Copenhague|danois
EE|eu|Estonia,Tallinn|Estonian|Estonie|estonien
FI|eu|Finland,Helsinki|Finnish|Finlande|finlandais
FR|eu|France,Elysee,Élysée,Macron|French|France,Élysée,Macron|français
GE|eu|Tbilisi,Georgian Dream|Georgian|Géorgie,Tbilissi|géorgien
DE|eu|Germany,Berlin,Bundestag,Merz|German|Allemagne,Berlin|allemand
GR|eu|Greece,Athens|Greek|Grèce,Athènes|grec,grecque
HU|eu|Hungary,Budapest,Orban,Orbán|Hungarian|Hongrie,Budapest,Orban,Orbán|hongrois
IS|eu|Iceland,Reykjavik|Icelandic|Islande|islandais
IE|eu|Ireland,Dublin|Irish|Irlande,Dublin|irlandais
IT|eu|Italy,Meloni|Italian|Italie,Meloni|italien
XK|eu|Kosovo,Pristina|Kosovar|Kosovo|kosovar
LV|eu|Latvia,Riga|Latvian|Lettonie|letton
LI|eu|Liechtenstein||Liechtenstein|
LT|eu|Lithuania,Vilnius|Lithuanian|Lituanie|lituanien
LU|eu|Luxembourg||Luxembourg|luxembourgeois
MT|eu|Malta,Valletta|Maltese|Malte|maltais
MD|eu|Moldova,Chisinau,Transnistria|Moldovan|Moldavie,Transnistrie|moldave
MC|eu|Monaco|Monegasque|Monaco|monégasque
ME|eu|Montenegro,Podgorica|Montenegrin|Monténégro|monténégrin
NL|eu|Netherlands,Amsterdam|Dutch|Pays-Bas|néerlandais
MK|eu|North Macedonia,Skopje|Macedonian|Macédoine du Nord,Macédoine|macédonien
NO|eu|Norway,Oslo|Norwegian|Norvège|norvégien
PL|eu|Poland,Warsaw|Polish|Pologne,Varsovie|polonais
PT|eu|Portugal,Lisbon|Portuguese|Portugal,Lisbonne|portugais
RO|eu|Romania,Bucharest|Romanian|Roumanie,Bucarest|roumain
RU|eu|Russia,Moscow,Kremlin,Putin,Duma,Lavrov|Russian|Russie,Moscou,Kremlin,Poutine|russe
SM|eu|San Marino||Saint-Marin|
RS|eu|Serbia,Belgrade,Vucic,Vučić|Serbian,Serb|Serbie,Belgrade|serbe
SK|eu|Slovakia,Bratislava,Fico|Slovak|Slovaquie|slovaque
SI|eu|Slovenia,Ljubljana|Slovenian,Slovene|Slovénie|slovène
ES|eu|Spain,Madrid|Spanish,Spaniard|Espagne,Madrid|espagnol
SE|eu|Sweden,Stockholm|Swedish,Swede|Suède,Stockholm|suédois
CH|eu|Switzerland,Bern|Swiss|Suisse,Berne|suisse
UA|eu|Ukraine,Kyiv,Kiev,Zelensky,Zelenskyy,Crimea,Donbas,Donbass,Donetsk,Luhansk,Kharkiv,Odesa,Odessa,Zaporizhzhia,Kherson|Ukrainian|Ukraine,Kiev,Kyiv,Zelensky,Crimée,Donbass|ukrainien
GB|eu|United Kingdom,Britain,Great Britain,UK,England,Scotland,Wales,Northern Ireland,Downing Street,Westminster,Starmer|British,Briton,Scottish,Welsh|Royaume-Uni,Grande-Bretagne,Angleterre,Écosse,Irlande du Nord,Londres|britannique
VA|eu|Vatican,Holy See,Pope|Vatican|Vatican,Saint-Siège,pape|
DZ|mena|Algeria,Algiers,Tebboune|Algerian|Algérie,Alger|algérien
BH|mena|Bahrain,Manama|Bahraini|Bahreïn|bahreïni
EG|mena|Egypt,Cairo,Sisi,Suez Canal|Egyptian|Égypte,Egypte,Le Caire|égyptien
IR|mena|Iran,Tehran,Khamenei,Pezeshkian,Araghchi|Iranian|Iran,Téhéran|iranien
IQ|mena|Iraq,Baghdad,Erbil,Mosul|Iraqi|Irak,Bagdad|irakien
IL|mena|Israel,Tel Aviv,Netanyahu,Knesset,IDF|Israeli|Israël,Israel,Tel-Aviv,Netanyahou|israélien
JO|mena|Jordan,Amman|Jordanian|Jordanie|jordanien
KW|mena|Kuwait|Kuwaiti|Koweït|koweïtien
LB|mena|Lebanon,Beirut,Hezbollah|Lebanese|Liban,Beyrouth,Hezbollah|libanais
LY|mena|Libya,Tripoli,Benghazi,Haftar|Libyan|Libye|libyen
MA|mena|Morocco,Rabat|Moroccan|Maroc,Rabat|marocain
OM|mena|Oman,Muscat|Omani|Oman|omanais
PS|mena|Palestine,Gaza,West Bank,Rafah,Khan Younis,Ramallah,Jenin,Hamas|Palestinian|Palestine,Gaza,Cisjordanie,Hamas|palestinien
QA|mena|Qatar,Doha|Qatari|Qatar,Doha|qatari
SA|mena|Saudi Arabia,Riyadh,Saudi|Saudi|Arabie saoudite,Riyad|saoudien
SY|mena|Syria,Damascus,Aleppo,Idlib,Sharaa|Syrian|Syrie,Damas,Alep|syrien
TN|mena|Tunisia,Tunis|Tunisian|Tunisie,Tunis|tunisien
TR|mena|Turkey,Türkiye,Turkiye,Ankara,Istanbul,Erdogan,Erdoğan|Turkish|Turquie,Ankara,Istanbul,Erdogan|turc,turque
AE|mena|United Arab Emirates,UAE,Abu Dhabi,Dubai|Emirati|Émirats arabes unis,Émirats|émirati
YE|mena|Yemen,Sanaa,Aden,Houthi,Houthis|Yemeni|Yémen,Houthis|yéménite
EH|mena|Western Sahara,Polisario|Sahrawi|Sahara occidental,Polisario|sahraoui
AO|af|Angola,Luanda|Angolan|Angola|angolais
BJ|af|Benin,Cotonou|Beninese|Bénin|béninois
BW|af|Botswana,Gaborone||Botswana|
BF|af|Burkina Faso,Ouagadougou,Burkina|Burkinabe,Burkinabè|Burkina Faso,Burkina|burkinabè
BI|af|Burundi,Gitega|Burundian|Burundi|burundais
CV|af|Cape Verde,Cabo Verde|Cape Verdean|Cap-Vert|cap-verdien
CM|af|Cameroon,Yaounde,Yaoundé|Cameroonian|Cameroun,Yaoundé|camerounais
CF|af|Central African Republic,Bangui|Central African|Centrafrique,République centrafricaine|centrafricain
TD|af|Chad,N'Djamena|Chadian|Tchad,N'Djamena|tchadien
KM|af|Comoros|Comorian|Comores|comorien
CD|af|Democratic Republic of the Congo,Democratic Republic of Congo,DR Congo,DRC,Congo,Kinshasa,Goma,M23,Tshisekedi|Congolese|République démocratique du Congo,RDC,RD Congo,Congo,Kinshasa,Goma|congolais
CG|af|Republic of the Congo,Republic of Congo,Congo-Brazzaville,Brazzaville||Congo-Brazzaville,Brazzaville|
CI|af|Ivory Coast,Côte d'Ivoire,Cote d'Ivoire,Abidjan|Ivorian|Côte d'Ivoire,Abidjan|ivoirien
DJ|af|Djibouti|Djiboutian|Djibouti|djiboutien
GQ|af|Equatorial Guinea,Malabo|Equatoguinean|Guinée équatoriale|équato-guinéen
ER|af|Eritrea,Asmara|Eritrean|Érythrée|érythréen
SZ|af|Eswatini,Swaziland|Swazi|Eswatini|
ET|af|Ethiopia,Addis Ababa,Tigray,Amhara,Abiy|Ethiopian|Éthiopie,Ethiopie,Addis-Abeba,Tigré|éthiopien
GA|af|Gabon,Libreville|Gabonese|Gabon,Libreville|gabonais
GM|af|Gambia,Banjul|Gambian|Gambie|gambien
GH|af|Ghana,Accra|Ghanaian|Ghana|ghanéen
GN|af|Guinea,Conakry|Guinean|Guinée,Conakry|guinéen
GW|af|Guinea-Bissau,Bissau|Bissau-Guinean|Guinée-Bissau|bissau-guinéen
KE|af|Kenya,Nairobi,Ruto|Kenyan|Kenya,Nairobi|kényan
LS|af|Lesotho,Maseru|Basotho|Lesotho|
LR|af|Liberia,Monrovia|Liberian|Liberia|libérien
MG|af|Madagascar,Antananarivo|Malagasy|Madagascar|malgache
MW|af|Malawi,Lilongwe|Malawian|Malawi|malawite
ML|af|Mali,Bamako|Malian|Mali,Bamako|malien
MR|af|Mauritania,Nouakchott|Mauritanian|Mauritanie|mauritanien
MU|af|Mauritius|Mauritian|Île Maurice|mauricien
MZ|af|Mozambique,Maputo,Cabo Delgado|Mozambican|Mozambique|mozambicain
NA|af|Namibia,Windhoek|Namibian|Namibie|namibien
NE|af|Niger,Niamey|Nigerien|Niger,Niamey|nigérien
NG|af|Nigeria,Abuja,Lagos,Boko Haram,Tinubu|Nigerian|Nigeria,Nigéria,Abuja,Lagos,Boko Haram|nigérian
RW|af|Rwanda,Kigali,Kagame|Rwandan|Rwanda,Kigali|rwandais
ST|af|Sao Tome,São Tomé||Sao Tomé-et-Principe|
SN|af|Senegal,Dakar|Senegalese|Sénégal,Dakar|sénégalais
SC|af|Seychelles|Seychellois|Seychelles|
SL|af|Sierra Leone,Freetown|Sierra Leonean|Sierra Leone|
SO|af|Somalia,Mogadishu,Somaliland,Al-Shabaab,al-Shabaab,Al-Shabab,al-Shabab|Somali|Somalie,Mogadiscio,Somaliland|somalien
ZA|af|South Africa,Pretoria,Johannesburg,Cape Town,Ramaphosa|South African|Afrique du Sud,Pretoria|sud-africain
SS|af|South Sudan,Juba|South Sudanese|Soudan du Sud,Juba|sud-soudanais
SD|af|Sudan,Khartoum,Darfur,El Fasher,El-Fasher,Rapid Support Forces,Burhan,Hemedti|Sudanese|Soudan,Khartoum,Darfour|soudanais
TZ|af|Tanzania,Dodoma,Dar es Salaam,Zanzibar|Tanzanian|Tanzanie|tanzanien
TG|af|Togo,Lomé,Lome|Togolese|Togo,Lomé|togolais
UG|af|Uganda,Kampala,Museveni|Ugandan|Ouganda,Kampala|ougandais
ZM|af|Zambia,Lusaka|Zambian|Zambie|zambien
ZW|af|Zimbabwe,Harare|Zimbabwean|Zimbabwe,Harare|zimbabwéen
AF|as|Afghanistan,Kabul,Taliban|Afghan|Afghanistan,Kaboul,talibans|afghan
BD|as|Bangladesh,Dhaka,Hasina,Yunus|Bangladeshi|Bangladesh,Dacca|bangladais
BT|as|Bhutan,Thimphu|Bhutanese|Bhoutan|bhoutanais
BN|as|Brunei||Brunei|
KH|as|Cambodia,Phnom Penh,Hun Manet,Hun Sen|Cambodian|Cambodge,Phnom Penh|cambodgien
CN|as|China,Beijing,Xi Jinping,Xinjiang,Tibet,Uyghur,Uyghurs,Uighur|Chinese|Chine,Pékin,Xi Jinping,Xinjiang,Tibet|chinois
IN|as|India,New Delhi,Delhi,Modi,Manipur|Indian|Inde,New Delhi,Modi|indien
ID|as|Indonesia,Jakarta,Prabowo|Indonesian|Indonésie,Jakarta|indonésien
JP|as|Japan,Tokyo,Takaichi|Japanese|Japon,Tokyo|japonais
KZ|as|Kazakhstan,Astana|Kazakh|Kazakhstan|kazakh
KP|as|North Korea,N. Korea,DPRK,Pyongyang,Kim Jong Un,Kim Jong-un|North Korean,N. Korean|Corée du Nord,Pyongyang,Kim Jong-un|nord-coréen
KR|as|South Korea,S. Korea,Seoul|South Korean,S. Korean|Corée du Sud,Séoul|sud-coréen
KG|as|Kyrgyzstan,Bishkek|Kyrgyz|Kirghizistan|kirghiz
LA|as|Laos,Vientiane|Laotian|Laos|laotien
MY|as|Malaysia,Kuala Lumpur,Anwar Ibrahim|Malaysian|Malaisie,Kuala Lumpur|malaisien
MV|as|Maldives,Malé|Maldivian|Maldives|maldivien
MN|as|Mongolia,Ulaanbaatar|Mongolian|Mongolie|mongol
MM|as|Myanmar,Burma,Naypyidaw,Yangon,Rohingya|Burmese|Birmanie,Myanmar,Rohingyas|birman
NP|as|Nepal,Kathmandu|Nepali,Nepalese|Népal,Katmandou|népalais
PK|as|Pakistan,Islamabad,Karachi,Lahore,Balochistan|Pakistani|Pakistan,Islamabad|pakistanais
PH|as|Philippines,Manila,Ferdinand Marcos,Marcos Jr|Filipino,Philippine|Philippines,Manille|philippin
SG|as|Singapore|Singaporean|Singapour|singapourien
LK|as|Sri Lanka,Colombo|Sri Lankan|Sri Lanka|sri-lankais
TW|as|Taiwan,Taipei|Taiwanese|Taïwan,Taiwan,Taipei|taïwanais
TJ|as|Tajikistan,Dushanbe|Tajik|Tadjikistan|tadjik
TH|as|Thailand,Bangkok|Thai|Thaïlande,Bangkok|thaïlandais
TL|as|Timor-Leste,East Timor|Timorese|Timor oriental,Timor-Leste|timorais
TM|as|Turkmenistan,Ashgabat|Turkmen|Turkménistan|turkmène
UZ|as|Uzbekistan,Tashkent|Uzbek|Ouzbékistan|ouzbek
VN|as|Vietnam,Viet Nam,Hanoi|Vietnamese|Viêt Nam,Vietnam,Hanoï|vietnamien
HK|as|Hong Kong||Hong Kong|hongkongais
MO|as|Macau,Macao||Macao|
US|na|United States,US,U.S.,USA,Washington,White House,Pentagon,State Department,Trump,Rubio,Vance|American|États-Unis,Etats-Unis,Washington,Maison Blanche,Maison-Blanche,Pentagone,Trump|américain
CA|na|Canada,Ottawa,Carney|Canadian|Canada,Ottawa|canadien
GL|na|Greenland,Nuuk|Greenlandic|Groenland|groenlandais
MX|la|Mexico,Mexico City,Sheinbaum|Mexican|Mexique,Mexico|mexicain
GT|la|Guatemala|Guatemalan|Guatemala|guatémaltèque
BZ|la|Belize|Belizean|Belize|bélizien
SV|la|El Salvador,San Salvador,Bukele|Salvadoran|Bukele|salvadorien
HN|la|Honduras,Tegucigalpa|Honduran|Honduras|hondurien
NI|la|Nicaragua,Managua,Daniel Ortega|Nicaraguan|Nicaragua|nicaraguayen
CR|la|Costa Rica|Costa Rican|Costa Rica|costaricien
PA|la|Panama,Panama Canal|Panamanian|Panama|panaméen
CU|la|Cuba,Havana|Cuban|Cuba,La Havane|cubain
DO|la|Dominican Republic,Santo Domingo|Dominican|République dominicaine|dominicain
HT|la|Haiti,Port-au-Prince|Haitian|Haïti,Port-au-Prince|haïtien
JM|la|Jamaica|Jamaican|Jamaïque|jamaïcain
TT|la|Trinidad and Tobago,Trinidad|Trinidadian|Trinité-et-Tobago|
BS|la|Bahamas|Bahamian|Bahamas|
BB|la|Barbados|Barbadian|Barbade|
DM|la|Dominica|||
GD|la|Grenada|||
PR|la|Puerto Rico|Puerto Rican|Porto Rico|portoricain
CO|la|Colombia,Bogota,Bogotá,Petro|Colombian|Colombie,Bogota|colombien
VE|la|Venezuela,Caracas,Maduro|Venezuelan|Venezuela,Caracas,Maduro|vénézuélien
EC|la|Ecuador,Quito,Noboa|Ecuadorian|Équateur|équatorien
PE|la|Peru,Lima|Peruvian|Pérou|péruvien
BO|la|Bolivia,La Paz|Bolivian|Bolivie|bolivien
BR|la|Brazil,Brasilia,Brasília,Lula,Bolsonaro|Brazilian|Brésil,Brasilia,Lula,Bolsonaro|brésilien
PY|la|Paraguay,Asuncion,Asunción|Paraguayan|Paraguay|paraguayen
UY|la|Uruguay,Montevideo|Uruguayan|Uruguay|uruguayen
AR|la|Argentina,Buenos Aires,Milei|Argentine,Argentinian|Argentine,Buenos Aires,Milei|argentin
CL|la|Chile|Chilean|Chili|chilien
GY|la|Guyana|Guyanese|Guyana|guyanien
SR|la|Suriname,Paramaribo|Surinamese|Suriname|surinamais
AU|oc|Australia,Canberra,New South Wales,Albanese|Australian|Australie,Canberra|australien
NZ|oc|New Zealand|New Zealander|Nouvelle-Zélande|néo-zélandais
PG|oc|Papua New Guinea,New Guinea,Port Moresby,Bougainville|Papua New Guinean|Papouasie-Nouvelle-Guinée|papouan-néo-guinéen
FJ|oc|Fiji,Suva|Fijian|Fidji|fidjien
SB|oc|Solomon Islands,Honiara|Solomon Islander|Îles Salomon,Salomon|salomonais
VU|oc|Vanuatu,Port Vila|Ni-Vanuatu|Vanuatu|vanuatais
WS|oc|Samoa,Apia|Samoan|Samoa|samoan
TO|oc|Tonga,Nuku'alofa|Tongan|Tonga|tongien
KI|oc|Kiribati,Tarawa|I-Kiribati|Kiribati|
NR|oc|Nauru|Nauruan|Nauru|
TV|oc|Tuvalu|Tuvaluan|Tuvalu|
PW|oc|Palau|Palauan|Palaos|
FM|oc|Micronesia|Micronesian|Micronésie|
MH|oc|Marshall Islands|Marshallese|Îles Marshall|
NC|oc|New Caledonia,Kanak,Kanaky,Nouméa,Noumea|New Caledonian|Nouvelle-Calédonie,Nouméa,Kanaky|calédonien
PF|oc|French Polynesia,Tahiti|Tahitian|Polynésie française,Tahiti|polynésien
CK|oc|Cook Islands||Îles Cook|
"""

# Organisations internationales : nom (sensible à la casse) -> (identifiant, région)
_ORGS = """
UN|world|UN,United Nations,Security Council,General Assembly,UNHCR,UNRWA,UNICEF,Guterres,ONU,Nations unies,Conseil de sécurité
NATO|world|NATO,OTAN,Rutte
EU|eu|EU,European Union,European Commission,European Parliament,European Council,von der Leyen,Kallas,UE,Union européenne,Commission européenne,Parlement européen
AU|af|African Union,Union africaine,ECOWAS,CEDEAO,SADC,Alliance of Sahel States,Alliance des États du Sahel
ASEAN|as|ASEAN,Asean
ARAB|mena|Arab League,Ligue arabe,Gulf Cooperation Council,GCC
G7|world|G7,G20,BRICS,OPEC,OPEC+,OPEP
WTO|world|WTO,OMC,IMF,FMI,World Bank,Banque mondiale
ICC|world|ICC,International Criminal Court,CPI,Cour pénale internationale,ICJ,International Court of Justice,CIJ,Cour internationale de justice
IAEA|world|IAEA,AIEA
COP|world|COP30,COP31,COP32
LATAM|la|Mercosur,OAS,Organization of American States,CELAC
PIF|oc|Pacific Islands Forum,Forum des îles du Pacifique
"""

# expressions masquées avant la recherche : elles contiennent un nom de pays sans désigner ce pays
_BLANK = ["New Mexico", "Gulf of Mexico", "Latin America", "Latin American", "South America", "South American",
          "Central America", "Central American", "North America", "North American", "Native American",
          "American Samoa", "Indian Ocean", "Washington Post", "Washington state", "Washington State",
          "French Guiana", "Guyane française", "Jordan Bardella", "Francesca Albanese", "Real Madrid",
          "Amérique latine", "Amérique du Sud", "Amérique centrale", "Amérique du Nord", "océan Indien",
          "Congo River", "fleuve Congo", "Turkey Day", "Jordan River"]

COUNTRIES = {}   # ISO -> région
_KEYS = {}       # forme casefold -> ISO (noms, lieux, adjectifs)
_FR_ADJ = {}     # adjectif français casefold (masculin singulier) -> ISO
ORG_REGION = {}  # identifiant d'organisation -> région
_ORG_KEYS = {}


def _norm(s):
    s = s.replace("’", "'").replace("ʼ", "'")
    return re.sub(r"\s+", " ", s).casefold()


def _alt(words):
    words = sorted(set(words), key=len, reverse=True)
    return "|".join(re.escape(w).replace(r"\ ", r"\s+") for w in words)


def _build():
    names, adjs, fr_adjs, org_words = [], [], [], []
    for line in _TABLE.strip().splitlines():
        iso, region, en, en_adj, fr, fr_adj = (p.strip() for p in line.split("|"))
        COUNTRIES[iso] = region
        for w in filter(None, (en + "," + fr).split(",")):
            names.append(w)
            _KEYS[_norm(w)] = iso
        for w in filter(None, en_adj.split(",")):
            adjs.append(w)
            _KEYS[_norm(w)] = iso
        for w in filter(None, fr_adj.split(",")):
            fr_adjs.append(w)
            _FR_ADJ[_norm(w)] = iso
    for line in _ORGS.strip().splitlines():
        oid, region, words = (p.strip() for p in line.split("|"))
        ORG_REGION[oid] = region
        for w in words.split(","):
            org_words.append(w)
            _ORG_KEYS[_norm(w)] = oid
    # bornes : pas de lettre ni de chiffre autour ; trait d'union et apostrophe acceptés
    # (« US-led », « pro-Russian », « l'Iran », « Israel's »). Les variantes les plus longues
    # sont essayées d'abord : « Guinea-Bissau » avant « Guinea », « South Sudan » avant « Sudan ».
    b, e = r"(?<!\w)", r"(?!\w)"
    case = re.compile(b + "(?:" + _alt(names + adjs + [a + "s" for a in adjs]) + ")" + e)
    # adjectifs français : masculin, féminin, pluriel (israélien, israélienne, israéliens…)
    fold = re.compile(b + "(?:" + _alt(fr_adjs) + r")(?:ne|e)?s?" + e, re.I)
    orgs = re.compile(b + "(?:" + _alt(org_words) + ")" + e)
    return case, fold, orgs


def _blank(text):
    text = text.replace("’", "'").replace("ʼ", "'")
    for p in _BLANK:
        if p in text:
            text = text.replace(p, " " * len(p))
    return text


def _lookup_name(found):
    k = _norm(found)
    if k in _KEYS:
        return _KEYS[k]
    if k.endswith("s") and k[:-1] in _KEYS:
        return _KEYS[k[:-1]]
    return None


def _lookup_fr_adj(found):
    k = _norm(found)
    for suffix in ("", "s", "es", "e", "nes", "ne"):
        if suffix and not k.endswith(suffix):
            continue
        base = k[:len(k) - len(suffix)] if suffix else k
        if base in _FR_ADJ:
            return _FR_ADJ[base]
    return None


def countries(text):
    """Pays cités : Counter ISO -> nombre de mentions, dans l'ordre d'apparition."""
    t = _blank(text or "")
    out = Counter()
    spans = []
    for m in _CASE.finditer(t):
        iso = _lookup_name(m.group(0))
        if iso:
            out[iso] += 1
            spans.append(m.span())
    if spans:  # les mots déjà reconnus ne sont pas relus comme adjectifs français
        chars = list(t)
        for a, b in spans:
            chars[a:b] = " " * (b - a)
        t = "".join(chars)
    for m in _FOLD.finditer(t):
        iso = _lookup_fr_adj(m.group(0))
        if iso:
            out[iso] += 1
    return out


def organisations(text):
    """Organisations internationales citées (identifiants : UN, NATO, EU…), sans doublon."""
    seen = []
    for m in _ORG.finditer(_blank(text or "")):
        oid = _ORG_KEYS.get(_norm(m.group(0)))
        if oid and oid not in seen:
            seen.append(oid)
    return seen


_CASE, _FOLD, _ORG = _build()


def strip_accents(s):
    s = unicodedata.normalize("NFKD", s)
    return "".join(c for c in s if not unicodedata.combining(c))
