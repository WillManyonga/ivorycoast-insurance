"""Read the insurer pages of FANAF's yearbooks ("Annuaire des societes membres").

One page per insurer: A = premium by class, B = claims by class, C = other key figures; two years side by side,
thousands of CFA francs. pages(pdf, country) yields dict(page, name, kind, rows=[(section, sub, label, year, col, value)]).
col is 'v' (one figure a year) or 'emises'/'acquises' (written/earned premium, non-life section A).
"""
import re
import subprocess

NUM = re.compile(r"(?<![\d,])(-?\s?\d{1,3}(?: \d{3})+|-?\d+)(?![\d,]|\s?%)(?! \d{3}(?!\d))")
PCT = re.compile(r"-?\d{1,3}(?: \d{3})*,\d+\s?%|-?\d+,\d+\s?%|-?\d+\s?%")


def text(pdf):
    return subprocess.run(["pdftotext", "-layout", pdf, "-"], capture_output=True, text=True).stdout.split("\f")


def numbers(line, start):
    s = PCT.sub(lambda m: "\x00" * len(m[0]), line)
    s = s[:start].translate({i: " " for i in range(48, 58)}) + s[start:] if start else s
    out = []
    for m in NUM.finditer(s):
        t = m[1].replace(" ", "")
        if len(t.strip("-")) <= 12:
            out.append(((m.start(1) + m.end(1)) / 2, float(t)))
    return out


def parse(page):
    lines, sec, sub, ys, rows = page.split("\n"), None, "", None, []
    kind = "life" if re.search(r"cas de vie|Grande Branche", page) else "non_life" if "Accidents corporels" in page else None
    for l in lines:
        t = l.strip()
        m = re.search(r"\b([A-E]) *[-–—] *(EMISSION|PRIMES|PRESTATION|SINISTR|AUTRES CH|RESULT|CHIFFRES|EMPLOI|NOMBRE|ACTIF)", l)
        if m and not re.match(r"Total", t):
            sec, sub, ys = m[1] + ":" + m[2][:6], "", None
            mk = re.search(r"MARCHE (NON VIE|VIE)", l)
            continue
        if re.search(r"Assurances individuelles", l):
            sub = "ind"
            continue
        if re.search(r"Assurances collectives", l):
            sub = "col"
            continue
        y = [(m.start() + 2, int(m[0])) for m in re.finditer(r"\b20[012]\d\b", l)]
        if sec and len(y) == 2 and y[1][1] == y[0][1] + 1 and not NUM.search(re.sub(r"\b20[012]\d\b", "", l)):
            ys = y
            continue
        if not (sec and ys and re.match(r"[A-Za-zÉéR]", t)):
            continue
        lab = re.split(r"\s{2,}|\s-?\d|\s-\s", t)[0].strip()
        nums = numbers(l, l.index(t) + len(lab))
        if not nums:
            continue
        mid = (ys[0][0] + ys[1][0]) / 2
        if sec.endswith("EMISSI") and kind == "non_life":
            if len(nums) == 4:
                pick = list(zip([ys[0][1]] * 2 + [ys[1][1]] * 2, ["emises", "acquises"] * 2, [v for _, v in nums]))
            elif len(nums) == 2:
                a = [ys[0][1] if p < mid else ys[1][1] for p, _ in nums]
                pick = [(a[0], "emises", nums[0][1]), (a[1], "acquises" if a[0] == a[1] else "emises", nums[1][1])]
            else:
                pick = []
                for p, v in nums:
                    k = 0 if p < mid else 1
                    pick.append((ys[k][1], "emises" if p < ys[k][0] else "acquises", v))
        elif len(nums) >= 2:
            pick = [(ys[0][1], "v", nums[0][1]), (ys[1][1], "v", nums[1][1])]
        else:
            pick = [(min(ys, key=lambda q: abs(q[0] - nums[0][0]))[1], "v", nums[0][1])]
        for yy, c, v in pick:
            rows.append((sec, sub, lab, yy, c, v))
    return kind, rows


def pages(pdf, country):
    for i, p in enumerate(text(pdf)):
        m = re.search(r"^\s*Pays\s+(.*)$", p, re.I | re.M)
        if not (m and re.search(country, m[1], re.I)):
            continue
        n = re.search(r"NOM DE LA SOCI\S*\s*(.*)", p)
        kind, rows = parse(p)
        yield dict(page=i + 1, name=re.sub(r"\s+", " ", n[1]).strip() if n else None, kind=kind, rows=rows, text=p)
