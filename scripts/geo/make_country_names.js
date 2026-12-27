// Noms des pays dans les 6 langues du site, tirés des données CLDR fournies avec Node (Intl.DisplayNames).
// Usage : node scripts/geo/make_country_names.js > scripts/geo/country_names.json
// La liste des codes vient de countries.py (python3 -c "import countries; ..."), passée en argument.
// Quelques noms CLDR trop longs pour une étiquette sont raccourcis (OVERRIDES).
const LANGS = ["fr", "en", "es", "pt", "de", "ru"];
const OVERRIDES = {
  CD: { fr: "RD Congo", en: "DR Congo", es: "RD del Congo", pt: "RD Congo", de: "DR Kongo", ru: "ДР Конго" },
  CG: { fr: "Congo", en: "Congo", es: "Congo", pt: "Congo", de: "Kongo", ru: "Республика Конго" },
  HK: { fr: "Hong Kong", en: "Hong Kong", es: "Hong Kong", pt: "Hong Kong", de: "Hongkong", ru: "Гонконг" },
  MO: { fr: "Macao", en: "Macao", es: "Macao", pt: "Macau", de: "Macau", ru: "Макао" },
  MM: { fr: "Birmanie", en: "Myanmar", es: "Myanmar", pt: "Mianmar", de: "Myanmar", ru: "Мьянма" },
  VA: { fr: "Vatican", en: "Vatican", es: "Vaticano", pt: "Vaticano", de: "Vatikan", ru: "Ватикан" },
};
const codes = (process.argv[2] || "").split(/\s+/).filter(Boolean);
const out = {};
for (const lang of LANGS) {
  const dn = new Intl.DisplayNames([lang], { type: "region" });
  for (const cc of codes) {
    out[cc] = out[cc] || {};
    out[cc][lang] = (OVERRIDES[cc] && OVERRIDES[cc][lang]) || dn.of(cc);
  }
}
process.stdout.write(JSON.stringify(out, null, 0).replace(/\},"/g, '},\n"') + "\n");
