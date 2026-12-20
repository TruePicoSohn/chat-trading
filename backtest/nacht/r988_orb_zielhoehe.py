# r988: ORB - gibt es eine Hoehe, die fast immer erreicht wird? MFE, Ziel-Raster, Tick-Pruefung. Vorab nacht/r988_vorab.json (Commit a45c775).
# Aufruf: cd backtest && python3 nacht/r988_orb_zielhoehe.py
import sys, glob, numpy as np, pandas as pd
from scipy.stats import ttest_rel
sys.path.insert(0, "/home/user/btc"); from lesen import lies
src = open("nacht/r978_bigtrade_orb.py").read(); exec(src[src.index("def kerzen("):src.index("def handel(")])   # lauf()
LOG = []
def q(s=""): print(s, flush=True); LOG.append(s)
K = pd.read_parquet("daten/mnq_1m_db.parquet", columns=["t", "o_adj", "h_adj", "l_adj", "c_adj"]).sort_values("t")
ny = pd.to_datetime(K.t.to_numpy(), unit="s").tz_localize("UTC").tz_convert("America/New_York").tz_localize(None)
K["tag"] = ny.normalize(); K["m"] = ny.hour * 60 + ny.minute
K = K[(K.m >= 570) & (K.m < 960)]
KOST = 1.75; Z = []; sp = []
for tag, g in K.groupby("tag", sort=True):
    if len(g) < 300: continue
    m = g.m.to_numpy(); O, H, L, C = (g[x].to_numpy() for x in ("o_adj", "h_adj", "l_adj", "c_adj"))
    w = np.flatnonzero(m < 575); e5 = np.flatnonzero(m == 575); ex = np.flatnonzero(m == 955)
    if len(w) >= 4 and m[w[0]] == 570 and len(e5) and len(ex) and len(sp) >= 14:
        A = float(np.mean(sp[-14:])); body = C[w[-1]] - O[0]
        if abs(body) > 0.05 * A:
            d = 1 if body > 0 else -1; k0 = int(e5[0]); e = O[k0]; ke = int(ex[0])
            fav = d * (np.r_[H[k0:ke], L[k0:ke]] - e) if d == 1 else d * (np.r_[L[k0:ke], H[k0:ke]] - e)
            mfe_tag = max(0.0, (H[k0:ke].max() - e) if d == 1 else (e - L[k0:ke].min()))
            # MFE bis zum Stop 0,1 ATR (Pfad je Minute: Eroeffnung, naeheres, anderes Extrem)
            sl = e - d * 0.1 * A; best = 0.0
            for k in range(k0, ke):
                nah, fern = (H[k], L[k]) if H[k] - O[k] < O[k] - L[k] else (L[k], H[k]); stop = False
                for st, x in ((0, O[k]), (1, nah), (2, fern)):
                    if st == 0 and k == k0: continue
                    if d * (x - sl) <= 0: stop = True; break
                    best = max(best, d * (x - e))
                if stop: break
            r = {"tag": tag, "jahr": tag.year, "d": d, "A": A, "e": e, "mfe_tag": mfe_tag / A, "mfe_vor_stop": best / A, "mfe_pkt": mfe_tag}
            for s_ in (0.1, 0.25):
                for z in (0.02, 0.05, 0.1, 0.2, 0.3, 0.5, 1.0):
                    x = lauf(O, H, L, C, k0, d, e, e - d * s_ * A, e + d * z * A, ke)
                    r[f"s{s_}_z{z}"] = (d * (x - e) - KOST) / (s_ * A); r[f"w{s_}_z{z}"] = d * (x - e) >= z * A - 1e-9
            Z.append(r)
    sp.append(H.max() - L.min())
Z = pd.DataFrame(Z)
q(f"r988 - MNQ ORB-Trades {len(Z)} (2019-26), ATR im Mittel {Z.A.mean():.0f} Pkt (2019-22 {Z[Z.jahr <= 2022].A.mean():.0f}, 2023-26 {Z[Z.jahr >= 2023].A.mean():.0f})")
q("\nTeil 1 - Wie weit laeuft der Kurs nach dem Einstieg MINDESTENS in Trade-Richtung? (Anteil der Trades, der die Hoehe erreicht)")
for nm, col in (("bis 15:55, ohne Stop", "mfe_tag"), ("bevor Stop 0,1 ATR faellt", "mfe_vor_stop")):
    v = Z[col]; q(f"  {nm:26s}: erreicht in 95 % der Trades {v.quantile(0.05):.3f} ATR | 90 %: {v.quantile(0.10):.3f} | 80 %: {v.quantile(0.20):.3f} | 50 %: {v.quantile(0.50):.3f} ATR")
q(f"  in Punkten (bis 15:55, ohne Stop): 95 % {Z.mfe_pkt.quantile(0.05):.1f} | 90 % {Z.mfe_pkt.quantile(0.10):.1f} | 80 % {Z.mfe_pkt.quantile(0.20):.1f} | 50 % {Z.mfe_pkt.quantile(0.50):.1f} Pkt")
q("\nTeil 2 - Ziel-Raster (Ergebnis je Trade in Stop-Einheiten R nach 1,75 Pkt Kosten; Treffer = Ziel vor Stop/Zeit)")
base = "s0.1_z1.0"; ERG = {}
for s_ in (0.1, 0.25):
    for z in (0.02, 0.05, 0.1, 0.2, 0.3, 0.5, 1.0):
        c = f"s{s_}_z{z}"; teile = []
        for zn, sel in (("2019-22", Z.jahr <= 2022), ("2023-26", Z.jahr >= 2023)):
            x = Z[sel]; teile.append((x[c].mean(), x[f"w{s_}_z{z}"].mean(), x[c].mean() * s_ / 0.1))
        ERG[c] = teile
        q(f"  Stop {s_:.2f} ATR, Ziel {z:.2f} ATR (= {z / s_:4.1f}R): Treffer {teile[0][1]:4.0%} / {teile[1][1]:4.0%} | "
          f"{teile[0][0]:+.3f} / {teile[1][0]:+.3f} R je Trade | je 0,1-ATR-Risiko {teile[0][2]:+.3f} / {teile[1][2]:+.3f}" + ("   <- jetzt (10R)" if c == base else ""))
q("\n  Vergleich gegen jetzt (10R) bei GLEICHEM Risiko je Trade (Ergebnis je 0,1-ATR-Risiko), 2019-22 / 2023-26:")
besser = []
for c, t in ERG.items():
    if c == base: continue
    s_ = float(c.split("_")[0][1:]); a = Z[c] * s_ / 0.1; b = Z[base]
    p = ttest_rel(a, b, alternative="greater").pvalue
    ok = t[0][2] > ERG[base][0][2] and t[1][2] > ERG[base][1][2] and p < 0.05 / 14
    if ok: besser.append(c)
    q(f"    {c:12s}: {t[0][2]:+.3f} / {t[1][2]:+.3f} vs {ERG[base][0][2]:+.3f} / {ERG[base][1][2]:+.3f} | p {p:.4f} {'-> besser' if ok else ''}")
# ---------------- Teil 3: Tick-Pruefung 2024-11..2026-11 (echte MNQ-Trades, rohe Preise, gleiche Abstaende in ATR)
dat = {f[-18:-8]: f for f in glob.glob("/home/user/btc/databento/MNQ_trades/20*/*.parquet")}
TT = []
for r in Z[Z.tag >= "2024-11-25"].itertuples():
    ds = r.tag.strftime("%Y-%m-%d")
    if ds not in dat: continue
    a = (r.tag + pd.Timedelta(hours=9, minutes=35)).tz_localize("America/New_York").tz_convert("UTC").value; b = (r.tag + pd.Timedelta(hours=15, minutes=55)).tz_localize("America/New_York").tz_convert("UTC").value
    D = lies(dat[ds]); D = D[(D.t >= a) & (D.t < b)]
    if len(D) < 1000: continue
    D = D[D.inst == D.groupby("inst")["size"].sum().idxmax()].sort_values("t", kind="stable"); p = D.price.to_numpy(); dist = r.d * (p - p[0])
    zeile = {"tag": r.tag}
    for s_ in (0.1, 0.25):
        for z in (0.02, 0.05, 0.1, 0.2, 0.3, 0.5, 1.0):
            it = np.flatnonzero(dist >= z * r.A); isl = np.flatnonzero(dist <= -s_ * r.A)
            zeile[f"t{s_}_z{z}"] = len(it) > 0 and (len(isl) == 0 or it[0] < isl[0])
    TT.append(zeile)
TT = pd.DataFrame(TT); M = Z.merge(TT, on="tag")
q(f"\nTeil 3 - Tick-Pruefung, {len(M)} Tage 2024-11..2026-11: Trefferquote Ziel-vor-Stop 1-Min-Rechnung vs echte Ticks")
abw = []
for s_ in (0.1, 0.25):
    zeile = []
    for z in (0.02, 0.05, 0.1, 0.2, 0.3, 0.5, 1.0):
        a1, a2 = M[f"w{s_}_z{z}"].mean(), M[f"t{s_}_z{z}"].mean(); abw.append((f"s{s_}_z{z}", abs(a1 - a2))); zeile.append(f"{z}: {a1:.0%}/{a2:.0%}")
    q(f"  Stop {s_} ATR - Ziel " + " | ".join(zeile))
q("\nErgebnis: " + (", ".join(c for c in besser if dict(abw)[c] <= 0.03) or "keine Ziel/Stop-Kombination schlaegt 10R (vorab-Kriterium)"))
open("nacht/r988_log.txt", "w").write("\n".join(LOG) + "\n")
