# Runde 300: BTC "viele Trades am Tag" - NEUE Familien. Frage: Brutto-Vorteil je Trade > Kosten (Vantage ~8 Bp, CFD 12 Bp)?
# A MNQ->BTC Lead-Lag (US-Handelszeit): MNQ 5-Min-Rendite > k Sigma -> BTC gleiche Richtung naechste Minute, halten H.
# B ETH->BTC Lead-Lag: ETH 1-Min-Rendite > k Sigma, BTC hat < 1/2 davon mitgemacht -> BTC hinterher, halten H.
# C Funding-Zeitpunkte (00/08/16 UTC): 30 Min vorher gegen das Funding-Vorzeichen (Zahler schliessen), bzw. nach dem Termin mit.
# D Runde Marken (1.000 $): 1m-Schluss kreuzt Vielfaches von 1.000 -> mit (Ausbruch) bzw. gegen, halten H.
# E Kurzzeit-Extrem: 5/15-Min-Rendite < -3 Sigma -> Long (> +3 -> Short), halten H. F Wochenende: 60-Min-Rendite > 2 Sigma an Sa/So -> dagegen.
# Halten H = 5/15/30/60 Min, ohne Stop (reine Vorhersagekraft). Nicht ueberlappend. Kontrollen: gegen / Muenze. Lernen bis 2023 | Pruefen 24-25 | Test 2026.
import sys, glob, zipfile, itertools; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd, numba, markt
b = markt.lade("BTC").reset_index(drop=True); T = b.t.to_numpy(np.int64); C = b.c.to_numpy(float); N = len(T)
utc = pd.to_datetime(T, unit="s", utc=True); J = utc.year.to_numpy(); PER = np.where(J <= 2023, 0, np.where(J <= 2025, 1, 2)).astype(np.int64)
TAGE = (T.max() - T.min()) / 86400
lr = np.r_[0, np.diff(np.log(C))] * 1e4
@numba.njit
def fest(S, D, H, T, C, flips):
    out = np.zeros(len(S)); n = len(C); frei = 0; ok = np.zeros(len(S), np.bool_)
    for z in range(len(S)):
        i = S[z]
        if i < frei or i + H >= n or T[i + H] - T[i] != 60 * H: continue
        out[z] = D[z] * flips[z] * np.log(C[i + H] / C[i]) * 1e4; ok[z] = True; frei = i + H
    return out, ok
rows = []; rng = np.random.default_rng(5)
def test(fam, var, S, D):
    S = np.asarray(S, np.int64); D = np.asarray(D, np.int64); o = np.argsort(S); S, D = S[o], D[o]
    for H in (5, 15, 30, 60):
        for mod, fl in (("mit", np.ones(len(S), np.int64)), ("gegen", -np.ones(len(S), np.int64)), ("Muenze", rng.choice(np.array([-1, 1]), len(S)))):
            r, ok = fest(S + 1, D, H, T, C, fl); r = r[ok]; p = PER[S[ok] + 1]
            if len(r) < 50: continue
            z = dict(Familie=fam, Variante=var, Halten=H, Modus=mod, N=len(r), je_Tag=round(len(r) / TAGE, 1), Brutto_bp=round(r.mean(), 2))
            for k, lab in enumerate("LPT"): z[f"bp_{lab}"] = round(r[p == k].mean(), 2) if (p == k).any() else np.nan
            for kb in (8, 12):
                v = r - kb; z[f"PF{kb}"] = round(v[v > 0].sum() / max(-v[v < 0].sum(), 1e-9), 2)
            rows.append(z)
sd60 = pd.Series(lr).rolling(1440, min_periods=500).std().shift(1).to_numpy()
# ---- A MNQ -> BTC
m = markt.lade("MNQ").reset_index(drop=True); mt = m.t.to_numpy(); mr5 = np.log(m.c).diff(5).to_numpy() * 1e4
msd = pd.Series(mr5).rolling(2000, min_periods=500).std().shift(1).to_numpy(); mny = pd.to_datetime(mt, unit="s", utc=True).tz_convert("America/New_York")
mnm = (mny.hour * 60 + mny.minute).to_numpy(); bidx = np.searchsorted(T, mt); okb = (bidx < N) & (T[np.clip(bidx, 0, N - 1)] == mt) & (mnm >= 570) & (mnm < 955)
for k in (1.5, 2.0, 3.0):
    s = okb & (np.abs(mr5) > k * msd); test("A MNQ->BTC", f"MNQ 5m > {k} Sigma", bidx[s], np.sign(mr5[s]))
# ---- B ETH -> BTC
E = []
for f in sorted(glob.glob("daten/binance_1m_ETHUSDT/*.zip")):
    with zipfile.ZipFile(f) as z: e = pd.read_csv(z.open(z.namelist()[0]), header=None, usecols=[0, 4])
    e.columns = ["t", "c"]; e = e[pd.to_numeric(e.t, errors="coerce").notna()]; e["t"] = e.t.astype("int64"); e["t"] = np.where(e.t > 1e15, e.t // 1000000, e.t // 1000); E.append(e)
E = pd.concat(E).drop_duplicates("t").set_index("t").c.astype(float).reindex(T); er = np.log(E).diff().to_numpy() * 1e4
esd = pd.Series(er).rolling(1440, min_periods=500).std().shift(1).to_numpy()
for k in (2.0, 3.0, 4.0):
    s = (np.abs(er) > k * esd) & (np.sign(lr) * np.sign(er) * np.abs(lr) < 0.5 * np.abs(er)); s = np.nan_to_num(s).astype(bool)
    test("B ETH->BTC", f"ETH 1m > {k} Sigma, BTC < halb", np.flatnonzero(s), np.sign(er[s]))
# ---- C Funding
F = []
for f in sorted(glob.glob("daten/binance_funding/*.zip")):
    with zipfile.ZipFile(f) as z: F.append(pd.read_csv(z.open(z.namelist()[0])))
F = pd.concat(F); ft = (F.calc_time.to_numpy() // 1000 // 60) * 60; fr = F.last_funding_rate.to_numpy()
fi = np.searchsorted(T, ft); okf = (fi < N) & (fi > 60)
test("C Funding", "30 Min vorher gegen Funding-Vorzeichen", fi[okf] - 31, -np.sign(fr[okf]))
test("C Funding", "nach Termin mit Funding-Vorzeichen", fi[okf], np.sign(fr[okf]))
# ---- D Runde Marken
lv = np.floor(C / 1000); kr = np.flatnonzero(np.diff(lv) != 0) + 1; test("D Runde 1.000 $", "Kreuzung -> mit", kr, np.sign(C[kr] - C[kr - 1]))
# ---- E Kurzzeit-Extrem
for w in (5, 15):
    rw = np.log(pd.Series(C)).diff(w).to_numpy() * 1e4; sw = pd.Series(rw).rolling(1440, min_periods=500).std().shift(1).to_numpy()
    for k in (3.0, 4.0):
        s = np.nan_to_num(np.abs(rw) > k * sw).astype(bool); test("E Kurzzeit-Extrem", f"{w}m > {k} Sigma -> zurueck", np.flatnonzero(s), -np.sign(rw[s]))
# ---- F Wochenende
r60 = np.log(pd.Series(C)).diff(60).to_numpy() * 1e4; s60 = pd.Series(r60).rolling(10080, min_periods=3000).std().shift(1).to_numpy(); we = utc.dayofweek.to_numpy() >= 5
s = np.nan_to_num(we & (np.abs(r60) > 2 * s60)).astype(bool); test("F Wochenende", "60m > 2 Sigma -> zurueck", np.flatnonzero(s), -np.sign(r60[s]))
R = pd.DataFrame(rows); R.to_csv("nacht/r300_btc_neu.csv", index=False); pd.set_option("display.width", 250); pd.set_option("display.max_rows", 300)
print(R.to_string(index=False))
