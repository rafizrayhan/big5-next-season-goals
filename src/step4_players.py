"""Step 4: the model on real players (test pair), plus a random forest check.

Uses model P2 (Poisson, best on the test pair) from step 3's saved predictions.
'Biggest misses' are judged in goals over the season; a player whose club or league changed is flagged,
because the model only knows his old team.
"""
import os
from pathlib import Path
os.chdir(Path(__file__).resolve().parents[1])   # run from anywhere: paths below are relative to the repo root
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor

from step2_baselines import prep

P = pd.read_csv("data/test_predictions.csv")
# the two FBref files write some club names differently; map them so a renamed club doesn't count as a move
SAME = {"Betis": "Real Betis", "Eint Frankfurt": "Eintracht Frankfurt", "Newcastle Utd": "Newcastle United",
        "Nott'ham Forest": "Nottingham Forest", "Paris S-G": "Paris Saint-Germain", "St. Pauli": "St Pauli",
        "Tottenham": "Tottenham Hotspur", "West Ham": "West Ham United"}
P["moved"] = np.where(P.squad.replace(SAME) != P.squad_next, "moved", "")
P["miss"] = P.npg_next - P.P2
cols = ["player", "squad", "squad_next", "role", "age", "npg", "npxg", "min_next", "npg_next", "P2", "B", "miss", "moved"]

print("TOP 20 NON-PENALTY SCORERS IN 2025/26: predicted (P2, from 2024/25) v actual")
print(P.sort_values("npg_next", ascending=False)[cols].head(20).round(1).to_string(index=False))

print("\nSCORED MOST ABOVE THE PREDICTION")
print(P.sort_values("miss", ascending=False)[cols].head(10).round(1).to_string(index=False))
print("\nSCORED MOST BELOW THE PREDICTION")
print(P.sort_values("miss")[cols].head(10).round(1).to_string(index=False))

fw = P[P.role == "FW"]
print(f"\nForwards: {len(fw)} | within 2 goals of P2: {(fw.miss.abs() <= 2).mean():.0%} | within 3: {(fw.miss.abs() <= 3).mean():.0%}")
print(f"Everyone: within 2 goals: {(P.miss.abs() <= 2).mean():.0%}")
mv = P.groupby(P.moved == "moved").miss.agg(lambda s: s.abs().mean())
print(f"Average miss: stayed at club {mv[False]:.2f} | moved club {mv[True]:.2f}  (moved: {(P.moved == 'moved').sum()} players)")

# ---- random forest check (same inputs as L2/P2) ----
tr, te = prep("data/pair_train.csv"), prep("data/pair_test.csv")
feat = lambda d: pd.get_dummies(d[["npg90", "npxg90", "age", "role", "comp"]], columns=["role", "comp"], dtype=float)
Xtr, Xte = feat(tr), feat(te).reindex(columns=feat(tr).columns, fill_value=0)
rf = RandomForestRegressor(n_estimators=500, min_samples_leaf=20, random_state=7, n_jobs=-1)
rf.fit(Xtr, tr.npg90_next, sample_weight=tr.min_next)
rf_pred = rf.predict(Xte) * te.min_next / 90
e = rf_pred - te.npg_next
print(f"\nRANDOM FOREST on the test pair: MAE {e.abs().mean():.3f} | RMSE {np.sqrt((e ** 2).mean()):.3f} | corr {np.corrcoef(rf_pred, te.npg_next)[0, 1]:.3f}")
print("Feature importance:", pd.Series(rf.feature_importances_, Xtr.columns).sort_values(ascending=False).round(3).head(6).to_dict())
