# Runde 49: Wege zu schnellerer Auszahlung mit den 13 Zeit-Bots: Risiko-Regeln (Eval vs. Funded, dynamisch nach Abstand zur Verlustgrenze),
# Tagesstopp / Tagesdeckel, realistische Auszahlungsregeln (Lucid Flex: 5 Gewinntage >= 150 $, max. 50 % / 2.000 $; MFFU Rapid: taeglich ueber 2.100 $ Puffer).
import sys, io, contextlib, itertools, numpy as np, pandas as pd; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
src = open("nacht/r48.py").read(); src = src[:src.index("PAKET = [")]
with contextlib.redirect_stdout(io.StringIO()): exec(src)
# Trades aller 13 Bots (je Symbol hintereinander), mit Symbol
T_ = []
for m in set(k[0] for k in BOTS):
    e_ = einzeln([x for k in BOTS if k[0] == m for x in BOTS[k]]); T_.append(e_.assign(m=m))
TR = pd.concat(T_).sort_values("t_aus").reset_index(drop=True)
TR["tag"] = datum(TR.t_aus); TR["pv"] = TR.m.map(PVx)
tage_idx = pd.date_range(TR.tag.min(), TR.tag.max(), freq="B")
grp = {d: g for d, g in TR.groupby("tag")}
DAYS = [(d, grp[d][["R", "stop", "pv"]].to_numpy() if d in grp else np.zeros((0, 3))) for d in tage_idx]
def pnl(arr, risk):
    q = np.clip(np.floor(risk / (arr[:, 1] * arr[:, 2])), 1, 10); return q * arr[:, 0] * arr[:, 1] * arr[:, 2]
def konto(s0, pol, firma, eval_max=250, fund_tage=126):
    kons = 0.5 if firma == "Lucid" else 0.3
    bal = hoch = best = 0.0; i = s0
    while i < min(s0 + eval_max, len(DAYS)):
        room = bal - min(hoch - 2000, 0.0); r = pol["eval"](bal, room)
        tagp = 0.0
        for x in pnl(DAYS[i][1], r):
            tagp += x
            if pol.get("tagstopp") and tagp <= -pol["tagstopp"]: break
            if pol.get("tagdeckel") and tagp >= pol["tagdeckel"]: break
        bal += tagp; best = max(best, tagp); hoch = max(hoch, bal)
        if bal <= min(hoch - 2000, 0.0): return dict(e="geplatzt", tage=i - s0 + 1, ausz=0.0, erste=None, ausz_6m=0.0)
        if bal >= 3000 and best <= kons * bal: break
        i += 1
    else:
        return dict(e="Zeit", tage=eval_max, ausz=0.0, erste=None, ausz_6m=0.0)
    if i >= len(DAYS): return dict(e="Zeit", tage=eval_max, ausz=0.0, erste=None, ausz_6m=0.0)
    ev_t = i - s0 + 1; f0 = i + 1; bal = hoch = 0.0; ausz = 0.0; erste = None; gtage = 0; ausz6 = 0.0
    for k in range(f0, min(f0 + fund_tage, len(DAYS))):
        room = bal - min(hoch - 2000, 0.0); r = pol["fund"](bal, room); tagp = 0.0
        for x in pnl(DAYS[k][1], r):
            tagp += x
            if pol.get("tagstopp") and tagp <= -pol["tagstopp"]: break
        bal += tagp; hoch = max(hoch, bal)
        if bal <= min(hoch - 2000, 0.0): break
        if firma == "Lucid":
            gtage += tagp >= 150
            if gtage >= 5 and bal >= 1000:
                b = min(0.5 * bal, 2000); ausz += 0.9 * b; bal -= b; hoch = bal; gtage = 0; erste = erste or (k - s0 + 1)
                if k - s0 < 126: ausz6 += 0.9 * b
        else:
            if bal - 2100 >= 500:
                b = bal - 2100; ausz += 0.9 * b; bal -= b; hoch -= b; erste = erste or (k - s0 + 1)
                if k - s0 < 126: ausz6 += 0.9 * b
    return dict(e="bestanden", tage=ev_t, ausz=ausz, erste=erste, ausz_6m=ausz6)
fix = lambda r: (lambda bal, room: r)
dyn = lambda anteil, lo, hi: (lambda bal, room: float(np.clip(anteil * room, lo, hi)))
POL = {"fest 150": dict(eval=fix(150), fund=fix(150)),
       "fest 200": dict(eval=fix(200), fund=fix(200)),
       "Eval 250 -> Funded 150": dict(eval=fix(250), fund=fix(150)),
       "Eval 300 -> Funded 150": dict(eval=fix(300), fund=fix(150)),
       "dynamisch 10 % vom Abstand (100-300)": dict(eval=dyn(0.10, 100, 300), fund=dyn(0.08, 100, 250)),
       "dynamisch 12 % Eval / 8 % Funded (100-400)": dict(eval=dyn(0.12, 100, 400), fund=dyn(0.08, 100, 300)),
       "dynamisch 15 % Eval / 8 % Funded (100-400)": dict(eval=dyn(0.15, 100, 400), fund=dyn(0.08, 100, 300)),
       "Eval 250 -> Funded 150 + Tagesstopp 600": dict(eval=fix(250), fund=fix(150), tagstopp=600),
       "Eval 300 -> Funded 150 + Tagesstopp 600 + Deckel 1400": dict(eval=fix(300), fund=fix(150), tagstopp=600, tagdeckel=1400),
       "dyn 12 %/8 % + Tagesstopp 600": dict(eval=dyn(0.12, 100, 400), fund=dyn(0.08, 100, 300), tagstopp=600)}
rows = []
for (pn, pol), firma in itertools.product(POL.items(), ("Lucid", "MFFU")):
    r = pd.DataFrame([konto(s0, pol, firma) for s0 in range(0, len(DAYS) - 250 - 126, 5)]); b = r[r.e == "bestanden"]
    rows.append(dict(regel=pn, firma=firma, bestanden=(r.e == "bestanden").mean(), geplatzt=(r.e == "geplatzt").mean(), tage_eval=b.tage.median(),
                     erste_ausz_tag=b.erste.median(), ausz_in_6_monaten=r.ausz_6m.mean(), ausgezahlt_je_konto=r.ausz.mean()))
e = pd.DataFrame(rows); e.to_pickle("nacht/r49.pkl"); pd.set_option("display.width", 250); pd.set_option("display.max_colwidth", 60)
print(e.sort_values(["firma", "erste_ausz_tag"]).to_string(index=False, float_format=lambda v: f"{v:.2f}"))
