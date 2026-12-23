"""Shared by countries that use FANAF's yearbooks: insurer and market pages into kitlib rows."""
import os
import re

import fanaf

LIFE_CLASS = [(("ind", "d[ée]c[èe]s|cas de vie|Mixte|Compl"), "individual_life"), (("ind", "Epargne|capitalisation"), "investments"),
              (("col", "d[ée]c[èe]s|cas de vie|Mixte|Compl"), "group_life"), (("col", "Epargne|capitalisation"), "pensions"),
              (("", "Grande Branche"), "individual_life"), (("", "Collectives"), "group_life"), (("", "Capitalisation"), "investments"), (("", "Compl|Autres [Rr]isques"), "other_life"),
              ((None, "Acceptations"), "other_life")]
NL_CLASS = [("Accidents corporels et|Maladie|Accidents corporels", "nl_accident_health"), ("Automobile", "nl_motor"), ("Incendie", "nl_property"), ("RC G", "nl_liability"), ("Transport", "nl_marine_aviation"),
            ("Caution", "nl_bonds"), ("agricole", "nl_agriculture"), ("Autres [Rr]isques|Acceptations|D[ée]cennale", "nl_other")]
KEY = [("Produits financiers|Produits des placements", "investment_income"), ("^Commissions", "commission"), ("^Autres charges de l|^Frais G", "management_expenses"),
       ("^Primes c[ée]d[ée]es", "ceded_premium"), ("^R[ée]sultats? d.exploitation", "underwriting_result"), ("^R[ée]sultats? au [Bb]ilan|^R[ée]sultat net", "profit_after_tax"),
       ("^Marge r[ée]gle", "solvency_required"), ("^Marge dispo", "solvency_available"), ("^Actifs admis", "admitted_assets"), ("^Engagements R", "regulated_liabilities")]
SUBNAME = {"ind": "Individuelles: ", "col": "Collectives: ", "": ""}


def life_line(sub, lab):
    for (s, rx), line in LIFE_CLASS:
        if (s is None or s == sub) and re.search(rx, lab):
            return line


def nl_line(lab):
    return next((x for rx, x in NL_CLASS if re.search(rx, lab)), None)


def insurers(B, root, editions, country, ids, skip=lambda cid, report, year: False, unit=1000.0):
    seen = {}
    for rep, f in editions:
        for pg in fanaf.pages(os.path.join(root, f), country):
            if not pg["name"] or not pg["kind"]:
                continue
            seg, TL = pg["kind"], {"life": "total", "non_life": "nl_total"}[pg["kind"]]
            cid = ids(pg["name"], seg)
            V, sums = {}, {}
            for sec, sub, lab, y, col, v in pg["rows"]:
                what = "A" if sec.endswith("EMISSI") else "B" if re.search("PRESTA|SINIST", sec) else "C"
                V[(what, sub, lab, y, col)] = v
            years = sorted({k[3] for k in V})
            for y in years:
                def total(what, col):
                    t = [v for (w, s, lab, yy, c), v in V.items() if w == what and yy == y and c == col and re.match("Ensemble|Chiffre d", lab)]
                    d = [v for (w, s, lab, yy, c), v in V.items() if w == what and yy == y and c == col and re.match("Total aff", lab)]
                    return (t or d or [None])[0]
                gp = total("A", "v" if seg == "life" else "emises")
                if not gp or skip(cid, rep, y):
                    continue
                seen.setdefault(cid, {}).setdefault(pg["name"], []).append(y)
                put = lambda line, m, v, p, t: B.add(rep, y, seg, cid, pg["name"], p, line, m, v * unit, f, pg["page"], t)
                tA, tB, tC = "A - Emissions nettes", "B - Prestations versees" if seg == "life" else "B - Sinistralite", "C - Autres chiffres cles"
                for what, col, m, t in ((("A", "v", "gross_premium", tA), ("B", "v", "claims", tB)) if seg == "life" else
                                        (("A", "emises", "gross_premium", tA), ("A", "acquises", "gross_earned_premium", tA), ("B", "v", "gross_claims", tB))):
                    tot, s = total(what, col), 0.0
                    if tot is None:
                        continue
                    cl = []
                    for (w, sub, lab, yy, c), v in V.items():
                        if w != what or yy != y or c != col or re.match("Total|Ensemble|Chiffre d", lab):
                            continue
                        line = life_line(sub if lab != "Acceptations" else None, lab) if seg == "life" else nl_line(lab)
                        if line is None:
                            print("  no line:", f, pg["page"], sub, lab)
                            continue
                        s += v
                        cl.append((line, v, SUBNAME.get(sub, "") + lab))
                    put(TL, m, tot, "Ensemble", t)
                    if s and abs(s - tot) <= max(5, 0.03 * abs(tot)):  # classes that do not reach the total are left out
                        for line, v, p in cl:
                            if v:
                                put(line, m, v, p, t)
                    if any(v for _, v, p in cl if p != "Acceptations"):
                        B.check(f"{f} p{pg['page']} {pg['name']} {m} {y}", s, tot, 0.002)
                key = {}
                for (w, sub, lab, yy, c), v in V.items():
                    if w == "C" and yy == y:
                        for rx, m in KEY + [("^Part des r", "re_claims"), ("^Primes acquises aux", "re_earned")]:
                            if re.search(rx, lab):
                                key.setdefault(m, v)
                for m, v in key.items():
                    if not m.startswith("re_"):
                        put(TL, m, v, m.replace("_", " "), tC)
                if key.get("ceded_premium") is not None:
                    put(TL, "net_premium", gp - key["ceded_premium"], "Ensemble less Primes cedees", tC)
                if seg == "non_life":
                    pa, cs = total("A", "acquises"), total("B", "v")
                    if cs is not None and "re_claims" in key:
                        put(TL, "claims", cs - key["re_claims"], "Charges de sinistres less Part des reassureurs", tC)
                    if pa is not None and "re_earned" in key:
                        put(TL, "net_earned_premium", pa - key["re_earned"], "Primes acquises less Primes acquises aux reassureurs", tC)
    return seen


def market(B, root, editions, country, unit=1000.0):
    M = KEY + [("^Primes [ée]mises nettes", "gross_premium"), ("^Prestations [ée]chues", "claims"), ("^Charges de sinistres", "gross_claims"), ("^Primes acquises$|^Primes acquises [^a]", "gross_earned_premium"), ("^Part des r", "re_claims"), ("^Primes acquises aux", "re_earned")]
    for rep, f in editions:
        for pg in fanaf.pages(os.path.join(root, f), country):
            if pg["name"] or "MARCHE DE L" not in pg["text"]:
                continue
            seg = None
            whole = re.search(r"MARCHE DE L.ASSURANCE (NON VIE|VIE)", pg["text"])
            for part in re.split(r"(?=\([^)]*milliers[^)]*\)\s+[C-F] *[-–])", pg["text"]):
                h = re.match(r"\([^)]*\)\s+([C-F]) *[-–] *(.*)", part)
                if not h:
                    continue
                t = h[2].strip()
                seg = ("non_life" if "NON VIE" in t else "life") if "VIE" in t else ("non_life" if whole and whole[1] == "NON VIE" else "life")
                ys = re.search(r"(20\d\d)\s+(20\d\d)", part)
                if not ys:
                    continue
                TL = {"life": "total", "non_life": "nl_total"}
                got = {}
                for l in part.split("\n"):
                    lab = re.split(r"\s{2,}|\s-?\d", l.strip())[0]
                    v = [x for _, x in fanaf.numbers(l, len(l) - len(l.lstrip()) + len(lab))]
                    if len(v) < 2:
                        continue
                    if t.startswith("PRIMES EMISES"):
                        sg = {"vie": "life", "non vie": "non_life"}.get(lab.lower())
                        hits = [(sg, "gross_premium")] if sg else []
                    else:
                        hits = [(seg, m) for rx, m in M if re.search(rx, lab)][:1]
                    for sg, m in hits:
                        if sg == "life" and m == "gross_claims":
                            m = "claims"
                        for y, x in zip((int(ys[1]), int(ys[2])), v):
                            got.setdefault((sg, m, y), x)
                            if not m.startswith("re_"):
                                B.add(rep, y, sg, "_market", "", lab, TL[sg], m, x * unit, f, pg["page"], f"Le marche de l'assurance: {t}")
                for sg, y in {(k[0], k[2]) for k in got}:  # net figures, from the printed gross and reinsurance figures
                    for m, a, b in (("net_premium", "gross_premium", "ceded_premium"), ("claims", "gross_claims", "re_claims"), ("net_earned_premium", "gross_earned_premium", "re_earned")):
                        if (sg, a, y) in got and (sg, b, y) in got and (sg, m, y) not in got:
                            B.add(rep, y, sg, "_market", "", f"{a} less {b}".replace("_", " "), TL[sg], m, (got[sg, a, y] - got[sg, b, y]) * unit, f, pg["page"], f"Le marche de l'assurance: {t}")
