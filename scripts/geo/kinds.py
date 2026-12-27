"""Types d'événements géopolitiques et chiffres cités, pour les fiches de la page Géopolitique.

Le type est déduit des mots du titre (poids 3) et de l'extrait (poids 1). Les clés de lecture sont
générales et neutres : elles disent quoi regarder, jamais qui a raison.
Textes dans l'ordre fr, en, es, pt, de, ru.
"""
import re
from collections import Counter

_P = {
    # thèmes d'abord : à égalité, « des pirates russes attaquent… » est de la cybersécurité
    "cyber": r"cyber\w*|hack(?:s|ed|ers?|ing)?|ransomware|malware|spyware|phishing|data (?:breach|leak)\w*|ddos|botnets?|"
             r"disinformation|zero-days?|infostealers?|APT\d+",
    "ai": r"AI(?! Weiwei)|artificial intelligence|chatbots?|ChatGPT|OpenAI|Anthropic|DeepSeek|deepfakes?|language models?|"
          r"machine learning|Nvidia",
    "tech": r"tech|technolog\w*|chips?|chipmak\w*|semiconductors?|satellites?|quantum|5G|6G|robot\w*|social media|TikTok|Huawei|"
            r"Starlink|SpaceX|internet|smartphones?|data cent(?:er|re)s?|electric vehicles?|EVs?|batter(?:y|ies)|undersea cables?|"
            r"software|biotech\w*|spacecraft|astronauts?|lunar|moon landing|space (?:station|launch|agency|race|mission)s?",
    "conflict": r"kill\w*|air ?strikes?|strikes? (?:on|in|kill\w*|hit\w*)|struck|bomb\w*|shell(?:ing|ed)|attack\w*|missiles?|"
                r"offensive|clash(?:es|ed)? (?:near|in|between)|arm(?:y|ies)|soldiers?|troops|battles?|fighting|combat|war|rebels?|militants?|jihadi\w*|invasion|siege|front ?line",
    "tension": r"warships?|warplanes?|military aircraft|airspace|deploy\w*|troops? build-?up|violations?|violated|suspected|downed|high(?:est)? alert|military (?:strike|action|drills?|exercises?)|"
               r"fears?|threat\w*|nuclear|border tensions?|incursions?|shot down|navy|naval|military intelligence|sabotage\w*|spy|spies|espionage",
    "diplomacy": r"talks|negotiat\w*|summits?|truce|ceasefires?|cease-fire|peace|treat(?:y|ies)|accords?|pacts?|alliances?|"
                 r"diplomat\w*|ambassadors?|embass(?:y|ies)|envoys?|mediat\w*|foreign minister\w*|troop-hosting|hosting (?:US|U\.S\.|American) troops|sanction\w*|embargo\w*",
    "election": r"elections?|electoral|votes?|voted|voting|voters?|ballots?|polls?|referendum\w*|run-?off|candidates?",
    "protest": r"protest\w*|demonstrat\w*|rall(?:y|ies)|unrest|riots?|sit-in|marche[sd]|blockades?|strikers?",
    "economy": r"tariffs?|trade|industr\w*|factor(?:y|ies)|manufactur\w*|oil|gas|energy|pipelines?|minerals?|rare earths?|mining|"
               r"steel|shipbuild\w*|carmakers?|automakers?|supply chains?|econom\w*|exports?|imports?|export controls?|tourism|"
               r"currency|investment\w*|(?:arms|weapons) (?:sales?|deals?)",
    "justice": r"courts?|judges?|trial|tribunal|sentenc\w*|convict\w*|indict\w*|arrest\w*|jail\w*|prison\w*|detain\w*|extradit\w*|"
               r"war crimes?|human rights|press freedom|bans?|banned",
    "migration": r"refugees?|migrants?|migration|asylum|deport\w*|displace\w*|humanitarian|famine|aid|flee\w*|fled",
    "politics": r"president\w*|prime minister|governments?|cabinet|parliament\w*|coups?|juntas?|resign\w*|coalition|opposition|constitution\w*",
}
KINDS = tuple(_P)
# poids d'un mot dans le titre : ceux des thèmes sont sans ambiguïté, ils comptent davantage
_WEIGHT = {"cyber": 7, "ai": 5, "tech": 4}

# Catégories de la page, dans l'ordre d'affichage. « politics » accueille ce qui n'entre dans aucune autre.
CATEGORY = {"cyber": "cyber", "ai": "ai", "conflict": "war", "tension": "war", "diplomacy": "diplomacy",
            "economy": "industry", "tech": "tech", "election": "politics", "protest": "politics",
            "justice": "politics", "migration": "politics", "politics": "politics"}
CATEGORIES = ("cyber", "ai", "war", "diplomacy", "industry", "tech", "politics")
THEMES = {"cyber", "ai", "industry", "tech"}
CATEGORY_LABEL = {
    "cyber": ("Cybersécurité", "Cybersecurity", "Ciberseguridad", "Cibersegurança", "Cybersicherheit", "Кибербезопасность"),
    "ai": ("IA", "AI", "IA", "IA", "KI", "ИИ"),
    "war": ("Guerre", "War", "Guerra", "Guerra", "Krieg", "Война"),
    "diplomacy": ("Diplomatie", "Diplomacy", "Diplomacia", "Diplomacia", "Diplomatie", "Дипломатия"),
    "industry": ("Industrie", "Industry", "Industria", "Indústria", "Industrie", "Промышленность"),
    "tech": ("Nouvelles technologies", "New technologies", "Nuevas tecnologías", "Novas tecnologias", "Neue Technologien", "Новые технологии"),
    "politics": ("Politique et société", "Politics and society", "Política y sociedad", "Política e sociedade",
                 "Politik und Gesellschaft", "Политика и общество"),
}
_RE = {k: re.compile(rf"\b(?:{p})\b", re.I) for k, p in _P.items()}

LABEL = {
    "cyber": CATEGORY_LABEL["cyber"],
    "ai": ("Intelligence artificielle", "Artificial intelligence", "Inteligencia artificial", "Inteligência artificial",
           "Künstliche Intelligenz", "Искусственный интеллект"),
    "tech": CATEGORY_LABEL["tech"],
    "conflict": ("Conflit armé", "Armed conflict", "Conflicto armado", "Conflito armado", "Bewaffneter Konflikt", "Вооружённый конфликт"),
    "tension": ("Tension militaire", "Military tension", "Tensión militar", "Tensão militar", "Militärische Spannungen", "Военная напряжённость"),
    "diplomacy": ("Diplomatie", "Diplomacy", "Diplomacia", "Diplomacia", "Diplomatie", "Дипломатия"),
    "election": ("Élection", "Election", "Elecciones", "Eleições", "Wahl", "Выборы"),
    "protest": ("Contestation", "Protests", "Protestas", "Protestos", "Proteste", "Протесты"),
    "economy": ("Industrie et commerce", "Industry and trade", "Industria y comercio", "Indústria e comércio", "Industrie und Handel", "Промышленность и торговля"),
    "justice": ("Justice et droits", "Justice and rights", "Justicia y derechos", "Justiça e direitos", "Justiz und Rechte", "Правосудие и права"),
    "migration": ("Migrations et aide", "Migration and aid", "Migraciones y ayuda", "Migrações e ajuda", "Migration und Hilfe", "Миграция и помощь"),
    "politics": ("Pouvoir politique", "Political power", "Poder político", "Poder político", "Politische Macht", "Политическая власть"),
}

DEFINITION = {
    "cyber": ("Piratage, espionnage ou sabotage numérique, ou réponse d'un État à ces menaces.",
              "Hacking, digital espionage or sabotage, or a state's response to such threats.",
              "Piratería, espionaje o sabotaje digital, o la respuesta de un Estado a estas amenazas.",
              "Pirataria, espionagem ou sabotagem digital, ou a resposta de um Estado a estas ameaças.",
              "Hacking, digitale Spionage oder Sabotage – oder die Antwort eines Staates darauf.",
              "Взлом, цифровой шпионаж или саботаж либо ответ государства на такие угрозы."),
    "ai": ("L'intelligence artificielle comme enjeu de puissance, de sécurité ou de réglementation.",
           "Artificial intelligence as a matter of power, security or regulation.",
           "La inteligencia artificial como cuestión de poder, seguridad o regulación.",
           "A inteligência artificial como questão de poder, segurança ou regulação.",
           "Künstliche Intelligenz als Frage von Macht, Sicherheit oder Regulierung.",
           "Искусственный интеллект как вопрос влияния, безопасности или регулирования."),
    "tech": ("Puces, espace, télécoms, plateformes : des technologies que les États se disputent ou encadrent.",
             "Chips, space, telecoms, platforms: technologies that states compete over or regulate.",
             "Chips, espacio, telecomunicaciones, plataformas: tecnologías que los Estados se disputan o regulan.",
             "Chips, espaço, telecomunicações, plataformas: tecnologias que os Estados disputam ou regulam.",
             "Chips, Raumfahrt, Telekommunikation, Plattformen: Technologien, um die Staaten ringen oder die sie regeln.",
             "Чипы, космос, связь, платформы: технологии, за которые государства соперничают или которые регулируют."),
    "conflict": ("Des combats, des frappes ou une attaque impliquant une armée ou un groupe armé.",
                 "Fighting, strikes or an attack involving an army or an armed group.",
                 "Combates, bombardeos o un ataque en el que participa un ejército o un grupo armado.",
                 "Combates, bombardeamentos ou um ataque que envolve um exército ou um grupo armado.",
                 "Kämpfe, Luftschläge oder ein Angriff unter Beteiligung einer Armee oder bewaffneten Gruppe.",
                 "Бои, удары или нападение с участием армии либо вооружённой группировки."),
    "tension": ("Des mouvements militaires, un incident ou des menaces, sans guerre ouverte à ce stade.",
                "Military movements, an incident or threats, short of open war at this stage.",
                "Movimientos militares, un incidente o amenazas, sin guerra abierta por ahora.",
                "Movimentos militares, um incidente ou ameaças, sem guerra aberta nesta fase.",
                "Truppenbewegungen, ein Zwischenfall oder Drohungen, bislang ohne offenen Krieg.",
                "Передвижения войск, инцидент или угрозы, пока без открытой войны."),
    "diplomacy": ("Des États négocient, concluent un accord ou font évoluer leurs relations.",
                  "States negotiate, reach a deal or change their relationship.",
                  "Varios Estados negocian, alcanzan un acuerdo o cambian su relación.",
                  "Estados negoceiam, chegam a um acordo ou alteram a sua relação.",
                  "Staaten verhandeln, schließen ein Abkommen oder verändern ihre Beziehungen.",
                  "Государства ведут переговоры, заключают соглашение или меняют свои отношения."),
    "election": ("Un vote qui désigne des dirigeants ou tranche une question nationale.",
                 "A vote that chooses leaders or settles a national question.",
                 "Una votación que elige dirigentes o decide una cuestión nacional.",
                 "Uma votação que escolhe dirigentes ou decide uma questão nacional.",
                 "Eine Abstimmung über die politische Führung oder eine nationale Frage.",
                 "Голосование, на котором выбирают руководителей или решают общенациональный вопрос."),
    "protest": ("Une partie de la population se mobilise dans la rue sur une question politique.",
                "Part of the population takes to the streets over a political issue.",
                "Parte de la población sale a la calle por una cuestión política.",
                "Parte da população sai à rua por uma questão política.",
                "Ein Teil der Bevölkerung geht wegen einer politischen Frage auf die Straße.",
                "Часть населения выходит на улицы по политическому поводу."),
    "economy": ("Production, commerce, énergie ou matières premières au cœur des relations entre États.",
                "Production, trade, energy or raw materials at the heart of relations between states.",
                "Producción, comercio, energía o materias primas en el centro de las relaciones entre Estados.",
                "Produção, comércio, energia ou matérias-primas no centro das relações entre Estados.",
                "Produktion, Handel, Energie oder Rohstoffe im Zentrum der Beziehungen zwischen Staaten.",
                "Производство, торговля, энергетика или сырьё в центре отношений между государствами."),
    "justice": ("Une décision de justice, une arrestation ou une mesure qui touche aux libertés.",
                "A court ruling, an arrest or a measure affecting civil liberties.",
                "Una decisión judicial, una detención o una medida que afecta a las libertades.",
                "Uma decisão judicial, uma detenção ou uma medida que afeta as liberdades.",
                "Ein Gerichtsentscheid, eine Festnahme oder eine Maßnahme, die Freiheitsrechte berührt.",
                "Судебное решение, арест или мера, затрагивающая гражданские свободы."),
    "migration": ("Des déplacements de population, une politique migratoire ou une aide humanitaire.",
                  "Population displacement, migration policy or humanitarian aid.",
                  "Desplazamientos de población, política migratoria o ayuda humanitaria.",
                  "Deslocações de população, política migratória ou ajuda humanitária.",
                  "Vertreibung, Migrationspolitik oder humanitäre Hilfe.",
                  "Перемещение населения, миграционная политика или гуманитарная помощь."),
    "politics": ("Un changement ou un bras de fer au sein du pouvoir d'un pays.",
                 "A change or a power struggle within a country's leadership.",
                 "Un cambio o un pulso dentro del poder de un país.",
                 "Uma mudança ou um braço de ferro no poder de um país.",
                 "Ein Wechsel oder Machtkampf in der Führung eines Landes.",
                 "Перемены или борьба внутри власти страны."),
}

WATCH = {
    "cyber": (
        ("Attribuer une attaque prend du temps : regarde qui accuse, et sur quelles preuves techniques.",
         "Attribution takes time: check who is accusing whom, and on what technical evidence.",
         "Atribuir un ataque lleva tiempo: mira quién acusa y con qué pruebas técnicas.",
         "Atribuir um ataque leva tempo: vê quem acusa e com que provas técnicas.",
         "Die Zuordnung eines Angriffs braucht Zeit: Achte darauf, wer wen mit welchen Belegen beschuldigt.",
         "Установить виновных непросто: смотри, кто обвиняет и на каких технических данных."),
        ("La suite à surveiller : sanctions, correctifs publiés, autres victimes découvertes.",
         "What to watch next: sanctions, patches released, further victims discovered.",
         "Qué vigilar: sanciones, parches publicados, nuevas víctimas descubiertas.",
         "O que vigiar: sanções, correções publicadas, novas vítimas descobertas.",
         "Worauf es ankommt: Sanktionen, veröffentlichte Patches, weitere entdeckte Opfer.",
         "За чем следить: санкции, выпущенные исправления, новые обнаруженные жертвы.")),
    "ai": (
        ("Distingue une démonstration ou une annonce d'un usage réel, et vérifie qui a mesuré les résultats.",
         "Separate a demo or announcement from real use, and check who measured the results.",
         "Distingue una demostración o un anuncio de un uso real, y comprueba quién midió los resultados.",
         "Distingue uma demonstração ou um anúncio de um uso real, e vê quem mediu os resultados.",
         "Unterscheide Vorführung oder Ankündigung von echtem Einsatz und prüfe, wer die Ergebnisse gemessen hat.",
         "Отличай демонстрацию или анонс от реального применения и проверяй, кто измерял результаты."),
        ("La suite à surveiller : règles adoptées, accès aux puces et aux données, usages militaires.",
         "What to watch next: rules adopted, access to chips and data, military uses.",
         "Qué vigilar: normas adoptadas, acceso a chips y datos, usos militares.",
         "O que vigiar: regras adotadas, acesso a chips e dados, usos militares.",
         "Worauf es ankommt: beschlossene Regeln, Zugang zu Chips und Daten, militärische Nutzung.",
         "За чем следить: принятые правила, доступ к чипам и данным, военное применение.")),
    "tech": (
        ("Regarde qui contrôle la fabrication, les brevets et les matériaux : c'est là que se crée la dépendance.",
         "Check who controls manufacturing, patents and materials: that is where dependence comes from.",
         "Mira quién controla la fabricación, las patentes y los materiales: ahí nace la dependencia.",
         "Vê quem controla o fabrico, as patentes e os materiais: é aí que nasce a dependência.",
         "Achte darauf, wer Fertigung, Patente und Materialien kontrolliert: Dort entsteht Abhängigkeit.",
         "Смотри, кто контролирует производство, патенты и материалы: отсюда и возникает зависимость."),
        ("La suite à surveiller : restrictions d'exportation, normes adoptées, solutions de remplacement.",
         "What to watch next: export restrictions, standards adopted, alternatives being developed.",
         "Qué vigilar: restricciones a la exportación, normas adoptadas, alternativas en desarrollo.",
         "O que vigiar: restrições à exportação, normas adotadas, alternativas em desenvolvimento.",
         "Worauf es ankommt: Exportbeschränkungen, Standards und Alternativen.",
         "За чем следить: экспортные ограничения, принятые стандарты, альтернативы.")),
    "conflict": (
        ("Les bilans évoluent et viennent souvent d'une des parties : regarde qui donne le chiffre.",
         "Casualty figures change and often come from one side: check who gives the number.",
         "Los balances cambian y suelen venir de una de las partes: mira quién da la cifra.",
         "Os balanços mudam e vêm muitas vezes de uma das partes: vê quem dá o número.",
         "Opferzahlen ändern sich und stammen oft von einer Seite: Achte darauf, wer sie nennt.",
         "Данные о жертвах меняются и часто исходят от одной из сторон: смотри, кто их приводит."),
        ("La suite à surveiller : riposte, élargissement à d'autres pays ou reprise de négociations.",
         "What to watch next: retaliation, spillover to other countries or renewed negotiations.",
         "Qué vigilar: represalias, extensión a otros países o reanudación de las negociaciones.",
         "O que vigiar: retaliação, alargamento a outros países ou retoma das negociações.",
         "Worauf es ankommt: Vergeltung, Ausweitung auf andere Länder oder neue Verhandlungen.",
         "За чем следить: ответный удар, вовлечение других стран или возобновление переговоров.")),
    "tension": (
        ("Distingue ce qui est constaté (un déplacement, un tir) de ce qui est supposé (une intention).",
         "Separate what is observed (a movement, a shot) from what is assumed (an intention).",
         "Distingue lo constatado (un movimiento, un disparo) de lo supuesto (una intención).",
         "Distingue o que é constatado (um movimento, um disparo) do que é suposto (uma intenção).",
         "Trenne Beobachtetes (eine Bewegung, ein Schuss) von Vermutetem (eine Absicht).",
         "Отделяй установленное (перемещение, выстрел) от предполагаемого (намерение)."),
        ("La suite à surveiller : canaux de dialogue ouverts, alliés qui se positionnent, nouveaux déploiements.",
         "What to watch next: open lines of communication, allies taking sides, new deployments.",
         "Qué vigilar: canales de diálogo abiertos, posición de los aliados, nuevos despliegues.",
         "O que vigiar: canais de diálogo abertos, posição dos aliados, novos destacamentos.",
         "Worauf es ankommt: offene Gesprächskanäle, Haltung der Verbündeten, neue Truppenverlegungen.",
         "За чем следить: открытые каналы связи, позиция союзников, новые развёртывания.")),
    "diplomacy": (
        ("Une annonce n'est pas un accord signé, et un accord signé n'est pas encore appliqué.",
         "An announcement is not a signed deal, and a signed deal is not yet implemented.",
         "Un anuncio no es un acuerdo firmado, y un acuerdo firmado aún no está aplicado.",
         "Um anúncio não é um acordo assinado, e um acordo assinado ainda não está aplicado.",
         "Eine Ankündigung ist kein unterzeichnetes Abkommen, und ein unterzeichnetes ist noch nicht umgesetzt.",
         "Заявление — ещё не подписанное соглашение, а подписанное — ещё не выполненное."),
        ("La suite à surveiller : le calendrier, les garanties et les points laissés en suspens.",
         "What to watch next: the timetable, the guarantees and the issues left open.",
         "Qué vigilar: el calendario, las garantías y los puntos pendientes.",
         "O que vigiar: o calendário, as garantias e os pontos em aberto.",
         "Worauf es ankommt: Zeitplan, Garantien und offene Punkte.",
         "За чем следить: сроки, гарантии и нерешённые вопросы.")),
    "election": (
        ("Sondages, premières estimations et résultats officiels ne se valent pas : vérifie lequel est cité.",
         "Polls, early projections and official results are not the same: check which one is quoted.",
         "Sondeos, primeras estimaciones y resultados oficiales no son lo mismo: comprueba cuál se cita.",
         "Sondagens, primeiras projeções e resultados oficiais não são o mesmo: vê qual é citado.",
         "Umfragen, Hochrechnungen und amtliche Ergebnisse sind nicht dasselbe: Prüfe, was zitiert wird.",
         "Опросы, первые оценки и официальные итоги — не одно и то же: проверь, что цитируют."),
        ("La suite à surveiller : participation, contestation éventuelle, second tour ou coalition à former.",
         "What to watch next: turnout, possible disputes, a run-off or a coalition to form.",
         "Qué vigilar: participación, posibles impugnaciones, segunda vuelta o coalición por formar.",
         "O que vigiar: participação, eventual contestação, segunda volta ou coligação a formar.",
         "Worauf es ankommt: Beteiligung, mögliche Anfechtung, Stichwahl oder Koalitionsbildung.",
         "За чем следить: явка, возможное оспаривание, второй тур или создание коалиции.")),
    "protest": (
        ("Le nombre de manifestants diffère selon les organisateurs et la police : compare les sources.",
         "Crowd sizes differ between organisers and police: compare sources.",
         "El número de manifestantes varía según organizadores y policía: compara las fuentes.",
         "O número de manifestantes varia entre organizadores e polícia: compara as fontes.",
         "Teilnehmerzahlen unterscheiden sich je nach Veranstaltern und Polizei: Vergleiche die Quellen.",
         "Число участников у организаторов и полиции разное: сравнивай источники."),
        ("La suite à surveiller : la réponse des autorités et l'extension du mouvement à d'autres villes ou secteurs.",
         "What to watch next: the authorities' response and whether the movement spreads.",
         "Qué vigilar: la respuesta de las autoridades y si el movimiento se extiende.",
         "O que vigiar: a resposta das autoridades e se o movimento se alarga.",
         "Worauf es ankommt: die Reaktion der Behörden und ob sich die Bewegung ausweitet.",
         "За чем следить: реакция властей и распространение движения.")),
    "economy": (
        ("Regarde la date d'entrée en vigueur et les exemptions : une mesure annoncée peut être retardée ou réduite.",
         "Check the effective date and the exemptions: an announced measure can be delayed or scaled back.",
         "Mira la fecha de entrada en vigor y las exenciones: una medida anunciada puede retrasarse o reducirse.",
         "Vê a data de entrada em vigor e as isenções: uma medida anunciada pode ser adiada ou reduzida.",
         "Achte auf Inkrafttreten und Ausnahmen: Angekündigte Maßnahmen können verschoben oder abgeschwächt werden.",
         "Смотри на дату вступления в силу и исключения: объявленную меру могут отложить или смягчить."),
        ("La suite à surveiller : contre-mesures, effets sur les prix et pays tiers touchés.",
         "What to watch next: countermeasures, price effects and third countries affected.",
         "Qué vigilar: contramedidas, efectos en los precios y terceros países afectados.",
         "O que vigiar: contramedidas, efeitos nos preços e países terceiros afetados.",
         "Worauf es ankommt: Gegenmaßnahmen, Preiseffekte und betroffene Drittländer.",
         "За чем следить: ответные меры, влияние на цены и затронутые третьи страны.")),
    "justice": (
        ("Accusation, inculpation et condamnation sont trois étapes différentes : vérifie où en est l'affaire.",
         "Accusation, indictment and conviction are three different stages: check where the case stands.",
         "Acusación, procesamiento y condena son etapas distintas: comprueba en cuál está el caso.",
         "Acusação, pronúncia e condenação são etapas diferentes: vê em que fase está o caso.",
         "Vorwurf, Anklage und Verurteilung sind verschiedene Stufen: Prüfe den Stand des Falls.",
         "Обвинение, привлечение к суду и приговор — разные этапы: проверь, на каком находится дело."),
        ("La suite à surveiller : un recours, l'application de la décision et les réactions à l'étranger.",
         "What to watch next: an appeal, enforcement of the decision and reactions abroad.",
         "Qué vigilar: un recurso, la aplicación de la decisión y las reacciones en el extranjero.",
         "O que vigiar: um recurso, a aplicação da decisão e as reações no estrangeiro.",
         "Worauf es ankommt: Rechtsmittel, Umsetzung der Entscheidung und Reaktionen im Ausland.",
         "За чем следить: обжалование, исполнение решения и реакция за рубежом.")),
    "migration": (
        ("Réfugié, demandeur d'asile et migrant sont des statuts juridiques différents : ne les confonds pas.",
         "Refugee, asylum seeker and migrant have different legal meanings: do not mix them up.",
         "Refugiado, solicitante de asilo y migrante no significan lo mismo en derecho: no los confundas.",
         "Refugiado, requerente de asilo e migrante não têm o mesmo sentido jurídico: não os confundas.",
         "Flüchtling, Asylbewerber und Migrant sind rechtlich nicht dasselbe: Verwechsle sie nicht.",
         "Беженец, проситель убежища и мигрант — юридически разные понятия: не путай их."),
        ("La suite à surveiller : l'accès de l'aide, l'accueil dans les pays voisins et les décisions de justice.",
         "What to watch next: aid access, reception in neighbouring countries and court rulings.",
         "Qué vigilar: el acceso de la ayuda, la acogida en los países vecinos y las decisiones judiciales.",
         "O que vigiar: o acesso da ajuda, o acolhimento nos países vizinhos e as decisões judiciais.",
         "Worauf es ankommt: Zugang für Hilfe, Aufnahme in Nachbarländern und Gerichtsentscheide.",
         "За чем следить: доступ помощи, приём в соседних странах и решения судов.")),
    "politics": (
        ("Distingue les déclarations, les décisions officielles et leur application réelle.",
         "Separate statements, official decisions and what is actually carried out.",
         "Distingue las declaraciones, las decisiones oficiales y su aplicación real.",
         "Distingue as declarações, as decisões oficiais e a sua aplicação real.",
         "Trenne Erklärungen, offizielle Beschlüsse und ihre tatsächliche Umsetzung.",
         "Различай заявления, официальные решения и их реальное исполнение."),
        ("La suite à surveiller : la position de l'armée, du parlement, de l'opposition et des pays voisins.",
         "What to watch next: the stance of the army, parliament, the opposition and neighbouring countries.",
         "Qué vigilar: la posición del ejército, el parlamento, la oposición y los países vecinos.",
         "O que vigiar: a posição do exército, do parlamento, da oposição e dos países vizinhos.",
         "Worauf es ankommt: die Haltung von Armee, Parlament, Opposition und Nachbarländern.",
         "За чем следить: позиция армии, парламента, оппозиции и соседних стран.")),
}


def kind_of(members):
    """Type dominant d'un fait, d'après les titres et extraits de ses articles."""
    score = Counter()
    for m in members:
        for k, rx in _RE.items():
            score[k] += _WEIGHT.get(k, 3) * min(2, len(rx.findall(m["title"]))) + min(1, len(rx.findall(m.get("x", ""))))
    if not any(score.values()):
        return "politics"
    return max(KINDS, key=lambda k: score[k])  # à égalité : ordre de _P


# --------------------------------------------------------------------------- chiffres cités
_WORDS = {w: i for i, w in enumerate("zero one two three four five six seven eight nine ten eleven twelve".split())}
_NUM = r"(?P<n>\d{1,3}(?:,\d{3})+|\d{1,6}|" + "|".join(list(_WORDS)[1:]) + r")(?![\w%-]|[.,]\d)"
_WHO = (r"(?:\s+(?!and\b|after\b|in\b|as\b|on\b|days?\b|hours?\b|weeks?\b|months?\b|years?\b|times\b|other\b)[A-Za-z-]+){0,2}?")
_UNIT = r"(?!\s+(?:days?|hours?|weeks?|months?|years?|times|percent|per cent|million|billion|thousand)\b)"
_Q = r"(?:at least|more than|over|nearly|about|around|some)?\s*"
_DEAD = [re.compile(rf"\bkill(?:s|ed|ing)?\s+{_Q}{_NUM}{_UNIT}", re.I),
         re.compile(rf"\b{_NUM}{_UNIT}{_WHO}\s+(?:(?:were|was|are|have been|has been)\s+)?(?:killed|dead|deaths)\b", re.I)]
_HURT = [re.compile(rf"\b(?:wound(?:s|ed|ing)?|injur(?:es|ed|ing))\s+{_Q}{_NUM}{_UNIT}", re.I),
         re.compile(rf"\b{_NUM}{_UNIT}{_WHO}\s+(?:(?:were|was|are)\s+)?(?:wounded|injured)\b", re.I)]


def _value(s):
    s = s.lower()
    return _WORDS[s] if s in _WORDS else int(s.replace(",", ""))


def figures(members, names, kind="conflict"):
    """{"dead": {56: [médias]}, "hurt": …} : chiffres lus dans les titres et extraits, avec leurs médias.
    Hors conflit, tension et contestation, seuls les titres comptent : un bilan cité dans un extrait
    parle souvent d'autre chose (contexte)."""
    out = {"dead": {}, "hurt": {}}
    for m in members:
        for text in (m["title"], m.get("x", "") if kind in ("conflict", "tension", "protest") else ""):
            for key, patterns in (("dead", _DEAD), ("hurt", _HURT)):
                for rx in patterns:
                    for hit in rx.finditer(text):
                        n = _value(hit["n"])
                        if n < 1 or (1900 <= n <= 2100 and "," not in hit["n"]):  # une année
                            continue
                        who = out[key].setdefault(n, [])
                        if names[m["source"]] not in who:
                            who.append(names[m["source"]])
    return out
