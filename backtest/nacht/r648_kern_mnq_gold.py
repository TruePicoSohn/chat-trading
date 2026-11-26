# r648: Vorab nacht/r648_vorab.json (Commit 68cffc2). NUR TICKS. Gold 2009-03..2026-11 (5-s Bid/Ask, r646-Lader), MNQ 2024-11..2026-11 (5-s Trades, r648a).
# C Intraday-Momentum Gold, B Mechanismus (andere Ausloeser in ruhiger Trendphase) Gold, A Gold-Kern-Raster auf MNQ (Aussertest), D Sitzungsfilter fuer den Kern (Gold).
import sys, io, contextlib, warnings; warnings.filterwarnings("ignore"); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd
src = open("nacht/r646_gold_breit.py").read().rsplit('if __name__ == "__main__":', 1)[0]
with contextlib.redirect_stdout(io.StringIO()): exec(src)
pf_ = lambda x: x[x > 0].sum() / max(-x[x < 0].sum(), 1e-9)
tsr_ = lambda sek: (sek - 18 * 3600) % 86400
GRID = [(f_, s_, tr, thr, kst) for tr in (150, 200, 300, 400) for thr in (0.8, 0.9, 1.0, 1.1) for f_ in (10, 15, 20, 25, 30) for s_ in (40, 50, 60, 80) for kst in (1.5, 2.0, 2.5, 3.0)]

def kerzen(tt, H_, L_, C_, m):
    k = tt // (m * 60); st_ = np.r_[0, np.flatnonzero(np.diff(k)) + 1]; en_ = np.r_[st_[1:], len(k)]
    return st_, en_, np.maximum.reduceat(H_, st_).astype(np.float64), np.minimum.reduceat(L_, st_).astype(np.float64), C_[en_ - 1].astype(np.float64)

if __name__ == "__main__":
    pd.set_option("display.width", 260); pd.set_option("display.max_columns", 40)
    tage = [(a_, b_, int(DAYR[a_])) for a_, b_ in zip(ds, de) if WT_TAG[DAYR[a_]] < 5]
    idx = lambda a_, b_, sek: (lambda k: k if k < b_ else None)(a_ + np.searchsorted(TSR[a_:b_], tsr_(sek)))
    # ---------------- C: Intraday-Momentum Gold ----------------
    zc = []
    for a_, b_, d in tage:
        k = {s: idx(a_, b_, s) for s in (8 * 3600 + 1200, 8 * 3600 + 3000, 13 * 3600, 13 * 3600 + 1800, 16 * 3600 + 1500, 16 * 3600 + 3300)}
        if any(v is None or v == a_ for v in k.values()) or TSR[a_] > 4000: continue
        p0820, p0850, p1625 = MC[k[30000] - 1], MC[k[31800] - 1], MC[k[59100] - 1]; p18 = MO[a_]
        for nm, r, ke, kx in (("C1 08:20-08:50 -> 13:00-13:30", p0850 - p0820, k[46800], k[48600]), ("C2 18:00-08:50 -> 13:00-13:30", p0850 - p18, k[46800], k[48600]),
                              ("C3 18:00-16:25 -> 16:25-16:55", p1625 - p18, k[59100], k[60900])):
            if r == 0 or kx <= ke: continue
            sd = 1 if r > 0 else -1; mitte = sd * float(MO[kx] - MO[ke]); daten = float(BO[kx] - AO[ke]) if sd == 1 else float(BO[ke] - AO[kx])
            zc.append((nm, JAHR_TAG[d], mitte - 0.22, daten))
    C_ = pd.DataFrame(zc, columns=["regel", "jahr", "mgc", "daten"])
    print("C Intraday-Momentum Gold (MGC-Kosten 0,22 $/oz):")
    for nm, X in C_.groupby("regel"):
        bl = [X[(X.jahr >= j0) & (X.jahr <= j1)].mgc.sum() for _, j0, j1 in BLOECKE]; ok = pf_(X.mgc.values) >= 1.2 and sum(b > 0 for b in bl) >= 4
        print(f"  {nm}: N {len(X)}, PF MGC {pf_(X.mgc.values):.2f}, Summe {X.mgc.sum():+.0f} $/oz, je Block {[round(b) for b in bl]} | Datenspread PF {pf_(X.daten.values):.2f} -> {'BESTANDEN' if ok else 'nicht bestanden'}", flush=True)
    # ---------------- B: Mechanismus Gold ----------------
    zb = []
    for tfn, m in (("30m", 30), ("1h", 60)):
        st_, en_, h, l, c = kerzen(t, MH, ML, MC, m); nb = len(c); a = atr(h, l, c); vr = a / np.maximum(atr(h, l, c, 100), 1e-12); e200 = ema(c, 200)
        hh = lambda n: pd.Series(h).rolling(n).max().shift(1).to_numpy(); ll = lambda n: pd.Series(l).rolling(n).min().shift(1).to_numpy()
        macd = ema(c, 12) - ema(c, 26)
        AUSL = {f"Donchian {n}": np.where(kreuz(c, hh(n)) == 1, 1, np.where(kreuz(c, ll(n)) == -1, -1, 0)) for n in (10, 20, 40)}
        AUSL["MACD 12/26/9"] = kreuz(macd, ema(macd, 9)); AUSL["RSI14 kreuzt 50"] = kreuz(rsi(c, 14), np.full(nb, 50.0))
        for anm, sig in AUSL.items():
            for thr in (0.9, 1.0):
                vm = vr <= thr; eb, ed, ea, opp = ereignisse(sig, (c > e200) & vm, (c < e200) & vm, a)
                for kst in (2.0, 2.5, 3.0):
                    rows, pnl = sim3(eb, ed, ea, opp, st_, nb, BO, BH, BL, AO, AH, AL, TSR, DAYR, FLAT, 2, kst, 0.0, 0, EIN_SPAET); p64 = pnl.astype(np.float64)
                    zb.append(dict(TF=tfn, Ausloeser=anm, ruhig=thr, stop=kst, **block_kz(JAHR_TAG[DAYR[rows]], p64 * OZ, (p64 - 0.2) * OZ)))
    B_ = pd.DataFrame(zb); B_.to_csv("nacht/r648_mechanismus.csv", index=False)
    print(f"\nB Mechanismus Gold: {len(B_)} Varianten, robust {B_.robust.sum()} ({100 * B_.robust.mean():.1f} %) vs. Muenze r647 0,16 % -> "
          f"{'ALLGEMEIN (Timing in ruhiger Trendphase)' if B_.robust.mean() >= 0.05 else 'nicht allgemein'}")
    print(B_.groupby("Ausloeser").agg(robust_pct=("robust", lambda s: 100 * s.mean()), PF_med=("PF_ges", "median"), Bl_ok=("Bloecke_ok", "mean")).round(2).to_string())
    print(B_[["TF", "Ausloeser", "ruhig", "stop", "PF_2009-12", "PF_2013-16", "PF_2017-20", "PF_2021-23", "PF_2024-26", "PF_ges", "robust"]].to_string(index=False), flush=True)
    # ---------------- A: Gold-Kern auf MNQ ----------------
    Zm = np.load("/tmp/claude-0/-home-user-chat-trading/753563d0-4c33-5f8a-8539-feba54a2882c/scratchpad/mnq5s.npz")
    tm = Zm["t"]; Om, Hm, Lm, Cm = Zm["O"], Zm["H"], Zm["L"], Zm["C"]
    BOm, BHm, BLm, AOm, AHm, ALm = Om - 0.125, Hm - 0.125, Lm - 0.125, Om + 0.125, Hm + 0.125, Lm + 0.125
    nym = pd.to_datetime(tm, unit="s", utc=True).tz_convert("America/New_York"); sodm = (nym.hour * 3600 + nym.minute * 60 + nym.second).to_numpy()
    TSRm = ((sodm - 18 * 3600) % 86400).astype(np.int64); dtm = (nym + pd.Timedelta(hours=6)).tz_localize(None).normalize()
    DAYRm = (dtm - pd.Timestamp("2000-01-01")).days.to_numpy().astype(np.int64); d0m = DAYRm.min(); DAYRm -= d0m; ndm = int(DAYRm.max()) + 1
    FLATm = np.full(ndm, -1, np.int64); dsm = np.r_[0, np.flatnonzero(np.diff(DAYRm)) + 1]; dem = np.r_[dsm[1:], len(DAYRm)]
    for a_, b_ in zip(dsm, dem): k_ = a_ + np.searchsorted(TSRm[a_:b_], 82500); FLATm[DAYRm[a_]] = k_ if k_ < b_ else b_ - 1
    DAT_TAG = pd.to_datetime(np.arange(ndm) + d0m, unit="D", origin="2000-01-01")
    HJ = np.searchsorted(np.array(["2025-05-24", "2025-11-24", "2026-05-24"], dtype="datetime64[ns]"), DAT_TAG.values, side="right")   # 0..3
    def kz_m(rows, pts):
        hj = HJ[DAYRm[rows]]; r = {}; ok = 0; net = pts - 0.5; st = pts - 1.0
        for q in range(4):
            x = net[hj == q]; p = pf_(x) if len(x) else np.nan; r[f"PF_H{q + 1}"] = round(p, 3) if len(x) >= 5 else np.nan; r[f"N_H{q + 1}"] = len(x); ok += int(len(x) >= 10 and p >= 1.1)
        r.update(N=len(net), PF_ges=round(pf_(net), 3), PF_stress=round(pf_(st), 3), pkt_ges=round(net.sum(), 1), Bloecke_ok=ok)
        r["robust"] = bool(ok >= 3 and r["PF_ges"] >= 1.15 and r["PF_stress"] > 1); return r
    za = []; rng = np.random.default_rng(648)
    for tfn, m in (("30m", 30), ("1h", 60)):
        st_, en_, h, l, c = kerzen(tm, Hm, Lm, Cm, m); nb = len(c); a = atr(h, l, c); vr = a / np.maximum(atr(h, l, c, 100), 1e-12)
        E_ = {n_: ema(c, n_) for n_ in (10, 15, 20, 25, 30, 40, 50, 60, 80, 150, 200, 300, 400)}
        for f_, s_, tr, thr, kst in GRID:
            vm = vr <= thr; eb, ed, ea, opp = ereignisse(kreuz(E_[f_], E_[s_]), (c > E_[tr]) & vm, (c < E_[tr]) & vm, a)
            rows, pnl = sim3(eb, ed, ea, opp, st_, nb, BOm, BHm, BLm, AOm, AHm, ALm, TSRm, DAYRm, FLATm, 2, kst, 0.0, 0, 80700)
            za.append(dict(TF=tfn, schnell=f_, langsam=s_, trend=tr, ruhig=thr, stop=kst, muenze=False, **kz_m(rows, pnl.astype(np.float64))))
        for tr in (150, 200, 300, 400):
            tl, ts = c > E_[tr], c < E_[tr]; vm1 = vr <= 1.0
            for sd_ in range(20):
                ev = (rng.random(nb) < 0.02) & vm1; sig = np.where(ev, np.where(tl, 1, np.where(ts, -1, 0)), 0)
                eb, ed, ea, opp = ereignisse(sig, np.ones(nb, bool), np.ones(nb, bool), a)
                for kst in (1.5, 2.0, 2.5, 3.0):
                    rows, pnl = sim3(eb, ed, ea, opp, st_, nb, BOm, BHm, BLm, AOm, AHm, ALm, TSRm, DAYRm, FLATm, 2, kst, 0.0, 0, 80700)
                    za.append(dict(TF=tfn, schnell=0, langsam=0, trend=tr, ruhig=1.0, stop=kst, muenze=True, **kz_m(rows, pnl.astype(np.float64))))
        print(f"A MNQ {tfn} fertig", flush=True)
    A_ = pd.DataFrame(za); A_.to_csv("nacht/r648_kern_mnq.csv.gz", index=False); R_, M_ = A_[~A_.muenze], A_[A_.muenze]
    mitte = R_[(R_.TF == "30m") & (R_.schnell == 20) & (R_.langsam == 50) & (R_.trend == 200) & (R_.ruhig == 0.9) & (R_.stop == 2.5)].iloc[0]
    ok_a = R_.robust.mean() >= 0.05 and R_.robust.mean() >= 2 * M_.robust.mean() and mitte.PF_ges >= 1.1
    print(f"\nA Gold-Kern auf MNQ (Pkt, Kommission 0,5): robust {R_.robust.sum()}/{len(R_)} ({100 * R_.robust.mean():.1f} %) | Muenze {M_.robust.sum()}/{len(M_)} ({100 * M_.robust.mean():.1f} %)"
          f" | Median-PF echt {R_.PF_ges.median():.3f} vs. Muenze {M_.PF_ges.median():.3f}")
    print(f"  Kern-Mitte 30m 20/50/200/0,9/2,5: N {mitte.N}, PF {mitte.PF_ges}, Halbjahre {[mitte[f'PF_H{q}'] for q in range(1, 5)]}, {mitte.pkt_ges:+.0f} Pkt")
    for dim in ("TF", "schnell", "trend", "ruhig", "stop"):
        print(f"  je {dim}: " + ", ".join(f"{k}: {100 * v:.1f} %" for k, v in R_.groupby(dim).robust.mean().items()))
    print(f"URTEIL A: {'Kern UEBERTRAEGT sich auf MNQ' if ok_a else 'Kern uebertraegt sich NICHT auf MNQ'}", flush=True)
    # ---------------- D: Sitzungsfilter Kern Gold ----------------
    zd = []
    for tfn, m in (("30m", 30), ("1h", 60)):
        st_, en_, h, l, c = kerzen(t, MH, ML, MC, m); nb = len(c); a = atr(h, l, c); vr = a / np.maximum(atr(h, l, c, 100), 1e-12)
        hr = NYH[en_ - 1].astype(np.int64); asien = (hr >= 18) | (hr < 8); westen = (hr >= 8) & (hr < 17)
        E_ = {n_: ema(c, n_) for n_ in (10, 15, 20, 25, 30, 40, 50, 60, 80, 150, 200, 300, 400)}
        for f_, s_, tr, thr, kst in GRID:
            vm = vr <= thr; eb, ed, ea, opp = ereignisse(kreuz(E_[f_], E_[s_]), (c > E_[tr]) & vm & asien, (c < E_[tr]) & vm & westen, a)
            rows, pnl = sim3(eb, ed, ea, opp, st_, nb, BO, BH, BL, AO, AH, AL, TSR, DAYR, FLAT, 2, kst, 0.0, 0, EIN_SPAET); p64 = pnl.astype(np.float64)
            zd.append(dict(TF=tfn, schnell=f_, langsam=s_, trend=tr, ruhig=thr, stop=kst, **block_kz(JAHR_TAG[DAYR[rows]], p64 * OZ, (p64 - 0.2) * OZ)))
        print(f"D {tfn} fertig", flush=True)
    D_ = pd.DataFrame(zd); D_.to_csv("nacht/r648_sitzungsfilter.csv.gz", index=False)
    alt = pd.read_csv("nacht/r647_kern_landschaft.csv.gz"); alt = alt[~alt.muenze]
    P = D_.merge(alt, on=["TF", "schnell", "langsam", "trend", "ruhig", "stop"], suffixes=("", "_alt"))
    bl_diff = [(P[f"PF_{nm}"] - P[f"PF_{nm}_alt"]).median() for nm, _, _ in BLOECKE]
    ok_d = D_.robust.mean() > alt.robust.mean() and (P.PF_ges - P.PF_ges_alt).median() > 0 and sum(x > 0 for x in bl_diff) >= 4
    print(f"\nD Sitzungsfilter (Long nur Asien/London, Short nur ab 08:00 NY): robust {D_.robust.sum()} ({100 * D_.robust.mean():.1f} %) vs. ohne Filter {100 * alt.robust.mean():.1f} %"
          f" | Median gepaarte PF-Differenz {(P.PF_ges - P.PF_ges_alt).median():+.3f} | je Block {[round(x, 3) for x in bl_diff]} -> {'BESSER' if ok_d else 'nicht besser'}")
    print(D_[D_.robust].sort_values("PF_ges", ascending=False)[["TF", "schnell", "langsam", "trend", "ruhig", "stop", "PF_2009-12", "PF_2013-16", "PF_2017-20", "PF_2021-23",
                                                               "PF_2024-26", "PF_ges", "usd_ges"]].head(15).to_string(index=False))
