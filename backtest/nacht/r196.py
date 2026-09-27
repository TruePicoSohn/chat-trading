# Runde 196: Zwei-Phasen-Plan fuer Prop-Konten (Lucid Flex 50K / 150K). Phase 1 (Eval + Funded bis Puffer S): ChatGPT ORB Pro (Box 09:15, 5m, Stop 30, kein Ziel).
# Phase 2 (Funded, Kontostand >= S): Bot fuer viele Gewinntage >= 150 $. Kandidaten (je Tag hoechstens 1 Trade, 1m-Kerzen MNQ 10/2021-09/2026):
#   P2a "A Trend-Trail" (ORB 09:15, 3m, Staerke>=3, Trail 20/10; Tageswerte aus r152)
#   P2b "Tagesziel 20/40": erster 5m-Ausbruch der 09:15-Box, Ziel 20 Pkt, Stop 40 Pkt (hohe Trefferquote)
#   P2c "Tagesziel 15/45", P2d "Tagesziel 25/25"
#   Vergleich: ohne Wechsel (nur ORB Pro) und nur Paket-Bausteine.
# Tagesverlust-Tiefstand konservativ: an Tagen mit Trade mindestens -(Stop + Kosten) x Kontrakte (Intraday-Pruefung der Drawdown-Grenze).
# Start einer Eval an jedem Monatsanfang 10/2021-09/2025, je 12 Monate Laufzeit (bei Platzen/Ende neue Eval im selben Platz).
import sys; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd
src = open("nacht/r194.py").read().split("pf = lambda")[0]; g = {}; exec(src, g); daten, regel0 = g["daten"], g["regel"]
D = daten("MNQ")
def regel_ziel(d, box, stop, ziel):
    a, b = box; out = []
    for dt, gg in d.groupby("dt"):
        gg = gg.reset_index(drop=True); bx = gg[(gg.mi >= a) & (gg.mi < b)]
        if len(bx) < 13: continue
        H, L = bx.h.max(), bx.l.min(); cand = gg[(gg.mi >= b + 4) & (gg.mi < 959) & (((gg.mi - (b + 4)) % 5) == 0)]
        for k, r in cand.iterrows():
            dr = 1 if r.c > H else -1 if r.c < L else 0
            if dr == 0: continue
            if k + 1 >= len(gg) or gg.mi[k + 1] >= 960: break
            e = gg.o[k + 1] + dr * 0.25; sl = e - dr * stop; tp = e + dr * ziel; x = None
            for m in range(k + 1, len(gg)):
                if gg.mi[m] >= 960: x = gg.o[m] - dr * 0.25; break
                if dr == 1 and gg.l[m] <= sl: x = min(gg.o[m], sl) - 0.25; break
                if dr == -1 and gg.h[m] >= sl: x = max(gg.o[m], sl) + 0.25; break
                if (dr == 1 and gg.h[m] >= tp + 0.25) or (dr == -1 and gg.l[m] <= tp - 0.25): x = tp; break
            if x is None: x = gg.c.iloc[-1] - dr * 0.25
            out.append((dt, (x - e) * dr * 2.0 - 2.48, stop)); break
    return pd.DataFrame(out, columns=["dt", "usd", "stop"])
pro = regel_ziel(D, (555, 570), 30, 1e9)
P2 = {"A Trend-Trail": None, "Tagesziel 20/40": regel_ziel(D, (555, 570), 40, 20), "Tagesziel 15/45": regel_ziel(D, (555, 570), 45, 15), "Tagesziel 25/25": regel_ziel(D, (555, 570), 25, 25)}
A = pd.read_pickle("nacht/r152_tage.pkl").A
tage = sorted(set(D.dt[(D.mi >= 570) & (D.mi < 960)]))
def serie(T, stop):
    s = T.set_index("dt").usd.reindex(tage).fillna(0.0); worst = np.where(s != 0, np.minimum(s, -(stop * 2.0 + 3.48)), 0.0); return s.to_numpy(), worst
pf = lambda u: u[u > 0].sum() / -u[u < 0].sum() if (u < 0).any() else np.nan
print("Einzelwerte je 1 MNQ (10/2021-09/2026):")
for n, T in [("ORB Pro (Phase 1)", pro)] + [(k, v) for k, v in P2.items() if v is not None]:
    print(f"  {n:18s}: {len(T)} Trades, Treffer {(T.usd > 0).mean():.0%}, PF {pf(T.usd.to_numpy()):.2f}, Ø {T.usd.mean():+.1f} $")
a_ = A.reindex(tage).fillna(0.0).to_numpy(); print(f"  A Trend-Trail     : {int((a_ != 0).sum())} Trades, Treffer {(a_[a_ != 0] > 0).mean():.0%}, PF {pf(a_[a_ != 0]):.2f}")
S1, W1 = serie(pro, 30)
P2S = {"A Trend-Trail": (a_, np.where(a_ != 0, np.minimum(a_, -150 * 1.0), 0.0))}
for k, v in P2.items():
    if v is not None: P2S[k] = serie(v, float(v.stop.iloc[0]))
FIRMA = {"Lucid Flex 50K": dict(fee=136, ziel=3000, dd=2000, kons=0.5, gmin=150, cap=2000, maxa=5),
         "Lucid Flex 150K": dict(fee=370, ziel=9000, dd=4500, kons=0.5, gmin=250, cap=3000, maxa=5)}
def lebenslauf(start, R, k1, p2, k2, S_):
    ph = "eval"; bal = hoch = best = 0.0; gt = 0; na = 0; aus = 0.0; kosten = R["fee"]; tage_eval = None; t_aus = None; ende = min(start + 250, len(tage))
    for n in range(start, ende):
        if ph == "funded" and p2 is not None and bal >= S_: v, w = P2S[p2][0][n] * k2, P2S[p2][1][n] * k2
        else: v, w = S1[n] * k1, W1[n] * k1
        if v == 0 and w == 0: continue
        grenze = 100.0 if hoch >= R["dd"] + 100 else hoch - R["dd"]
        if bal + w <= grenze:
            ph = "eval"; bal = hoch = best = 0.0; gt = 0; na = 0; kosten += R["fee"]; continue
        bal += v; hoch = max(hoch, bal); best = max(best, v)
        if ph == "eval":
            if bal >= R["ziel"] and best <= R["kons"] * bal: ph = "funded"; bal = hoch = 0.0; gt = 0; tage_eval = tage_eval or (n - start)
        else:
            gt += v >= R["gmin"]
            if gt >= 5 and bal >= 1000:
                b = min(0.5 * bal, R["cap"]); aus += 0.9 * b; bal -= b; gt = 0; na += 1; t_aus = t_aus or (n - start)
                if na >= R["maxa"]: ph = "eval"; bal = hoch = best = 0.0; gt = 0; na = 0; kosten += R["fee"]
    return aus, kosten, tage_eval, t_aus
starts = [i for i, t in enumerate(tage) if t[8:10] <= "03" and (i == 0 or tage[i - 1][:7] != t[:7]) and t <= "2025-09-30"]
rows = []
for fn, R in FIRMA.items():
    k1s = (2, 3, 4) if fn.endswith("50K") else (5, 7, 10)
    for k1 in k1s:
        for p2, k2s in [(None, (0,)), ("A Trend-Trail", (4, 6, 8) if fn.endswith("50K") else (10, 15)), ("Tagesziel 20/40", (4, 5, 6) if fn.endswith("50K") else (7, 9)),
                        ("Tagesziel 15/45", (6, 8) if fn.endswith("50K") else (9, 12)), ("Tagesziel 25/25", (4, 5) if fn.endswith("50K") else (6, 8))]:
            for k2 in k2s:
                for S_ in ((3000, 5000) if p2 else (0,)):
                    res = [lebenslauf(s, R, k1, p2, k2, S_) for s in starts]; X = pd.DataFrame(res, columns=["aus", "kosten", "t_eval", "t_aus"])
                    rows.append(dict(firma=fn, pro_kontrakte=k1, phase2=p2 or "- (nur ORB Pro)", p2_kontrakte=k2, wechsel_ab=S_, netto_12M=round((X.aus - X.kosten).mean()),
                                     auszahlung_12M=round(X.aus.mean()), mit_auszahlung=f"{(X.aus > 0).mean():.0%}", tage_bis_bestanden=X.t_eval.median(), tage_bis_1_ausz=X.t_aus.median()))
R = pd.DataFrame(rows); R.to_pickle("nacht/r196.pkl"); pd.set_option("display.width", 250); pd.set_option("display.max_rows", 200)
for fn, g_ in R.groupby("firma"): print(f"\n== {fn}: sortiert nach netto in 12 Monaten je Eval-Start"); print(g_.sort_values("netto_12M", ascending=False).head(15).to_string(index=False)); print("   ohne Wechsel:"); print(g_[g_.phase2.str.startswith("-")].to_string(index=False))
