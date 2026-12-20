# r989: Stop/Ziel-Raster fuer ORB, Kern A, Kern B (Nasdaq) und Gold-Nacht - gibt es 70-80 % Treffer UND Gewinn? Vorab nacht/r989_vorab.json (Commit b3034c1).
# Aufruf: cd backtest && python3 nacht/r989_raster_alle.py
import sys, glob, numpy as np, pandas as pd, numba
from scipy.stats import ttest_1samp
exec(open("nacht/r804a_kontext_analyse.py").read().rsplit('if __name__ == "__main__":', 1)[0])
src78 = open("nacht/r978_bigtrade_orb.py").read(); exec(src78[src78.index("def lauf("):src78.index("def handel(")])           # lauf()
# kand() mit Stop/Ziel als ATR-Vielfache (Einstieg und Trade-Auswahl wie bisher)
src = open("nacht/r803_ict_kern.py").read(); src = src[src.index("def kand(D, P, skal):"):src.index("# ------------------------------------------------------------------ Regeln")]
for a, b in (("def kand(D, P, skal):", "def kand_r(D, P, skal, SLF, TPF):"),
             ("sl = C[j] - d * R; imp = np.arange(r[0], j + 1)", "R = SLF * atr; sl = C[j] - d * R; imp = np.arange(r[0], j + 1)"),
             ("tp = C[j] + d * 2 * R", "tp = C[j] + d * TPF * atr"),
             ("RB = min(max(0.3 * atr, 4), rMax)", "RB = SLF * atr"),
             ("sl = lv - d * RB; tp = lv + d * 2 * RB; k0 = k", "sl = lv - d * RB; tp = lv + d * TPF * atr; k0 = k")):
    assert src.count(a) == 1, a; src = src.replace(a, b)
exec(src)
LOG = []
def q(s=""): print(s, flush=True); LOG.append(s)
SLS = (0.1, 0.25, 0.5, 1.0); TPS = (0.05, 0.1, 0.2, 0.3, 0.5); EPS = 1e-6
ERG = []                                                                     # (bot, zeit, sl, tp, treffer, mittel R, p, n)
def notiere(bot, zeit, s_, z, r, w):
    r = np.asarray(r, float); w = np.asarray(w, bool); p = ttest_1samp(r, 0, alternative="greater").pvalue if len(r) > 2 else 1.0
    ERG.append(dict(bot=bot, zeit=zeit, sl=s_, tp=z, treffer=w.mean(), r=r.mean(), p=p, n=len(r)))
# ---------------- Nasdaq
for zeit, datei, j0, j1, skal in (("Suche", "daten/nq_1m_db.parquet", 2010, 2018, True), ("Pruefung", "daten/mnq_1m_db.parquet", 2019, 2026, False)):
    D = lade(datei); m_ = (D["JAHR"] >= j0) & (D["JAHR"] <= j1); D = vorbereiten({k: v[m_] for k, v in D.items()})
    for s_ in SLS:
        for z in TPS:
            T = kand_r(D, BASIS, skal, s_, z)
            for bot in ("A", "B"):
                X = T[T.bot == bot]; dist = (z + s_) * X.atr - X.R                       # Zielabstand ab Einstieg
                notiere(f"Kern {bot}", zeit, s_, z, (X.pkt - 1.74 * X.f) / X.R, X.pkt >= dist - EPS)
    # ORB (wie r972/r988, Kosten skaliert)
    O_, H_, L_, C_, MI, TAG, JAHR = (D[k] for k in ("O", "H", "L", "C", "MI", "TAG", "JAHR")); kurs = pd.Series(D["CROH"]).groupby(JAHR).median()
    u, st, = np.unique(TAG, return_index=True); en = np.r_[st[1:], len(TAG)]; sp = []; RES = {(s_, z): ([], []) for s_ in SLS for z in TPS}
    for tg, a, b in zip(u, st, en):
        ii = np.arange(a, b); r = ii[(MI[ii] >= 570) & (MI[ii] < 960)]
        if len(r) < 300: continue
        w = r[MI[r] < 575]; e5 = r[MI[r] == 575]; ex = r[MI[r] == 955]
        if len(w) >= 4 and len(e5) and len(ex) and MI[w[0]] == 570 and len(sp) >= 14:
            A = float(np.mean(sp[-14:])); body = C_[w[-1]] - O_[w[0]]
            if abs(body) > 0.05 * A:
                d = 1 if body > 0 else -1; k0 = int(e5[0]); e = O_[k0]; f = kurs[JAHR[a]] / 20000.0 if skal else 1.0
                for s_ in SLS:
                    for z in TPS:
                        x = lauf(O_, H_, L_, C_, k0, d, e, e - d * s_ * A, e + d * z * A, int(ex[0]))
                        RES[(s_, z)][0].append((d * (x - e) - 1.75 * f) / (s_ * A)); RES[(s_, z)][1].append(d * (x - e) >= z * A - EPS)
        sp.append(H_[r].max() - L_[r].min())
    for (s_, z), (rr, ww) in RES.items(): notiere("ORB", zeit, s_, z, rr, ww)
    q(f"Nasdaq {zeit} fertig")
# ---------------- Gold-Nacht (GNF ALT): HistData XAUUSD 1-Min, Zeiten korrigiert (lesen.histdata_echt_utc)
sys.path.insert(0, "/home/user/btc"); from lesen import histdata_echt_utc
G = pd.concat([pd.read_parquet(f) for f in sorted(glob.glob("/home/user/btc/histdata/XAUUSD_1m/XAUUSD_1m_20*.parquet"))]).drop_duplicates("t").sort_values("t")
tu = histdata_echt_utc(G.t.to_numpy().astype(np.int64) * 1000) // 1000
nyz = pd.to_datetime(tu, unit="s").tz_localize("UTC").tz_convert("America/New_York").tz_localize(None)
G = G.assign(ny=nyz, m=nyz.hour * 60 + nyz.minute, sitz=(nyz + pd.Timedelta(hours=6)).normalize())   # Sitzung 18:00-17:00 NY
S = G.groupby("sitz").agg(h=("h", "max"), l=("l", "min"), c=("c", "last"), n=("c", "size")); S = S[S.n >= 600]
tr = np.maximum(S.h - S.l, np.maximum((S.h - S.c.shift()).abs(), (S.l - S.c.shift()).abs())); atr20 = tr.ewm(alpha=1 / 20, adjust=False).mean().shift(1)
RES = {}
for sitz, g in G.groupby("sitz", sort=True):
    if sitz not in atr20.index or not atr20[sitz] > 0: continue
    A = float(atr20[sitz]); mm = g.m.to_numpy()
    v = np.flatnonzero(mm == 1200); e8 = np.flatnonzero(mm == 500); ex = np.flatnonzero(mm == 985)
    if not (len(v) and len(e8) and len(ex)) or not (v[0] < e8[0] < ex[0]): continue
    O, H, L, C = (g[x].to_numpy() for x in ("o", "h", "l", "c"))
    nacht = C[e8[0] - 1] - O[v[0]]; qv = abs(nacht) / A
    if qv <= 0.5: continue
    d = 1 if nacht > 0 else -1; k0 = int(e8[0]); e = O[k0]; jahr = sitz.year
    for s_ in SLS:
        for z in TPS:
            x = lauf(O, H, L, C, k0, d, e, e - d * s_ * A, e + d * z * A, int(ex[0]))
            RES.setdefault(("Suche" if jahr <= 2019 else "Pruefung", s_, z), ([], []))
            RES[("Suche" if jahr <= 2019 else "Pruefung", s_, z)][0].append((d * (x - e) - 0.35) / (s_ * A))
            RES[("Suche" if jahr <= 2019 else "Pruefung", s_, z)][1].append(d * (x - e) >= z * A - EPS)
for (zeit, s_, z), (rr, ww) in RES.items():
    if zeit == "Suche" and len(rr) and min(rr) == min(rr): pass
for (zeit, s_, z), (rr, ww) in RES.items(): notiere("Gold-Nacht", zeit, s_, z, rr, ww)
E = pd.DataFrame(ERG); E = E[~((E.bot == "Gold-Nacht") & (E.n == 0))]
q("\nUebersicht je Bot (Suche / Pruefung): Trefferquote und mittleres R nach Kosten")
for bot in ("ORB", "Kern A", "Kern B", "Gold-Nacht"):
    q(f"\n{bot}:")
    for s_ in SLS:
        z1 = []
        for z in TPS:
            a = E[(E.bot == bot) & (E.zeit == "Suche") & (E.sl == s_) & (E.tp == z)].iloc[0]; b = E[(E.bot == bot) & (E.zeit == "Pruefung") & (E.sl == s_) & (E.tp == z)].iloc[0]
            z1.append(f"Z{z}: {a.treffer:.0%} {a.r:+.2f} / {b.treffer:.0%} {b.r:+.2f}")
        q(f"  Stop {s_:<4}: " + " | ".join(z1))
S0 = E[E.zeit == "Suche"]; kand_ = S0[(S0.treffer >= 0.70) & (S0.r > 0) & (S0.p < 0.05)]
q(f"\nKandidaten aus der Suche (Treffer >= 70 %, R > 0, p < 0,05): {len(kand_)}")
for k in kand_.itertuples():
    b = E[(E.bot == k.bot) & (E.zeit == "Pruefung") & (E.sl == k.sl) & (E.tp == k.tp)].iloc[0]
    ok = b.treffer >= 0.65 and b.r > 0 and b.p < 0.05 / max(len(kand_), 1)
    q(f"  {k.bot:10s} Stop {k.sl} Ziel {k.tp}: Suche {k.treffer:.0%} {k.r:+.3f} R (n {k.n}) | Pruefung {b.treffer:.0%} {b.r:+.3f} R p {b.p:.4f} (n {b.n}) -> {'BESTANDEN' if ok else 'nicht bestanden'}")
E.to_csv("nacht/r989_raster.csv", index=False)
open("nacht/r989_log.txt", "w").write("\n".join(LOG) + "\n")
