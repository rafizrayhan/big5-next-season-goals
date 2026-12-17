"""Independent cross-check: rebuilds the key numbers straight from the three raw Kaggle files with separate code,
then checks them against page_numbers.json and against the text on the rendered pages."""
import os
from pathlib import Path
os.chdir(Path(__file__).resolve().parents[1])   # run from anywhere: paths below are relative to the repo root
import json
import re
import numpy as np
import pandas as pd

N = json.load(open("data/page_numbers.json"))
ok = []


def check(name, a, b, tol=1e-6):
    good = abs(a - b) <= tol
    ok.append(good)
    print(f"{'OK ' if good else 'FAIL'} {name}: independent {a:.4f} | pipeline {b:.4f}")


def load(path, m):
    d = pd.read_csv(path, low_memory=False)
    d = pd.DataFrame({k: d[v] for k, v in m.items()})
    d = d[d.comp.str.contains("Premier League|La Liga|Serie A|Bundesliga|Ligue 1", na=False)]
    d = d[d.player != "Vitinha"]
    d["born"] = pd.to_numeric(d.born, errors="coerce")
    d = d.dropna(subset=["born"])
    for c in ["min", "gls", "pk", "npxg"]:
        d[c] = pd.to_numeric(d[c], errors="coerce").fillna(0) if c in d else 0.0
    d = d.sort_values("min", ascending=False)
    g = d.groupby(["player", "born"]).agg(min=("min", "sum"), gls=("gls", "sum"), pk=("pk", "sum"), npxg=("npxg", "sum"),
                                          pos=("pos", "first"), comp=("comp", "first"))
    g["npg"] = g.gls - g.pk
    return g


s1 = load("data/raw/p2324.csv", dict(player="Player", born="Year_Born", comp="Competition", pos="Position", min="Playing Time_Min",
                                     gls="Performance_Gls", pk="Performance_PK", npxg="Expected_npxG"))
s2 = load("data/raw/p2425.csv", dict(player="Player", born="Born", comp="Comp", pos="Pos", min="Min", gls="Gls", pk="PK", npxg="npxG"))
s3 = load("data/raw/p2526.csv", dict(player="Player", born="Born", comp="Comp", pos="Pos", min="Min", gls="Gls", pk="PK"))


def pair(a, b):
    m = a.join(b, rsuffix="_n", how="inner")
    return m[(m["min"] >= 900) & (m.min_n >= 900) & ~m.pos.astype(str).str.startswith("GK")].copy()


tr, te = pair(s1, s2), pair(s2, s3)
check("training players", len(tr), N["n_train"])
check("test players", len(te), N["n_test"])
for d in (tr, te):
    d["g90"], d["x90"], d["g90n"] = d.npg / d["min"] * 90, d.npxg / d["min"] * 90, d.npg_n / d.min_n * 90
    d["role"] = d.pos.astype(str).str[:2].where(d.pos.astype(str).str[:2].isin(["FW", "MF"]), "DF")
mae = lambda rate, d: float((rate * d.min_n / 90 - d.npg_n).abs().mean())
check("miss using last season's goals", mae(te.g90, te), N["base"]["goals"])
check("miss using last season's xG", mae(te.x90, te), N["base"]["npxg"])
f = te[te.role == "FW"]
check("forwards: miss using xG", mae(f.x90, f), N["fw"]["npxg"])

# weighting via plain weighted least squares (numpy, not statsmodels)
X = np.c_[np.ones(len(tr)), tr.g90, tr.x90]; W = np.sqrt(tr.min_n.values)
beta = np.linalg.lstsq(X * W[:, None], tr.g90n.values * W, rcond=None)[0]
check("share of weight on xG", beta[2] / (beta[1] + beta[2]), N["w_xg"])

# 600-minute rule
ra = tr.groupby("role").apply(lambda g: g.npxg.sum() / g["min"].sum() * 90, include_groups=False)
shr = lambda d, K: (d.npxg + d.role.map(ra) * K / 90) / (d["min"] + K) * 90
check("600-minute rule, test miss", mae(shr(te, 600), te), N["K"]["600"]["test"])
best = min([0, 300, 600, 900, 1200, 1800, 2400], key=lambda K: mae(shr(tr, K), tr))
check("best K chosen on training", best, N["best_K"])

# hot finishers
t = te[te.npxg >= 3].copy(); t["o"] = t.g90 - t.x90
t["q"] = pd.qcut(t.o, 4, labels=False)
top = t[t.q == 3]
check("hottest group goals/90, season 1", top.g90.mean(), N["hot"]["most_above"]["g1"])
check("hottest group goals/90, season 2", top.g90n.mean(), N["hot"]["most_above"]["g2"])

# top-12 by prediction
te["pred"] = shr(te, 600) * te.min_n / 90
t12 = te.sort_values("pred", ascending=False).head(12)
check("top-12 predicted total", t12.pred.sum(), sum(r["pred"] for r in N["top"]))
check("top-12 actual total", t12.npg_n.sum(), sum(r["actual"] for r in N["top"]))
check("share within 2 goals", ((te.pred - te.npg_n).abs() <= 2).mean(), N["within2_all"])

# text on the pages
html = re.sub(r"<[^>]+>", " ", open("out/carousel.html", encoding="utf-8").read())
html = re.sub(r"\s+", " ", html)
claims = {"79%": f"{N['w_xg']:.0%}", "16%": f"{1 - N['base']['npxg'] / N['base']['goals']:.0%}",
          "1.71": f"{N['base']['average']:.2f}", "1.65": f"{N['base']['goals']:.2f}", "1.38": f"{N['base']['npxg']:.2f}",
          "2.64": f"{N['fw']['goals']:.2f}", "2.23": f"{N['fw']['npxg']:.2f}", "1.35": f"{N['K']['600']['test']:.2f}",
          "940": str(N["n_test"]), "78%": f"{N['within2_all']:.0%}", "0.48": f"{N['hot']['most_above']['g1']:.2f}",
          "0.30": f"{N['hot']['most_above']['g2']:.2f}", "0.33": f"{N['hot']['most_above']['x1']:.2f}",
          "Predicted 169": f"Predicted {sum(r['pred'] for r in N['top']):.0f}", "actual 179": f"actual {sum(r['actual'] for r in N['top'])}"}
for shown, expected in claims.items():
    good = shown == expected and shown in html
    ok.append(good)
    print(f"{'OK ' if good else 'FAIL'} page text '{shown}' (data says '{expected}', on page: {shown in html})")

# named surprises on page 5: Kane biggest above, Evanilson/Kean furthest below among the 12
d12 = {r["player"]: r["actual"] - r["pred"] for r in N["top"]}
srt = sorted(d12, key=d12.get)
good = max(d12, key=d12.get) == "Harry Kane" and set(srt[:2]) == {"Evanilson", "Moise Kean"}
ok.append(good); print(f"{'OK ' if good else 'FAIL'} page 5 named surprises (Kane top; Evanilson, Kean bottom)")

print(f"\n{sum(ok)} of {len(ok)} checks passed")
