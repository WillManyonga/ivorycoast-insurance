"""Read Cote d'Ivoire's pages of the FANAF yearbooks into reference/figures.csv.  Run: python tools/build_figures.py"""
import os
import re
import sys
import unicodedata

import fanaf_build as F
import kitlib as K

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
B = K.Book()
ED = [(y, f"data/raw/fanaf_yearbook_{y}.pdf") for y in (2007, 2009, 2010, 2011, 2012, 2013, 2014, 2015, 2017, 2018, 2021, 2023, 2024)]
LIFE = [("sanlam|saham|colina", "sanlamallianz"), ("agf|allianz (cote|vie)", "allianz"), ("atlantique|stam", "atlantique"), ("axa", "axa"), ("belife", "prudential_belife"), ("euro-africaine", "cea"),
        ("alliance africaine", "alliance_africaine"), ("loyale", "loyale"), ("yako", "yako"), ("millenium", "lmai"), ("leadway", "leadway"), ("nsia|interafricaine", "nsia"), ("saar", "saar"),
        ("millenaire", "sma"), ("sonam", "sonam"), ("sunu|union des", "sunu"), ("wafa", "wafa")]
NL = [("sanlam|saham|colina", "sanlamallianz"), ("activa", "activa"), ("agf|allianz cote", "allianz"), ("alliance africaine", "alliance_africaine"), ("amsa", "amsa"), ("comar", "comar"), ("atlanta", "atlantasanad"), ("atlantique assurances", "atlantique"),
      ("atlantique multi", "atlantique_multirisques"), ("atlas", "atlas"), ("axa", "axa"), ("euro-africaine", "cea"), ("coris", "coris"), ("federale", "federale"), ("generation nouvelle", "gna"),
      ("africaine des assurances", "2aci"), ("loyale", "loyale"), ("millenium|sunu", "sunu"), ("matca", "matca"), ("mutuelle centrale", "mca"), ("interafricaine", "nsia"), ("saar", "saar"), ("seren", "serenity"), ("smabtp", "smabtp"),
      ("internationale d.assurances multi", "siam"), ("ivoirienne d.assurances mut", "sidam"), ("solidarite", "solidarite_africaine"), ("somat", "somat"), ("sonam", "sonam"), ("sonar|tropical", "tsa"), ("stane", "stane"), ("wafa", "wafa")]


def ids(name, seg):
    n = "".join(c for c in unicodedata.normalize("NFKD", name.lower()) if not unicodedata.combining(c)).replace("’", "'")
    for rx, i in (LIFE if seg == "life" else NL):
        if re.search(rx, n):
            return f"{i}_{'vie' if seg == 'life' else 'iard'}_ci"
    sys.exit("no id: " + name)


# the 2024 yearbook prints SanlamAllianz's 2023 as exactly Sanlam + Allianz: that sum is used, not the two separate pages of the 2023 yearbook
seen = F.insurers(B, ROOT, ED, "IVOIRE", ids, skip=lambda c, rep, y: rep == 2023 and y == 2023 and re.match("sanlamallianz|allianz", c))
F.market(B, ROOT, ED, "IVOIRE")
BR = "data/raw/fanaf_markets_2019_2023.pdf"  # 2019 is in no yearbook on FANAF's site: market totals only, in billions
for seg, tl, m, page, v in (("life", "total", "gross_premium", "2.2.1", 168.3), ("life", "total", "claims", "2.2.2", 117.9), ("life", "total", "commission", "2.2.4", 10.8), ("life", "total", "management_expenses", "2.2.4", 29.1),
                            ("life", "total", "ceded_premium", "2.2.5", 4.3), ("life", "total", "investment_income", "2.2.7", 29.2), ("non_life", "nl_total", "gross_premium", "2.3.1", 220.1), ("non_life", "nl_total", "gross_claims", "2.3.2", 107.1),
                            ("non_life", "nl_total", "commission", "2.3.4", 31.8)):
    B.add(2019, 2019, seg, "_market", "", m.replace("_", " "), tl, m, v * 1e9, BR, page, "FANAF markets 2019-2023, section " + page)
B.save(os.path.join(ROOT, "reference", "figures.csv"))
if "-v" in sys.argv:
    for c, d in sorted(seen.items()):
        print(c, {n: f"{min(y)}-{max(y)}" for n, y in d.items()})
