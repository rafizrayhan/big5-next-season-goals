"""Step 5a: every number the pages use, computed once and saved to page_numbers.json (and printed for checking)."""
import os
from pathlib import Path
os.chdir(Path(__file__).resolve().parents[1])   # run from anywhere: paths below are relative to the repo root
import json
import numpy as np
import pandas as pd
import statsmodels.formula.api as smf

from step2_baselines import prep

tr, te = prep("data/pair_train.csv"), prep("data/pair_test.csv")
N = {}
mae = lambda p, d: float((p - d.npg_next).abs().mean())

# baselines on the test pair
N["base"] = {"goals": mae(te.npg90 * te.min_next / 90, te), "npxg": mae(te.npxg90 * te.min_next / 90, te)}
avg = tr.groupby(["comp_next", "role"]).apply(lambda g: g.npg_next.sum() / g.min_next.sum() * 90, include_groups=False).rename("a").reset_index()
t2 = te.merge(avg, on=["comp_next", "role"], how="left")
N["base"]["average"] = mae(t2.a * t2.min_next / 90, t2)
f = te[te.role == "FW"]
N["fw"] = {"n": len(f), "goals": mae(f.npg90 * f.min_next / 90, f), "npxg": mae(f.npxg90 * f.min_next / 90, f)}
N["n_train"], N["n_test"] = len(tr), len(te)

# weighting: goals v npxG (L1)
l1 = smf.wls("npg90_next ~ npg90 + npxg90", data=tr, weights=tr.min_next).fit()
N["w_xg"] = float(l1.params.npxg90 / (l1.params.npxg90 + l1.params.npg90))

# every model from steps 3 and 4, refitted here so the page numbers come straight from the data
import statsmodels.api as sm
from sklearn.ensemble import RandomForestRegressor
for d in (tr, te):
    d["age_c"] = d.age - 26
    d["l_npg90"], d["l_npxg90"] = np.log(d.npg90 + 0.05), np.log(d.npxg90 + 0.05)
    d["expo"] = np.log(d.min_next / 90)
l2 = smf.wls("npg90_next ~ npg90 + npxg90 + age_c + I(age_c**2) + C(role) + C(comp)", data=tr, weights=tr.min_next).fit()
p2 = smf.glm("npg_next ~ l_npg90 + l_npxg90 + age_c + I(age_c**2) + C(role) + C(comp)", data=tr,
             family=sm.families.Poisson(), offset=tr.expo).fit()
feat = lambda d: pd.get_dummies(d[["npg90", "npxg90", "age", "role", "comp"]], columns=["role", "comp"], dtype=float)
Xtr = feat(tr); Xte = feat(te).reindex(columns=Xtr.columns, fill_value=0)
rf = RandomForestRegressor(n_estimators=500, min_samples_leaf=20, random_state=7, n_jobs=-1).fit(Xtr, tr.npg90_next, sample_weight=tr.min_next)
N["models"] = {"xg_only": N["base"]["npxg"],
               "blend": mae(l1.predict(te).clip(lower=0) * te.min_next / 90, te),
               "context": mae(l2.predict(te).clip(lower=0) * te.min_next / 90, te),
               "poisson": mae(p2.predict(te, offset=te.expo), te),
               "forest": mae(pd.Series(rf.predict(Xte), index=te.index) * te.min_next / 90, te)}
N["age_p"] = float(l2.pvalues["age_c"])

# 600-minute rule: K chosen on training, reported on both
ra = tr.groupby("role").apply(lambda g: g.npxg.sum() / g["min"].sum() * 90, include_groups=False)
shr = lambda d, K: (d.npxg + d.role.map(ra) * K / 90) / (d["min"] + K) * 90
N["K"] = {int(K): {"train": mae(shr(tr, K) * tr.min_next / 90, tr), "test": mae(shr(te, K) * te.min_next / 90, te)}
          for K in (0, 300, 600, 900, 1200, 1800, 2400)}
N["best_K"] = min(N["K"], key=lambda k: N["K"][k]["train"])
te["pred"] = shr(te, N["best_K"]) * te.min_next / 90
N["within2_all"] = float(((te.pred - te.npg_next).abs() <= 2).mean())
N["within2_fw"] = float(((te.pred - te.npg_next).abs() <= 2)[te.role == "FW"].mean())

# hot finishers (test pair, 3+ npxG in season 1)
t = te[te.npxg >= 3].copy()
t["over90"] = t.npg90 - t.npxg90
t["g"] = pd.qcut(t.over90, 4, labels=["most_below", "below", "above", "most_above"])
N["hot"] = {k: {"n": int(len(g)), "g1": float(g.npg90.mean()), "x1": float(g.npxg90.mean()), "g2": float(g.npg90_next.mean())}
            for k, g in t.groupby("g", observed=True)}

# the 12 players the model expected to score most in 2025/26 (600-minute rule)
# chosen by PREDICTION, not by result: picking the top actual scorers would guarantee they beat the prediction
top = te.sort_values("pred", ascending=False).head(12)
N["top"] = [{"player": r.player, "squad": r.squad_next, "pred": float(r.pred), "actual": int(r.npg_next),
             "g1": int(r.npg), "x1": float(r.npxg)} for r in top.itertuples()]

json.dump(N, open("data/page_numbers.json", "w"), indent=1)
print(json.dumps({k: v for k, v in N.items() if k not in ("top", "K", "hot")}, indent=1, default=float))
for r in N["top"]:
    print(f"{r['player']:22s} {r['squad']:22s} pred {r['pred']:5.1f}  actual {r['actual']:3d}")
