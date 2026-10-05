# Runde 452: TAGESTYP-VORHERSAGE (gelernt) auf 5 Jahren echter MNQ-Daten (2021-09..2026-09). Um 10:30 NY: kommt ein Trendtag? Nur dann bis Schluss handeln.
#   Merkmale (nur bis 10:29 bekannt): Eroeffnungsluecke, Nacht-Spanne/-Rendite, erste Stunde (Rendite, Spanne, Lage des Kurses, Volumen vs. 20 Tage), Vortag (Trendguete, Rendite,
#   Abstand Vortageshoch/-tief), Wochentag, BTC-Nachtrendite (Binance 18:00-09:30), alles in Tages-ATR(20).
#   A) Richtung = erste Stunde, Stop = Gegenseite der ersten Stunde; Modell schaetzt P(Gewinn) -> handeln ab Schwelle.  B) Modell schaetzt Richtung bis 16:00, Stop 1x Spanne erste Stunde.
#   Einstieg 10:30 Markt +1 Tick, Ausstieg Stop (+1 Tick) oder 15:59 Schluss -1 Tick, 0,5 Pkt Gebuehr. Walk-Forward je Quartal (Training alle Vortage, >= 250 Tage).
#   Eichung: gleiche Pipeline mit zufaellig vertauschten Trainings-Zielen (10 Laeufe).
import numpy as np, pandas as pd, os
from sklearn.ensemble import HistGradientBoostingClassifier
TK = 0.25
def pf(v): v = np.asarray(v); return v[v > 0].sum() / max(-v[v <= 0].sum(), 1e-9) if len(v) else 0.0
def daten():
    x = pd.read_parquet("daten/hist/m1_MNQ.parquet"); ny = pd.to_datetime(x.t, unit="s", utc=True).dt.tz_convert("America/New_York")
    x["td"] = (ny + pd.Timedelta(hours=6)).dt.date.astype(str).to_numpy(); x["m"] = (ny.dt.hour * 60 + ny.dt.minute).to_numpy(); x.loc[x.m >= 1080, "m"] -= 1440
    haupt = x.groupby("td").sym.agg(lambda s: s.value_counts().index[0]); x = x[x.sym.to_numpy() == haupt.reindex(x.td).to_numpy()]; x = x[(x.m >= -360) & (x.m < 960)]
    cols = range(-360, 960); P = {k: x.pivot_table(index="td", columns="m", values=k, aggfunc="first" if k == "o" else ("max" if k == "h" else ("min" if k == "l" else ("last" if k == "c" else "sum")))).reindex(columns=cols) for k in ("o", "h", "l", "c", "v")}
    ok = P["o"].loc[:, 570:959].notna().sum(axis=1) >= 370
    for k in P: P[k] = P[k][ok]
    P["c"] = P["c"].ffill(axis=1).bfill(axis=1); P["o"] = P["o"].fillna(P["c"].shift(1, axis=1)).bfill(axis=1); P["h"] = P["h"].fillna(P["c"]); P["l"] = P["l"].fillna(P["c"]); P["v"] = P["v"].fillna(0)
    D = P["o"].index.to_numpy(); O, H, L, C, V = (P[k].to_numpy(float) for k in ("o", "h", "l", "c", "v")); return D, O, H, L, C, V
def ix(m): return m + 360
def merkmale(D, O, H, L, C, V):
    rth = slice(ix(570), ix(960)); dh = H[:, rth].max(1); dl = L[:, rth].min(1); atr = pd.Series(dh - dl).rolling(20, min_periods=10).mean().shift(1).to_numpy()
    pc = np.r_[np.nan, C[:-1, ix(959)]]; ph = np.r_[np.nan, dh[:-1]]; pl = np.r_[np.nan, dl[:-1]]; po = np.r_[np.nan, O[:-1, ix(570)]]
    fh = slice(ix(570), ix(630)); on = slice(ix(-360), ix(570)); fhh = H[:, fh].max(1); fhl = L[:, fh].min(1); c1029 = C[:, ix(629)]
    fhv = V[:, fh].sum(1); fhv20 = pd.Series(fhv).rolling(20, min_periods=10).mean().shift(1).to_numpy()
    btc = pd.read_parquet("daten/btc_binance_1m_247.parquet", columns=["t", "c"]).drop_duplicates("t").set_index("t").c
    ts = lambda d, hm, tage=0: int((pd.Timestamp(f"{d} {hm}", tz="America/New_York") - pd.Timedelta(days=tage)).tz_convert("UTC").value // 10**9)
    bret = np.array([(btc.asof(ts(d, "09:29")) / btc.asof(ts(d, "18:00", 1)) - 1) * 1e4 for d in D])
    F = pd.DataFrame({"luecke": (O[:, ix(570)] - pc) / atr, "nacht_spanne": (H[:, on].max(1) - L[:, on].min(1)) / atr, "nacht_rend": (C[:, ix(569)] - O[:, ix(-360)]) / atr,
                      "fh_rend": (c1029 - O[:, ix(570)]) / atr, "fh_spanne": (fhh - fhl) / atr, "fh_lage": (c1029 - fhl) / np.maximum(fhh - fhl, TK), "fh_vol": fhv / fhv20,
                      "vortag_guete": np.abs(pc - po) / np.maximum(ph - pl, TK), "vortag_rend": (pc - po) / atr, "ab_vortag_hoch": (ph - c1029) / atr, "ab_vortag_tief": (c1029 - pl) / atr,
                      "wochentag": pd.to_datetime(D).dayofweek.to_numpy(), "btc_nacht_bp": bret, "atr_rel": atr / c1029 * 1e4})
    return F, fhh, fhl
def handel(O, H, L, C, d, stop):
    e = O[:, ix(630)] + d * TK; seg = slice(ix(630), ix(960)); res = np.full(len(O), np.nan)
    for i in range(len(O)):
        if d[i] == 0 or not np.isfinite(stop[i]): continue
        lo = L[i, seg]; hi = H[i, seg]; hit = np.flatnonzero(lo <= stop[i]) if d[i] == 1 else np.flatnonzero(hi >= stop[i])
        if len(hit): j = hit[0]; op = O[i, ix(630) + j]; x = (min(op, stop[i]) if d[i] == 1 else max(op, stop[i])) - d[i] * TK
        else: x = C[i, ix(959)] - d[i] * TK
        res[i] = ((x - e[i]) * d[i] - 0.5) * 2.0
    return res
def wf_proba(F, y, quartal, rng=None):
    p = np.full(len(y), np.nan); uq = sorted(set(quartal))
    for q in uq:
        tr = np.flatnonzero((quartal < q) & np.isfinite(y)); te = np.flatnonzero(quartal == q)
        if len(tr) < 250: continue
        yt = y[tr].copy()
        if rng is not None: yt = rng.permutation(yt)
        m = HistGradientBoostingClassifier(max_iter=150, learning_rate=0.05, max_leaf_nodes=8, min_samples_leaf=30, l2_regularization=1.0, random_state=0).fit(F.iloc[tr], yt)
        p[te] = m.predict_proba(F.iloc[te])[:, 1]
    return p
if __name__ == "__main__":
    D, O, H, L, C, V = daten(); F, fhh, fhl = merkmale(D, O, H, L, C, V); quartal = np.array([f"{d[:4]}Q{(int(d[5:7]) - 1) // 3 + 1}" for d in D]); jahr = np.array([d[:4] for d in D])
    print(f"Tage {len(D)} {D[0]} .. {D[-1]}", flush=True)
    dA = np.sign(F.fh_rend.fillna(0).to_numpy()).astype(int); rA = handel(O, H, L, C, dA, np.where(dA == 1, fhl - TK, fhh + TK))
    yA = np.where(np.isfinite(rA), (rA > 0).astype(float), np.nan); pA = wf_proba(F, yA, quartal); test = np.isfinite(pA)
    print(f"\n=== A) Richtung erste Stunde, Stop Gegenseite: ohne Filter (Testzeitraum {D[test][0]}..): {np.sum(test & np.isfinite(rA))} Trades, PF {pf(rA[test & np.isfinite(rA)]):.3f} ===")
    for thr in (0.5, 0.55, 0.6, 0.65, 0.7):
        s = test & (pA > thr) & np.isfinite(rA); v = rA[s]; print(f"  P > {thr:.2f}: {len(v)} Trades ({len(v) / test.sum():.2f}/Tag), WR {(v > 0).mean() if len(v) else 0:.0%}, PF {pf(v):.2f}, {v.mean() if len(v) else 0:+.1f} $/Trade | je Jahr: " + ", ".join(f"{y} {pf(rA[s & (jahr == y)]):.2f}" for y in sorted(set(jahr[s]))), flush=True)
    # B) Richtung gelernt
    yB = np.where(np.isfinite(C[:, ix(959)]), (C[:, ix(959)] > O[:, ix(630)]).astype(float), np.nan); pB = wf_proba(F, yB, quartal)
    print(f"\n=== B) Richtung gelernt (bis 16:00), Stop 1x Spanne erste Stunde ===")
    for thr in (0.05, 0.1, 0.15, 0.2):
        dB = np.where(test & (np.abs(pB - 0.5) > thr), np.sign(pB - 0.5), 0).astype(int); sp = fhh - fhl; rB = handel(O, H, L, C, dB, np.where(dB == 1, O[:, ix(630)] - sp, O[:, ix(630)] + sp))
        v = rB[np.isfinite(rB)]; print(f"  |P-0,5| > {thr:.2f}: {len(v)} Trades, WR {(v > 0).mean() if len(v) else 0:.0%}, PF {pf(v):.2f}, {v.mean() if len(v) else 0:+.1f} $/Trade | je Jahr: " + ", ".join(f"{y} {pf(rB[np.isfinite(rB) & (jahr == y)]):.2f}" for y in sorted(set(jahr[np.isfinite(rB)]))), flush=True)
    # Eichung A mit vertauschten Zielen
    Z = []
    for k in range(10):
        pz = wf_proba(F, yA, quartal, np.random.default_rng(900 + k)); Z.append([pf(rA[test & (pz > t) & np.isfinite(rA)]) for t in (0.55, 0.6, 0.65)])
    Z = np.array(Z); print(f"\n  Eichung A (Ziele im Training zufaellig vertauscht, 10 Laeufe): PF bei P>0,55/0,60/0,65 Median {np.median(Z[:, 0]):.2f}/{np.median(Z[:, 1]):.2f}/{np.median(Z[:, 2]):.2f}, max {Z[:, 0].max():.2f}/{Z[:, 1].max():.2f}/{Z[:, 2].max():.2f}", flush=True)
