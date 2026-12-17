"""Step 3: models fitted on the training pair (2023/24 -> 2024/25), judged on the test pair (2024/25 -> 2025/26).

All models predict a RATE (non-penalty goals per 90 next season); totals use the minutes actually played next
season, the same as the baselines, so the comparison is fair.

  L1  linear: goals/90 and npxG/90 only               -> how much weight do goals and xG each deserve?
  L2  linear: + age, age squared, position, league   -> does context help?
  P2  Poisson regression with the same inputs (log link, minutes as exposure) -> suited to counts like goals
Linear models are weighted by next-season minutes, so a 3,000-minute season counts more than a 900-minute one.
"""
import os
from pathlib import Path
os.chdir(Path(__file__).resolve().parents[1])   # run from anywhere: paths below are relative to the repo root
import numpy as np
import pandas as pd
import statsmodels.api as sm
import statsmodels.formula.api as smf

from step2_baselines import prep  # same preparation as the baselines

tr, te = prep("data/pair_train.csv"), prep("data/pair_test.csv")
for d in (tr, te):
    d["age_c"] = d.age - 26                       # centre age so the age terms are easy to read
    d["l_npg90"] = np.log(d.npg90 + 0.05)         # logs for the Poisson model (0.05 avoids log of zero)
    d["l_npxg90"] = np.log(d.npxg90 + 0.05)
    d["expo"] = np.log(d.min_next / 90)

forms = {
    "L1": "npg90_next ~ npg90 + npxg90",
    "L2": "npg90_next ~ npg90 + npxg90 + age_c + I(age_c**2) + C(role) + C(comp)",
}
fits = {k: smf.wls(f, data=tr, weights=tr.min_next).fit() for k, f in forms.items()}
fits["P2"] = smf.glm("npg_next ~ l_npg90 + l_npxg90 + age_c + I(age_c**2) + C(role) + C(comp)", data=tr,
                     family=sm.families.Poisson(), offset=tr.expo).fit()


def evaluate(d, label):
    preds = {"B  baseline: npxG/90": d.npxg90 * d.min_next / 90}
    for k in ("L1", "L2"):
        preds[k] = fits[k].predict(d).clip(lower=0) * d.min_next / 90
    preds["P2"] = fits["P2"].predict(d, offset=d.expo)
    rows = []
    for name, p in preds.items():
        e = p - d.npg_next
        rows.append(dict(model=name, MAE=e.abs().mean(), RMSE=np.sqrt((e ** 2).mean()),
                         corr=np.corrcoef(p, d.npg_next)[0, 1], total_pred=p.sum()))
    print(f"\n{label}: {len(d)} players, actual non-penalty goals {int(d.npg_next.sum())}")
    print(pd.DataFrame(rows).set_index("model").round(3).to_string())
    return preds


evaluate(tr, "TRAINING PAIR (fitted here)")
preds = evaluate(te, "TEST PAIR (never seen)")

print("\nL1 COEFFICIENTS (how next season's goals/90 depends on last season)")
print(fits["L1"].params.round(3).to_string())
w = fits["L1"].params
print(f"-> share of weight on xG: {w['npxg90'] / (w['npxg90'] + w['npg90']):.0%}, on goals: {w['npg90'] / (w['npxg90'] + w['npg90']):.0%}")

print("\nL2 COEFFICIENTS")
print(pd.DataFrame({"coef": fits["L2"].params, "p": fits["L2"].pvalues}).round(3).to_string())

# save test predictions for the next step
out = te[["player", "born", "squad", "comp", "role", "age", "min", "npg", "npxg", "squad_next", "comp_next", "min_next", "npg_next"]].copy()
for k, p in preds.items():
    out[k.split()[0]] = p.values
out.to_csv("data/test_predictions.csv", index=False)
