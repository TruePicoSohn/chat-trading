# r646: Gold breite Suche ueber 17,8 Jahre (2009-03..2026-11) - Vorab: nacht/r646_vorab.json (Commit b9c81ca). NUR TICKS (5-s-Raster Bid/Ask).
# Teil c Sitzungsdrift, Teil b Swing (Tageskerzen, ueber Nacht, Swap), Teil a Intraday-Bibliothek (172 Signale) - je 5 Bloecke, robust = PF >= 1,1 in >= 4/5 Bloecken.
# Indikatoren, Signale, Motor unveraendert aus r641/r642/r302a (Textausschnitte); Preise float32 wegen Speicher (62,7 Mio. Zeilen).
import sys, warnings; warnings.filterwarnings("ignore"); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd, numba, talib
SP = "/tmp/claude-0/-home-user-chat-trading/753563d0-4c33-5f8a-8539-feba54a2882c/scratchpad/"
s641 = open("nacht/r641_gold_bibliothek.py").read(); exec(s641[s641.index("# ---------------- Indikatoren ----------------"):s641.index("@numba.njit\ndef sim(ev_bar")])
s642 = open("nacht/r642_gold_talib.py").read(); exec(s642[s642.index("@numba.njit\ndef sim3("):s642.rindex('if __name__ == "__main__":')])
s302 = open("nacht/r302a.py").read(); exec(s302[s302.index("def regeln("):s302.index("@numba.njit")])
BLOECKE = [("2009-12", 2009, 2012), ("2013-16", 2013, 2016), ("2017-20", 2017, 2020), ("2021-23", 2021, 2023), ("2024-26", 2024, 2026)]

Z1 = np.load(SP + "gold5s_0912.npz"); Z2 = np.load(SP + "gold5s.npz")
t = np.concatenate([Z1["t"], Z2["t"]]); q = np.concatenate([Z1["q"], Z2["q"]]); del Z1, Z2
assert (np.diff(t) > 0).all()
BO, BH, BL, BC, AO, AH, AL, AC = (np.ascontiguousarray(q[:, k]) for k in range(8)); del q
MO, MH, ML, MC = (BO + AO) / 2, (BH + AH) / 2, (BL + AL) / 2, (BC + AC) / 2
ny = pd.to_datetime(t, unit="s", utc=True).tz_convert("America/New_York")
sod = (ny.hour.to_numpy().astype(np.int32) * 3600 + ny.minute.to_numpy().astype(np.int32) * 60 + ny.second.to_numpy().astype(np.int32))
TSR = ((sod - 18 * 3600) % 86400).astype(np.int64); NYH = ny.hour.to_numpy().astype(np.int8)
DAYR = ((ny + pd.Timedelta(hours=6)).tz_localize(None).normalize() - pd.Timestamp("2000-01-01")).days.to_numpy().astype(np.int64); del ny, sod
d0 = DAYR.min(); DAYR -= d0; nd = int(DAYR.max()) + 1; JAHR_TAG = pd.to_datetime(np.arange(nd) + d0, unit="D", origin="2000-01-01").year.to_numpy()
WT_TAG = pd.to_datetime(np.arange(nd) + d0, unit="D", origin="2000-01-01").weekday.to_numpy()
ds = np.r_[0, np.flatnonzero(np.diff(DAYR)) + 1]; de = np.r_[ds[1:], len(DAYR)]; FLAT = np.full(nd, -1, np.int64)
for a_, b_ in zip(ds, de): k_ = a_ + np.searchsorted(TSR[a_:b_], 82500); FLAT[DAYR[a_]] = k_ if k_ < b_ else b_ - 1
OZ = 10.0; EIN_SPAET = 80700
print(f"5-s-Zeilen {len(t):,}: {pd.to_datetime(t[0], unit='s')} .. {pd.to_datetime(t[-1], unit='s')}, Handelstage {len(ds)}", flush=True)

def block_kz(jahr, usd, stress_usd=None):
    r = {}; ok = 0
    for nm, j0, j1 in BLOECKE:
        x = usd[(jahr >= j0) & (jahr <= j1)]; pf = x[x > 0].sum() / max(-x[x < 0].sum(), 1e-9) if len(x) else np.nan
        r[f"N_{nm}"] = len(x); r[f"PF_{nm}"] = round(pf, 3) if len(x) >= 5 else np.nan; ok += int(len(x) >= 30 and pf >= 1.1)
    r["PF_ges"] = round(usd[usd > 0].sum() / max(-usd[usd < 0].sum(), 1e-9), 3) if len(usd) else np.nan; r["usd_ges"] = round(usd.sum()); r["Bloecke_ok"] = ok
    if stress_usd is not None: r["PF_stress"] = round(stress_usd[stress_usd > 0].sum() / max(-stress_usd[stress_usd < 0].sum(), 1e-9), 3) if len(stress_usd) else np.nan
    r["robust"] = bool(ok >= 4 and r["PF_ges"] >= 1.15 and (stress_usd is None or r.get("PF_stress", 0) > 1)); return r

if __name__ == "__main__":
    pd.set_option("display.width", 260); pd.set_option("display.max_columns", 40); pd.set_option("display.max_colwidth", 60)
    # ---------- Teil c: Sitzungsdrift ----------
    SITZ = [("Asien 18-02", 0, 8 * 3600), ("London 02-08", 8 * 3600, 14 * 3600), ("NY 08-12", 14 * 3600, 18 * 3600), ("NY 12-16:55", 18 * 3600, 82500)]
    zc = []
    for a_, b_ in zip(ds, de):
        d = DAYR[a_]
        if WT_TAG[d] >= 5: continue
        for nm, s0, s1 in SITZ:
            k0 = a_ + np.searchsorted(TSR[a_:b_], s0); k1 = a_ + np.searchsorted(TSR[a_:b_], s1)
            if k0 >= b_ or k1 >= b_ or k1 - k0 < 50: continue
            zc.append((JAHR_TAG[d], nm, float(BO[k1] - AO[k0]), float(AO[k1] - BO[k0]) * -1, float(MO[k1] - MO[k0])))   # long netto, short netto, Mitte
    C = pd.DataFrame(zc, columns=["jahr", "sitz", "long", "short", "mitte"])
    print("\nTEIL c Sitzungen: Summe $ je Unze und Block (Mitte = ohne Kosten; long/short = netto mit Spread)")
    for nm in C.sitz.unique():
        X = C[C.sitz == nm]; zeile = []; vz = []
        for bn, j0, j1 in BLOECKE:
            Y = X[(X.jahr >= j0) & (X.jahr <= j1)]; zeile.append(f"{bn}: Mitte {Y.mitte.sum():+7.1f} | long {Y.long.sum():+7.1f} | short {Y.short.sum():+7.1f}"); vz.append(np.sign(Y.mitte.sum()))
        gleich = max(sum(v > 0 for v in vz), sum(v < 0 for v in vz))
        print(f"  {nm}: Vorzeichen gleich in {gleich}/5 Bloecken\n     " + "\n     ".join(zeile), flush=True)
    # ---------- Teil b: Swing auf Tageskerzen ----------
    tg_first = ds; tg_last = de - 1; tg_day = DAYR[ds]; okd = WT_TAG[tg_day] < 5
    tf_, tl_, tday = tg_first[okd], tg_last[okd], tg_day[okd]
    Do = MO[tf_].astype(np.float64); Dc = MC[tl_].astype(np.float64)
    Dh = np.array([MH[a_:b_ + 1].max() for a_, b_ in zip(tf_, tl_)], np.float64); Dl = np.array([ML[a_:b_ + 1].min() for a_, b_ in zip(tf_, tl_)], np.float64)
    nD = len(Dc); djahr = JAHR_TAG[tday]; sma_ = lambda n: pd.Series(Dc).rolling(n).mean().to_numpy()
    def zust_swing():
        S = {}
        S["SMA 20/100"] = np.sign(sma_(20) - sma_(100)); S["SMA 50/200"] = np.sign(sma_(50) - sma_(200)); S["Kurs vs SMA200"] = np.sign(Dc - sma_(200))
        for n, m in ((20, 10), (55, 20)):
            hi = pd.Series(Dh).rolling(n).max().shift(1).to_numpy(); lo = pd.Series(Dl).rolling(n).min().shift(1).to_numpy()
            hx = pd.Series(Dh).rolling(m).max().shift(1).to_numpy(); lx = pd.Series(Dl).rolling(m).min().shift(1).to_numpy(); st = np.zeros(nD); p = 0
            for i in range(nD):
                if p <= 0 and Dc[i] > hi[i]: p = 1
                elif p >= 0 and Dc[i] < lo[i]: p = -1
                elif p == 1 and Dc[i] < lx[i]: p = 0
                elif p == -1 and Dc[i] > hx[i]: p = 0
                st[i] = p
            S[f"Donchian {n}/{m}"] = st
        mon = pd.Series(pd.to_datetime(tday + d0, unit="D", origin="2000-01-01")).dt.to_period("M").to_numpy(); neu = np.r_[True, mon[1:] != mon[:-1]]
        for k in (21, 63, 126, 252):
            mom = np.r_[np.full(k, np.nan), Dc[k:] / Dc[:-k] - 1]; st = np.zeros(nD); p = 0
            for i in range(nD):
                if neu[i] and np.isfinite(mom[i]): p = np.sign(mom[i])
                st[i] = p
            S[f"Momentum {k // 21} Mon."] = st
        r2 = talib.RSI(Dc, 2); s5 = sma_(5); st = np.zeros(nD); p = 0
        for i in range(nD):
            if p == 0 and r2[i] < 10: p = 1
            elif p == 0 and r2[i] > 90: p = -1
            elif p == 1 and Dc[i] > s5[i]: p = 0
            elif p == -1 and Dc[i] < s5[i]: p = 0
            st[i] = p
        S["RSI2 10/90"] = st; return S
    def swing(st, nur_long, swap=True):
        st = np.nan_to_num(st).copy()
        if nur_long: st[st < 0] = 0
        trades = []; pos = 0; e = 0.0; i0 = 0
        for i in range(nD - 1):
            ziel = st[i]
            if ziel != pos:
                r = tf_[i + 1]
                if pos != 0:
                    x = BO[r] if pos == 1 else AO[r]; tage = int(tday[i + 1] - tday[i0]); sw = (0.03 if pos == 1 else 0.01) * Dc[i] / 365 * tage if swap else 0.0
                    trades.append((djahr[i0], pos * (x - e) - sw))
                pos = int(ziel)
                if pos != 0: e = AO[r] if pos == 1 else BO[r]; i0 = i + 1
        T = np.array(trades) if trades else np.zeros((0, 2)); return T[:, 0].astype(int), T[:, 1] * OZ
    S = zust_swing(); zb = []; rng = np.random.default_rng(646)
    for nm, st in S.items():
        for nl in (False, True):
            for sw in (True, False):
                j, u = swing(st, nl, sw); zb.append(dict(Regel=nm, Richtung="nur Long" if nl else "Long+Short", Swap="ja" if sw else "nein", N=len(u), **block_kz(j, u)))
    bh = np.ones(nD); j, u = swing(bh, True, True); zb.append(dict(Regel="Kaufen und Halten", Richtung="nur Long", Swap="ja", N=len(u), **block_kz(j, u)))
    # Kaufen-und-Halten je Block als Jahresstuecke (sonst 1 Trade)
    bhj = np.where(np.r_[True, djahr[1:] != djahr[:-1]], 0, 1).astype(float); bhj[bhj == 0] = 0; bh2 = np.ones(nD); bh2[np.r_[np.flatnonzero(np.diff(djahr)) , nD - 1]] = 0
    j, u = swing(bh2, True, True); zb.append(dict(Regel="Kaufen und Halten (je Jahr)", Richtung="nur Long", Swap="ja", N=len(u), **block_kz(j, u)))
    mz = []
    for s_ in range(50):
        wechsel = rng.random(nD) < 1 / 30; st = np.zeros(nD); p = 1
        for i in range(nD):
            if wechsel[i]: p = -p
            st[i] = p
        j, u = swing(st, False, True); mz.append(block_kz(j, u)["robust"])
    B = pd.DataFrame(zb); B.to_csv("nacht/r646_swing.csv", index=False)
    print("\nTEIL b Swing (Tageskerzen, Einstieg Folgetag, Swap Long -3 %/J, Short -1 %/J):")
    print(B[["Regel", "Richtung", "Swap", "N", "PF_2009-12", "PF_2013-16", "PF_2017-20", "PF_2021-23", "PF_2024-26", "PF_ges", "usd_ges", "Bloecke_ok", "robust"]].to_string(index=False))
    print(f"  Muenze (zufaellige Richtungswechsel ~ alle 30 Tage, 50 Saaten): robust {sum(mz)}/50", flush=True)
    # ---------- Teil a: Intraday-Bibliothek ----------
    zeilen = []
    for tfn, m in (("30m", 30), ("1h", 60), ("4h", 240)):
        k = t // (m * 60); st_ = np.r_[0, np.flatnonzero(np.diff(k)) + 1]; en_ = np.r_[st_[1:], len(k)]
        K = dict(first=st_, o=MO[st_].astype(np.float64), h=np.maximum.reduceat(MH, st_).astype(np.float64), l=np.minimum.reduceat(ML, st_).astype(np.float64),
                 c=MC[en_ - 1].astype(np.float64), nyh=NYH[en_ - 1].astype(np.int64))
        v = np.diff(np.r_[st_, len(k)]).astype(np.float64); o, h, l, c = K["o"], K["h"], K["l"], K["c"]; nb = len(c)
        S1, _, a = signale(K); R2 = regeln(o, h, l, c, v); e200 = ema(c, 200)
        F = {"keiner": (np.ones(nb, bool), np.ones(nb, bool)), "Trend EMA200": (c > e200, c < e200), "Sitzung 03-12": ((K["nyh"] >= 3) & (K["nyh"] < 12), (K["nyh"] >= 3) & (K["nyh"] < 12))}
        rng2 = np.random.default_rng(7 + m)
        quellen = [(f"r641 {kk}", np.asarray(vv, np.int64)) for kk, vv in S1.items()] + [(f"r302a {kk}", np.asarray(vv, np.int64)) for kk, vv in R2.items()] + \
                  [(f"MUENZE {s_}", np.where(rng2.random(nb) < 0.02, np.where(rng2.random(nb) < 0.5, 1, -1), 0)) for s_ in range(25)]
        print(f"{tfn}: {nb:,} Kerzen, {len(quellen)} Quellen", flush=True)
        for snm, sig in quellen:
            if not snm.startswith("MUENZE") and (sig != 0).sum() < 50: continue
            for fnm, (ml, ms) in F.items():
                eb, ed, ea, opp = ereignisse(sig, ml, ms, a)
                for xnm, mod, sm, tm, hb in (("X2 1,5 ATR + Gegensignal", 2, 1.5, 0.0, 0), ("X3 12 Kerzen", 3, 3.0, 0.0, 12)):
                    rows, pnl = sim3(eb, ed, ea, opp, K["first"], nb, BO, BH, BL, AO, AH, AL, TSR, DAYR, FLAT, mod, sm, tm, hb, EIN_SPAET)
                    jahr = JAHR_TAG[DAYR[rows]]; usd = pnl.astype(np.float64) * OZ
                    zeilen.append(dict(TF=tfn, Signal=snm, Filter=fnm, Ausstieg=xnm, muenze=snm.startswith("MUENZE"), **block_kz(jahr, usd, (pnl.astype(np.float64) - 0.2) * OZ)))
        print(f"  {tfn} fertig ({len(zeilen)})", flush=True)
    A = pd.DataFrame(zeilen); A.to_csv("nacht/r646_intraday.csv.gz", index=False); R_ = A[~A.muenze]; M_ = A[A.muenze]
    erw = M_.robust.mean() * len(R_)
    print(f"\nTEIL a Intraday: echt {len(R_)} Varianten, robust {R_.robust.sum()} ({100 * R_.robust.mean():.2f} %) | Muenze {len(M_)}, robust {M_.robust.sum()} ({100 * M_.robust.mean():.2f} %) -> Erwartung {erw:.1f}")
    print("Bloecke_ok-Verteilung echt:", R_.Bloecke_ok.value_counts().sort_index().to_dict(), "| Muenze:", M_.Bloecke_ok.value_counts().sort_index().to_dict())
    V = R_[R_.robust].sort_values("PF_ges", ascending=False)
    print(V[["TF", "Signal", "Filter", "Ausstieg", "PF_2009-12", "PF_2013-16", "PF_2017-20", "PF_2021-23", "PF_2024-26", "PF_ges", "PF_stress", "usd_ges"]].head(40).to_string(index=False))
    print(f"\nURTEIL a: {'echte Gold-Bausteine (deutlich ueber Zufall)' if len(V) > max(3, 2 * erw) else 'nicht besser als Zufall'}")
