# Runde 346: ABSORPTIONS-SCALP (Nutzer-Setup fuer ATAS, NQ, NY Kill Zone) auf ECHTEN TICKS mit Aggressor-Seite (B = Kaeufer, geprueft: Delta~Kurs r=+0,86).
# Long (Short gespiegelt): Signal-Kerze k gruen, Gesamt-Delta < 0 (Delta-Divergenz), POC unten (unter dem Koerper bzw. unteres Drittel), Delta im unteren Docht <= -x * Volumen
# (Absorption). Bestaetigung: Kerze k+1 schliesst ueber dem POC von k (A) bzw. ueber dem Schluss von k (B).
# Einstieg: E1 Limit 1 Tick ueber POC_k, Stop 3 Ticks unter POC_k | E2 Stop-Kauf 1 Tick ueber Hoch k+1, Stop 3 Ticks unter Tief k | E3 Markt, Stop 3 Ticks unter POC_k.
# Ziel fest 1:3 (zum Vergleich 1:1, 1:2). Auftrag gueltig 3 Kerzen. 1 Position gleichzeitig. Ticks 09/2025-09/2026, 09:30-12:00 NY (frueher gibt es keine Ticks).
# Kosten: MNQ 1,24 Pkt Gebuehr/Runde, NQ 0,25 Pkt (5 $/Runde); Schlupf 1 Tick bei Markt/Stop-Einstieg und Stop-Ausstieg; Limit/Ziel erst bei 1 Tick durch.
# Kontrolle: Zufalls-Kerzen (gleiche Anzahl/Tag, Zufallsrichtung) mit identischer Einstiegs-Konstruktion. Lernen = erste 2/3 Tage, Test = letztes 1/3.
import sys, glob, os, itertools, time; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd, numba
TK = 0.25; FILES = sorted(glob.glob("daten/ticks_MNQ/trades/*.parquet")); TAGE = [os.path.basename(f)[:10] for f in FILES]
@numba.njit
def handel(ts, px, t_sig, dr, art, lvl, sl, rr, gueltig, t_ende, kom):
    """art 0 Limit (lvl), 1 Stop-Einstieg (lvl), 2 Markt. Liefert Netto-Punkte je Trade und Einstiegszeit."""
    res = np.empty(len(t_sig)); te = np.empty(len(t_sig), np.int64); k = 0; frei = 0
    for q in range(len(t_sig)):
        if t_sig[q] < frei or t_sig[q] >= t_ende: continue
        a = np.searchsorted(ts, t_sig[q]); d = dr[q]; e = np.nan; m = a
        while m < len(ts) and ts[m] < t_sig[q] + gueltig[q]:
            p = px[m]
            if art == 2: e = p + d * TK; break
            if art == 0:
                if (d == 1 and p <= lvl[q] - TK) or (d == -1 and p >= lvl[q] + TK): e = lvl[q]; break
                if m == a and ((d == 1 and p < lvl[q]) or (d == -1 and p > lvl[q])): e = p; break
            if art == 1 and ((d == 1 and p >= lvl[q]) or (d == -1 and p <= lvl[q])): e = max(p, lvl[q]) + TK if d == 1 else min(p, lvl[q]) - TK; break
            m += 1
        if np.isnan(e): continue
        risk = (e - sl[q]) * d
        if risk < 2 * TK: continue
        zl = e + d * rr * risk; x = np.nan; m += 1
        while m < len(ts):
            p = px[m]
            if (d == 1 and p <= sl[q]) or (d == -1 and p >= sl[q]): x = (min(p, sl[q]) if d == 1 else max(p, sl[q])) - d * TK; break
            if (d == 1 and p >= zl + TK) or (d == -1 and p <= zl - TK): x = zl; break
            m += 1
        if np.isnan(x): x = px[len(px) - 1] - d * TK; m = len(ts) - 1
        res[k] = (x - e) * d - kom; te[k] = ts[min(m, len(ts) - 1)]; frei = te[k] + 1; k += 1
    return res[:k], te[:k]
def kerzen(x, N, t930):
    t = x.t.to_numpy(np.int64); m = t >= t930; t = t[m]; p = x.price.to_numpy()[m]; z = x["size"].to_numpy()[m]; sg = np.where(x.side.to_numpy()[m] == "B", 1, -1)
    ci = (t - t930) // (N * 60000); nC = int(ci.max()) + 1; pmin = p.min(); li = np.round((p - pmin) / TK).astype(np.int64); K = int(li.max()) + 1
    vol = np.bincount(ci * K + li, z, nC * K).reshape(nC, K); dl = np.bincount(ci * K + li, z * sg, nC * K).reshape(nC, K)
    first = np.searchsorted(ci, np.arange(nC)); last = np.r_[first[1:], len(ci)] - 1; ok = first <= last
    O = p[np.minimum(first, len(p) - 1)]; Cc = p[np.maximum(last, 0)]
    H = pd.Series(p).groupby(ci).max().reindex(range(nC)).to_numpy(); Lw = pd.Series(p).groupby(ci).min().reindex(range(nC)).to_numpy()
    lev = pmin + np.arange(K) * TK; poc = lev[vol.argmax(1)]; V = vol.sum(1); D = dl.sum(1)
    bo, bu = np.maximum(O, Cc), np.minimum(O, Cc)
    dunten = (dl * (lev[None, :] < bu[:, None])).sum(1); doben = (dl * (lev[None, :] > bo[:, None])).sum(1)
    ende = t930 + (np.arange(nC) + 1) * N * 60000
    return dict(O=O, H=H, L=Lw, C=Cc, V=V, D=D, poc=poc, du=dunten, do=doben, ok=ok & (V > 0), ende=ende), t, p
def signale(K_, x_, pocdef, conf):
    O, H, L, C, V, D, poc, du, do = (K_[k] for k in ("O", "H", "L", "C", "V", "D", "poc", "du", "do")); n = len(O); out = []
    for d in (1, -1):
        gr = (C > O) if d == 1 else (C < O); div = (D < 0) if d == 1 else (D > 0)
        if pocdef == "unter Koerper": pl = (poc < np.minimum(O, C)) if d == 1 else (poc > np.maximum(O, C))
        else: pl = (poc <= L + (H - L) / 3) if d == 1 else (poc >= H - (H - L) / 3)
        wd = (du <= -x_ * V) if d == 1 else (do >= x_ * V)
        if d == 1: wd &= du < 0
        else: wd &= do > 0
        sig = gr & div & pl & wd & K_["ok"]
        for k in np.flatnonzero(sig[:-1]):
            if not K_["ok"][k + 1]: continue
            c1 = C[k + 1]; okc = ((c1 > poc[k]) if d == 1 else (c1 < poc[k])) if conf == "A" else ((c1 > C[k]) if d == 1 else (c1 < C[k]))
            if okc: out.append((k, d))
    return out
def auftraege(K_, sigs, art, N):
    t_s, dr, lvl, sl = [], [], [], []
    for k, d in sigs:
        t_s.append(K_["ende"][k + 1]); dr.append(d)
        if art == 0: lvl.append(K_["poc"][k] + d * TK); sl.append(K_["poc"][k] - d * 3 * TK)
        elif art == 1: lvl.append((K_["H"][k + 1] + TK) if d == 1 else (K_["L"][k + 1] - TK)); sl.append((K_["L"][k] - 3 * TK) if d == 1 else (K_["H"][k] + 3 * TK))
        else: lvl.append(np.nan); sl.append(K_["poc"][k] - d * 3 * TK)
    g = np.full(len(t_s), 3 * N * 60000, np.int64)
    return np.array(t_s, np.int64), np.array(dr, np.int64), np.array(lvl, float), np.array(sl, float), g
GRID_S = list(itertools.product((1, 2, 3, 5), (0.0, 0.05, 0.1, 0.2), ("unter Koerper", "unteres Drittel"), ("A", "B")))
ARTEN = {0: "E1 Limit 1T ueber POC / SL 3T unter POC", 1: "E2 Stop 1T ueber Hoch k+1 / SL 3T unter Tief k", 2: "E3 Markt / SL 3T unter POC"}
FENSTER = {"Kill Zone 09:30-11:00": 11 * 60, "09:30-12:00": 12 * 60}
KOSTEN = {"MNQ": 1.24, "NQ": 0.25}
erg = {}; rng = np.random.default_rng(346); t0 = time.time()
for ti, (tag, f) in enumerate(zip(TAGE, FILES)):
    x = pd.read_parquet(f, columns=["price", "size", "side", "t"])
    t930 = int(pd.Timestamp(f"{tag} 09:30", tz="America/New_York").tz_convert("UTC").value // 1_000_000)
    if (x.t >= t930).sum() < 1000: continue                                          # Feiertag / keine Ticks nach 09:30
    for N in (1, 2, 3, 5):
        K_, ts, px = kerzen(x, N, t930); nC = len(K_["O"])
        for (N_, x_, pocdef, conf) in [g for g in GRID_S if g[0] == N]:
            sigs = signale(K_, x_, pocdef, conf)
            zuf = [(int(k), int(dd)) for k, dd in zip(rng.integers(0, nC - 2, len(sigs)), rng.choice([-1, 1], len(sigs)))]
            for art in ARTEN:
                for kon, s_ in (("Setup", sigs), ("Zufall", sorted(zuf))):
                    if not s_: continue
                    a_ = auftraege(K_, s_, art, N)
                    for fn, fe in FENSTER.items():
                        t_ende = int(pd.Timestamp(f"{tag} {fe // 60}:{fe % 60:02d}", tz="America/New_York").tz_convert("UTC").value // 1_000_000)
                        for rr in (1.0, 2.0, 3.0):
                            r_, _ = handel(ts, px, a_[0], a_[1], art, a_[2], a_[3], rr, a_[4], t_ende, 0.0)
                            if len(r_): erg.setdefault((N, x_, pocdef, conf, art, fn, rr, kon), []).append((ti, r_))
    if ti % 20 == 0: print(tag, f"{time.time() - t0:.0f}s", flush=True)
pf = lambda v: v[v > 0].sum() / max(-v[v < 0].sum(), 1e-9); nT = len(TAGE); nL = int(nT * 2 / 3)
rows = []
for key, lst in erg.items():
    N, x_, pocdef, conf, art, fn, rr, kon = key
    ti = np.concatenate([np.full(len(r), t) for t, r in lst]); r = np.concatenate([r for _, r in lst]); L_ = ti < nL
    for kn, kom in KOSTEN.items():
        v = r - kom; tag_pnl = pd.Series(v * (2 if kn == "MNQ" else 20)).groupby(ti).sum().reindex(range(nT)).fillna(0)
        rows.append(dict(Kontrolle=kon, Markt=kn, Kerze=f"{N}m", Docht_Delta=f"<= -{x_:.0%} Vol", POC=pocdef, Bestaetigung=conf, Einstieg=ARTEN[art], Fenster=fn, CRV=f"1:{rr:.0f}",
                         Zeitraum=f"{TAGE[0]} bis {TAGE[-1]}", Trades=len(v), Trades_je_Tag=round(len(v) / nT, 2), Treffer=round((v > 0).mean(), 3), Pkt_je_Trade=round(v.mean(), 2),
                         PF_Lernen=round(pf(v[L_]), 2), PF_Test=round(pf(v[~L_]), 2), PnL_je_Tag_USD=round(tag_pnl.mean(), 1), PnL_Test_je_Tag=round(tag_pnl.iloc[nL:].mean(), 1),
                         Summe_USD=round(tag_pnl.sum())))
R = pd.DataFrame(rows); R.to_csv("nacht/r346_absorption.csv", index=False)
pd.set_option("display.width", 400); pd.set_option("display.max_rows", 100); pd.set_option("display.max_colwidth", 46)
for kn in KOSTEN:
    S = R[(R.Markt == kn) & (R.Kontrolle == "Setup") & (R.Trades >= 60)]; Z = R[(R.Markt == kn) & (R.Kontrolle == "Zufall") & (R.Trades >= 60)]
    print(f"\n===== {kn}: {len(S)} Setup-Varianten | PF Lernen > 1: {(S.PF_Lernen > 1).mean():.0%} (Zufall {(Z.PF_Lernen > 1).mean():.0%}) | PF Lernen>1 UND Test>1: {((S.PF_Lernen > 1) & (S.PF_Test > 1)).mean():.0%} (Zufall {((Z.PF_Lernen > 1) & (Z.PF_Test > 1)).mean():.0%})")
    print(f"  Pkt je Trade Median: Setup {S.Pkt_je_Trade.median():+.2f} | Zufall {Z.Pkt_je_Trade.median():+.2f}")
    ns = S[(S.CRV == "1:3")]; print(f"  Nur 1:3 (dein Setup): Varianten {len(ns)}, PF Lernen>1: {(ns.PF_Lernen > 1).mean():.0%}, Median Pkt/Trade {ns.Pkt_je_Trade.median():+.2f}")
    top = S.sort_values("PF_Lernen", ascending=False).head(15)
    print(top[["Kerze", "Docht_Delta", "POC", "Bestaetigung", "Einstieg", "Fenster", "CRV", "Trades", "Trades_je_Tag", "Treffer", "Pkt_je_Trade", "PF_Lernen", "PF_Test", "PnL_je_Tag_USD", "PnL_Test_je_Tag"]].to_string(index=False))
    print(f"  Auswahl-Test: Top 15 nach PF Lernen -> PF Test Median {top.PF_Test.median():.2f}; Test-PnL je Tag Median {top.PnL_Test_je_Tag.median():+.1f} $")
# genau das beschriebene Setup (Kill Zone, 1:3, E1)
B_ = R[(R.Kontrolle == "Setup") & (R.Fenster.str.startswith("Kill")) & (R.CRV == "1:3") & (R.Einstieg.str.startswith("E1"))]
print("\nDein Setup woertlich (Kill Zone, Limit 1 Tick ueber POC, SL 3 Ticks unter POC, 1:3), alle Kerzen/Schwellen:")
print(B_[["Markt", "Kerze", "Docht_Delta", "POC", "Bestaetigung", "Zeitraum", "Trades", "Trades_je_Tag", "Treffer", "Pkt_je_Trade", "PF_Lernen", "PF_Test", "PnL_je_Tag_USD"]].sort_values(["Markt", "PF_Lernen"], ascending=[True, False]).head(40).to_string(index=False))
