"""Step 5b: carousel pages (1080x1350) from page_numbers.json, same dark slate style as the earlier carousels."""
import os
from pathlib import Path
os.chdir(Path(__file__).resolve().parents[1])   # run from anywhere: paths below are relative to the repo root
import asyncio
import json
from pathlib import Path
from playwright.async_api import async_playwright

ROOT = Path(__file__).resolve().parents[1]
N = json.load(open(ROOT / "data/page_numbers.json"))
FONTDIR, OUT = ROOT / "fonts", ROOT / "out"
OUT.mkdir(exist_ok=True)


def _ff(fam, f, w):
    return f"@font-face{{font-family:{fam};src:url('{(FONTDIR / f).as_uri()}') format('woff2');font-weight:{w}}}"


FONTS = "".join([_ff("BS", "big-shoulders-display-latin-800-normal.woff2", 800), _ff("BSX", "big-shoulders-display-latin-ext-800-normal.woff2", 800)]
                + [_ff("FT", f"figtree-latin-{w}-normal.woff2", w) + _ff("FTX", f"figtree-latin-ext-{w}-normal.woff2", w) for w in (400, 500, 600, 700, 800)])
XG, GOAL, BAD, AMB, MUT, INK, SUB = "#5aa9e6", "#f2a541", "#e5534b", "#2bb886", "#b3c0c5", "#e8eeeb", "#dbe3e6"
REPO = "github.com/rafizrayhan/big5-next-season-goals"
FOOT = "Big 5 leagues · 2023/24 to 2025/26 · data: FBref via Kaggle (Opta xG)"

CSS = f"""<style>{FONTS}
*{{box-sizing:border-box;margin:0;padding:0}} body{{background:#111}}
.s{{width:1080px;height:1350px;position:relative;overflow:hidden;background:#1d2b33;color:{INK};font-family:FT,FTX,sans-serif;
   padding:70px 72px 0;display:flex;flex-direction:column;page-break-after:always}}
.k{{font-weight:700;font-size:21px;letter-spacing:.18em;text-transform:uppercase;color:{AMB}}}
.h{{font-family:BS,BSX,sans-serif;font-weight:800;text-transform:uppercase;font-size:86px;line-height:.9;margin-top:16px}}
.sub{{font-size:25px;line-height:1.38;color:#d0dadd;margin-top:20px;max-width:920px}}
.body{{flex:1;display:flex;flex-direction:column;justify-content:flex-start;padding:46px 0 18px}}
.foot{{flex:none;height:92px;border-top:1px solid #364850;display:flex;justify-content:space-between;align-items:center;font-size:17px;color:{MUT}}}
.foot b{{color:{INK};font-weight:700}}
.num{{font-variant-numeric:tabular-nums;font-weight:800}}
.panel{{background:#26363f;border:1px solid #364850;border-radius:20px}}
.note{{font-size:21px;line-height:1.45;color:{SUB}}}
.lab{{font-size:15px;font-weight:700;letter-spacing:.12em;text-transform:uppercase;color:{MUT}}}
</style>"""


def page(kicker, head, sub, body):
    return f"""<section class="s"><div class="k">{kicker}</div><div class="h">{head}</div><div class="sub">{sub}</div>
<div class="body">{body}</div><div class="foot"><span>{FOOT}</span><b>Rafiz Rayhan</b></div></section>"""


def tile(label, value, note, c):
    return f"""<div class="panel" style="flex:1;padding:32px 28px 30px;border-top:6px solid {c};border-radius:0 0 20px 20px">
 <div class="lab" style="color:{c}">{label}</div><div class="num" style="font-size:78px;line-height:1;margin-top:14px">{value}</div>
 <div class="note" style="font-size:19px;margin-top:10px">{note}</div></div>"""


def key(items):
    return "".join(f'<span style="display:inline-flex;align-items:center;gap:8px;margin-right:24px"><i style="width:16px;height:16px;border-radius:4px;{css};display:inline-block"></i>{t}</span>' for css, t in items)


b, fw = N["base"], N["fw"]
gain = 1 - b["npxg"] / b["goals"]
pages = []

# 1 cover --------------------------------------------------------------------------------------------------
cover = f"""<div style="display:flex;gap:18px">
 {tile("Trust xG", f"{N['w_xg']:.0%}", "of the weight goes on xG, 21% on goals", XG)}
 {tile("Smaller misses", f"{gain:.0%}", "closer predictions using xG instead of goals", AMB)}
 {tile("Simple rule", f"{N['best_K']}", "minutes of an average player, added to every season", GOAL)}</div>
<div class="panel note" style="padding:32px 34px;margin-top:26px;font-size:24px;line-height:1.55">
 I used every outfield player in the Big 5 leagues with 900+ minutes in back-to-back seasons. A model learned from 2023/24 to 2024/25,
 then predicted 2025/26 goals for <b>{N['n_test']} players it had never seen</b>.
 <div style="margin-top:14px;font-size:19px;color:{MUT}">Swipe →</div></div>"""
p = page("Big 5 leagues · predicting next season", "Goals or xG:<br>which one<br>predicts the future?",
         "If you want to know how many goals a player will score next season, what should you look at?", cover)
pages.append(p.replace('class="h"', 'class="h" style="font-size:108px"', 1))

# 2 baselines ----------------------------------------------------------------------------------------------
def hbar(label, v, mx, c, sub):
    w = v / mx * 870
    return f"""<div style="margin-bottom:34px"><div style="display:flex;justify-content:space-between;align-items:baseline">
 <div style="font-size:22px;font-weight:800">{label}</div><div class="num" style="font-size:38px;color:{c}">{v:.2f}</div></div>
 <div style="height:40px;background:#1d2b33;border-radius:8px;margin-top:10px"><div style="width:{w:.0f}px;height:40px;background:{c};border-radius:6px"></div></div>
 <div style="font-size:18px;color:{MUT};margin-top:8px">{sub}</div></div>"""


mx = 1.9
body2 = f"""<div class="panel" style="padding:34px 36px 8px">
 <div class="lab" style="margin-bottom:28px">Average miss per player, goals in 2025/26 (smaller is better)</div>
 {hbar("Assume he's an average player for his league and position", b['average'], mx, "#6a7c84", "the floor every method should beat")}
 {hbar("Same goals per 90 as last season", b['goals'], mx, GOAL, f"only {b['average'] - b['goals']:.2f} better than assuming everyone is average")}
 {hbar("Same xG per 90 as last season", b['npxg'], mx, XG, f"{gain:.0%} smaller misses than using goals")}</div>
<div style="display:flex;gap:18px;margin-top:20px">
 <div class="panel" style="flex:1;padding:22px 26px"><div class="lab">Forwards only ({fw['n']})</div>
  <div style="display:flex;gap:26px;margin-top:10px"><div><div class="num" style="font-size:52px;color:{GOAL}">{fw['goals']:.2f}</div><div style="font-size:17px;color:{MUT}">miss using goals</div></div>
  <div><div class="num" style="font-size:52px;color:{XG}">{fw['npxg']:.2f}</div><div style="font-size:17px;color:{MUT}">miss using xG</div></div></div></div>
 <div class="panel note" style="flex:1.2;padding:26px 28px;font-size:22px;display:flex;align-items:center">Goals carry a lot of luck. A season of goals tells you only a little more than knowing a player's position and league.</div></div>"""
pages.append(page("The test", "xG beats<br>goals", f"Three simple guesses for {N['n_test']} players' 2025/26 goals, using only their 2024/25 numbers.", body2))

# 3 hot finishers ------------------------------------------------------------------------------------------
H = N["hot"]
groups = [("most_above", "Scored most<br>above xG"), ("above", "Above"), ("below", "Below"), ("most_below", "Scored most<br>below xG")]
mxh = 0.5
bars = ""
for k, lab in groups:
    g = H[k]
    col = lambda v, c: f'<div style="display:flex;flex-direction:column;align-items:center;justify-content:flex-end;height:470px;width:62px"><div class="num" style="font-size:20px;margin-bottom:6px">{v:.2f}</div><div style="width:62px;height:{v / mxh * 420:.0f}px;background:{c};border-radius:6px 6px 0 0"></div></div>'
    bars += f"""<div style="display:flex;flex-direction:column;align-items:center">
 <div style="display:flex;gap:8px;align-items:flex-end;border-bottom:2px solid #6a7c84">{col(g['g1'], GOAL)}{col(g['x1'], XG)}{col(g['g2'], INK)}</div>
 <div style="font-size:18px;font-weight:700;text-align:center;margin-top:12px;line-height:1.25;height:46px">{lab}</div></div>"""
top_g = H["most_above"]
body3 = f"""<div class="panel" style="padding:26px 30px 22px">
 <div class="lab" style="margin-bottom:18px">Non-penalty goals per 90 · 4 groups of {top_g['n']} players by 2024/25 finishing</div>
 <div style="display:flex;justify-content:space-between">{bars}</div>
 <div style="font-size:18px;color:{SUB};margin-top:18px">{key([(f"background:{GOAL}", "goals, 2024/25"), (f"background:{XG}", "xG, 2024/25"), (f"background:{INK}", "goals, 2025/26")])}</div></div>
<div class="panel note" style="padding:22px 28px;margin-top:20px">
 The hottest finishers scored <b>{top_g['g1']:.2f}</b> a game from chances worth <b>{top_g['x1']:.2f}</b>. The next season: <b>{top_g['g2']:.2f}</b>, almost exactly their xG.
 The unluckiest improved, from {H['most_below']['g1']:.2f} to {H['most_below']['g2']:.2f}, but stayed short of their xG ({H['most_below']['x1']:.2f}).</div>"""
pages.append(page("Hot finishers", "Back to<br>earth", f"Players with 3+ xG in 2024/25, split by how far their goals were above or below their xG.", body3))

# 4 weighting + model comparison ---------------------------------------------------------------------------
wx = N["w_xg"]
body4 = f"""<div class="panel" style="padding:28px 32px">
 <div class="lab" style="margin-bottom:16px">When a model decides how much to trust each number</div>
 <div style="display:flex;height:110px;border-radius:12px;overflow:hidden">
  <div style="width:{wx * 100:.1f}%;background:{XG};display:flex;align-items:center;padding-left:24px"><span class="num" style="font-size:44px;color:#10202a">xG {wx:.0%}</span></div>
  <div style="flex:1;background:{GOAL};display:flex;align-items:center;justify-content:center"><span class="num" style="font-size:30px;color:#10202a">goals {1 - wx:.0%}</span></div></div>
 <div class="note" style="margin-top:16px">Goals aren't useless: some finishing skill carries over. But xG is worth about four times as much.</div></div>
<div class="panel" style="padding:24px 32px;margin-top:20px">
 <div class="lab" style="margin-bottom:12px">Every model tried, average miss on the test season</div>
 <table style="width:100%;border-collapse:collapse;font-size:23px;color:{INK}">
 {''.join(f'<tr style="border-top:1px solid #364850"><td style="padding:15px 0">{n}</td><td class="num" style="text-align:right;color:{c}">{v:.2f}</td></tr>' for n, v, c in [
     ("Last season's xG per 90", N['models']['xg_only'], INK), ("xG and goals blended", N['models']['blend'], INK),
     ("+ age, position, league", N['models']['context'], INK), ("Poisson regression", N['models']['poisson'], INK),
     ("Random forest", N['models']['forest'], INK), (f"xG + {N['best_K']} minutes of an average player", N['K'][str(N['best_K'])]['test'], AMB)])}
 </table>
 <div style="font-size:17px;color:{MUT};margin-top:10px">Age made no difference once xG was known. Forwards score a little more than their xG suggests; Premier League players a little less.</div></div>"""
pages.append(page("The model", "Trust xG<br>four times more", "Fitted on 2023/24 to 2024/25, judged on 2025/26, which the models never saw.", body4))

# 5 predicted v actual -------------------------------------------------------------------------------------
mxp = 27
rows = ""
for r in N["top"]:
    x = lambda v: v / mxp * 470
    lo, hi = min(r["pred"], r["actual"]), max(r["pred"], r["actual"])
    c = AMB if abs(r["actual"] - r["pred"]) <= 2 else (XG if r["actual"] > r["pred"] else BAD)
    rows += f"""<div style="display:flex;align-items:center;height:52px;border-top:1px solid #364850">
 <div style="width:230px"><div style="font-size:20px;font-weight:800">{r['player']}</div><div style="font-size:15px;color:{MUT}">{r['squad']}</div></div>
 <div style="position:relative;width:490px;height:40px">
  <div style="position:absolute;left:{x(lo):.0f}px;width:{x(hi) - x(lo):.0f}px;top:19px;height:3px;background:{c};opacity:.6"></div>
  <div style="position:absolute;left:{x(r['pred']) - 9:.0f}px;top:11px;width:18px;height:18px;border-radius:50%;border:3px solid {INK};background:#26363f"></div>
  <div style="position:absolute;left:{x(r['actual']) - 9:.0f}px;top:11px;width:18px;height:18px;border-radius:50%;background:{c}"></div></div>
 <div class="num" style="width:110px;text-align:right;font-size:20px">{r['pred']:.0f} → {r['actual']}</div></div>"""
body5 = f"""<div class="panel" style="padding:20px 28px 14px">
 <div class="lab" style="margin-bottom:10px">The 12 players the model expected to score most in 2025/26 (non-penalty)</div>{rows}
 <div style="font-size:17px;color:{SUB};margin-top:14px">{key([(f"border:3px solid {INK};border-radius:50%", "predicted"), (f"background:{AMB};border-radius:50%", "within 2"), (f"background:{XG};border-radius:50%", "beat it"), (f"background:{BAD};border-radius:50%", "fell short")])}</div></div>
<div class="panel note" style="padding:18px 26px;margin-top:18px;font-size:20px">Predicted {sum(r['pred'] for r in N['top']):.0f}, actual {sum(r['actual'] for r in N['top'])} in total.
 Kane's 26 was the biggest surprise; Kean and Evanilson fell furthest short. Across all {N['n_test']} players, {N['within2_all']:.0%} landed within 2 goals.</div>"""
pages.append(page("Real players", "Predicted<br>v actual", "The 12 players the model rated highest, chosen before looking at results, so the test is fair.", body5))

# 6 the 600-minute rule ------------------------------------------------------------------------------------
K = N["K"]
ks = [int(k) for k in K]
W, Hh = 860, 300
xs = lambda k: 40 + k / 2400 * (W - 80)
lo_, hi_ = 1.30, 1.56
ys = lambda v: Hh - (v - lo_) / (hi_ - lo_) * (Hh - 30)
line = lambda key_, c: (f'<polyline points="{" ".join(f"{xs(k):.0f},{ys(K[str(k)][key_]):.0f}" for k in ks)}" fill="none" stroke="{c}" stroke-width="4"/>'
                        + "".join(f'<circle cx="{xs(k):.0f}" cy="{ys(K[str(k)][key_]):.0f}" r="7" fill="{c}"/>' for k in ks))
bk = N["best_K"]
svg = f"""<svg width="{W}" height="{Hh + 50}" viewBox="0 0 {W} {Hh + 50}" style="overflow:visible;display:block">
 <line x1="{xs(bk):.0f}" y1="10" x2="{xs(bk):.0f}" y2="{Hh}" stroke="{AMB}" stroke-width="2" stroke-dasharray="6 5"/>
 <text x="{xs(bk) + 10:.0f}" y="28" font-size="18" font-weight="700" fill="{AMB}" font-family="FT,FTX,sans-serif">best on the training seasons: {bk} min</text>
 {line('train', MUT)}{line('test', XG)}
 {''.join(f'<text x="{xs(k):.0f}" y="{Hh + 32}" text-anchor="middle" font-size="16" fill="{MUT}" font-family="FT,FTX,sans-serif">{k}</text>' for k in ks)}
 <text x="{W / 2:.0f}" y="{Hh + 56}" text-anchor="middle" font-size="16" fill="{MUT}" font-family="FT,FTX,sans-serif">minutes of an average player added</text></svg>"""
body6 = f"""<div class="panel" style="padding:26px 30px 30px">
 <div class="lab" style="margin-bottom:14px">Average miss per player (smaller is better)</div>{svg}
 <div style="font-size:18px;color:{SUB};margin-top:20px">{key([(f"background:{MUT}", "training seasons (23/24 → 24/25)"), (f"background:{XG}", "test season (24/25 → 25/26)")])}</div></div>
<div class="panel note" style="padding:20px 28px;margin-top:20px">A player with 1,000 minutes and great xG may just have had a lucky few months. Adding {bk} minutes of a typical player for his
 position pulls small samples back towards normal and barely touches regular starters. It cut the miss from {K['0']['test']:.2f} to {K[str(bk)]['test']:.2f}, as good as the best model tried.</div>"""
pages.append(page("The simple rule", f"Add {bk}<br>minutes", "Low-minute players' xG is noisy. How much should you pull it towards the average?", body6))

# 7 closing ------------------------------------------------------------------------------------------------
items = [(XG, "Look at xG, not goals.", f"It predicts next season's goals with {gain:.0%} smaller misses."),
         (GOAL, "Expect hot finishers to cool.", f"The hottest group fell from {top_g['g1']:.2f} to {top_g['g2']:.2f} goals per 90, back to their xG."),
         (AMB, f"Don't trust small samples.", f"Adding {bk} minutes of an average player matched the best model tried."),
         (MUT, "Some things no model sees.", "Moves, injuries and new roles: Kane's 26 and Kean's 6 were both surprises.")]
body7 = "".join(f"""<div class="panel" style="padding:28px 30px;margin-bottom:18px;border-left:6px solid {c};border-radius:0 20px 20px 0">
 <div style="font-size:28px;font-weight:800">{t}</div><div class="note" style="margin-top:4px">{d}</div></div>""" for c, t, d in items)
body7 += f"""<div class="panel" style="padding:28px 30px;margin-top:8px"><div style="font-size:34px;font-weight:800;line-height:1.25">Which striker's 2025/26 surprised you most?</div>
 <div style="font-size:17px;color:{MUT};margin-top:10px">Three seasons, one test season: tendencies, not certainties.</div></div>"""
pages.append(page("What it means", "Four<br>lessons", "For scouts, fantasy managers and anyone arguing about a striker's form.", body7))

N_P = len(pages)
pages = [pg.replace("<b>Rafiz Rayhan</b>", f"<b>Rafiz Rayhan · {i + 1} / {N_P}</b>") for i, pg in enumerate(pages)]
pages[-1] = pages[-1].replace(FOOT, f"Code and data: <b>{REPO}</b>")
html = f"<html><head><meta charset='utf-8'>{CSS}<style>@page{{size:1080px 1350px;margin:0}}</style></head><body>{''.join(pages)}</body></html>"
(OUT / "carousel.html").write_text(html, encoding="utf-8")


async def main():
    async with async_playwright() as p:
        br = await p.chromium.launch(); pg = await br.new_page(viewport={"width": 1080, "height": 1350})
        await pg.goto((OUT / "carousel.html").as_uri()); await pg.evaluate("document.fonts.ready"); await pg.wait_for_timeout(400)
        print("fits:", await pg.evaluate("[...document.querySelectorAll('section.s')].map(s=>{const b=s.querySelector('.body');return b.scrollHeight<=b.clientHeight+1})"))
        for i, el in enumerate(await pg.query_selector_all("section.s")):
            await el.screenshot(path=str(OUT / f"page_{i + 1}.png"))
        await pg.pdf(path=str(OUT / "Goals_or_xG_Next_Season.pdf"), width="1080px", height="1350px", print_background=True)
        await br.close()
asyncio.run(main())
