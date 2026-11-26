# r642: Gold XAUUSD - grosse TA-Lib-Bibliothek aus r302a (~145 Regeln inkl. 61 Kerzenmuster) auf Ticks. Vorab: nacht/r642_vorab.json. NUR TICKS (5-s-Raster, Bid/Ask, intraday).
import sys, io, contextlib, warnings; warnings.filterwarnings("ignore"); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd, numba, talib
g = {"__name__": "modul"}
with contextlib.redirect_stdout(io.StringIO()): exec(open("nacht/r641_gold_bibliothek.py").read().rsplit('if __name__ == "__main__":', 1)[0], g)
src302 = open("nacht/r302a.py").read(); regeln_src = src302[src302.index("def regeln("):src302.index("@numba.njit")]
exec(regeln_src)                                                                                       # regeln(o, h, l, c, v) unveraendert aus r302a
for k in ("t", "n_", "BO", "BH", "BL", "AO", "AH", "AL", "TSR", "DAYR", "FLAT", "EIN_SPAET", "kerzen", "atr", "ema", "adx_di", "bewerte"): globals()[k] = g[k]

@numba.njit
def sim3(ev_bar, ev_dir, ev_atr, opp_bar, first, nbar, BO, BH, BL, AO, AH, AL, TSR, DAYR, FLAT, modus, sm, tm, halten, ein_spaet):
    n = len(ev_bar); out_row = np.empty(n, np.int64); out_pnl = np.empty(n); m = 0; frei = -1
    for k in range(n):
        b = ev_bar[k]
        if b + 1 >= nbar: continue
        r0 = first[b + 1]
        if r0 <= frei or TSR[r0] > ein_spaet: continue
        fr = FLAT[DAYR[r0]]
        if r0 >= fr: continue
        s = ev_dir[k]; a = ev_atr[k]
        if not (a > 0): continue
        e = AO[r0] if s == 1 else BO[r0]; stop = e - s * sm * a; tp = e + s * tm * a if tm > 0 else np.nan; ende = fr
        if modus == 2 and opp_bar[k] >= 0 and opp_bar[k] + 1 < nbar:
            ro = first[opp_bar[k] + 1]
            if ro < ende: ende = ro
        if modus == 3 and b + 1 + halten < nbar:
            ro = first[b + 1 + halten]
            if ro < ende: ende = ro
        x = np.nan; rx = ende
        for r in range(r0, ende):
            if s == 1:
                if BL[r] <= stop: x = BO[r] if (r > r0 and BO[r] <= stop) else stop; rx = r; break
                if tm > 0 and BH[r] >= tp: x = tp; rx = r; break
            else:
                if AH[r] >= stop: x = AO[r] if (r > r0 and AO[r] >= stop) else stop; rx = r; break
                if tm > 0 and AL[r] <= tp: x = tp; rx = r; break
        if x != x: x = BO[ende] if s == 1 else AO[ende]
        out_row[m] = r0; out_pnl[m] = s * (x - e); m += 1; frei = rx
    return out_row[:m], out_pnl[:m]

def ereignisse(sig, ml, ms, a):
    eb = np.flatnonzero(((sig == 1) & ml) | ((sig == -1) & ms)); ed = sig[eb].astype(np.int64)
    lb, sb = eb[ed == 1], eb[ed == -1]; opp = np.full(len(eb), -1, np.int64)
    for arr, sel in ((sb, ed == 1), (lb, ed == -1)):
        if len(arr): j = np.searchsorted(arr, eb[sel], side="right"); opp[sel] = np.where(j < len(arr), arr[np.minimum(j, len(arr) - 1)], -1)
    return eb.astype(np.int64), ed, a[eb], opp

if __name__ == "__main__":
    pd.set_option("display.width", 260); pd.set_option("display.max_columns", 30); pd.set_option("display.max_colwidth", 60)
    zeilen = []; TR = {}; rng = np.random.default_rng(42)
    AUS = (("X1 1/2 ATR", 1, 1.0, 2.0, 0), ("X2 1,5 ATR + Gegensignal", 2, 1.5, 0.0, 0), ("X3 12 Kerzen", 3, 3.0, 0.0, 12))
    for tfn, m in (("5m", 5), ("15m", 15), ("1h", 60), ("4h", 240)):
        K = kerzen(m); o, h, l, c = (K[x].astype(np.float64) for x in ("o", "h", "l", "c")); v = np.add.reduceat(n_.astype(np.float64), K["first"])
        R = regeln(o, h, l, c, v); a = atr(h, l, c); e200 = ema(c, 200); ax = adx_di(h, l, c)[0]; nb = len(c)
        F = {"keiner": (np.ones(nb, bool), np.ones(nb, bool)), "Trend EMA200": (c > e200, c < e200), "ADX>25": (ax > 25, ax > 25),
             "Sitzung 03-12": ((K["nyh"] >= 3) & (K["nyh"] < 12), (K["nyh"] >= 3) & (K["nyh"] < 12))}
        print(f"{tfn}: {nb:,} Kerzen, {len(R)} Regeln", flush=True)
        quellen = [(k_, np.asarray(s_, np.int64)) for k_, s_ in R.items()] + [(f"MUENZE {s_}", np.where(rng.random(nb) < 0.02, np.where(rng.random(nb) < 0.5, 1, -1), 0)) for s_ in range(25)]
        for snm, sig in quellen:
            if not snm.startswith("MUENZE") and (sig != 0).sum() < 50: continue
            for fnm, (ml, ms) in F.items():
                eb, ed, ea, opp = ereignisse(sig, ml, ms, a)
                for xnm, mod, sm, tm, hb in AUS:
                    rows, pnl = sim3(eb, ed, ea, opp, K["first"], nb, BO, BH, BL, AO, AH, AL, TSR, DAYR, FLAT, mod, sm, tm, hb, EIN_SPAET)
                    z = dict(TF=tfn, Signal=snm, Filter=fnm, Ausstieg=xnm, muenze=snm.startswith("MUENZE"), **bewerte(rows, pnl)); zeilen.append(z)
                    if not z["muenze"]: TR[(tfn, snm, fnm, xnm)] = (rows, pnl)
        print(f"  {tfn} fertig ({len(zeilen)} Varianten)", flush=True)
    E = pd.DataFrame(zeilen); E.to_csv("nacht/r642_raster.csv.gz", index=False)
    E["dev_ok"] = (E.E_PF >= 1.2) & (E.E_N >= 100) & (E.E_PFstress > 1)
    E["voll"] = E.dev_ok & (E.T_PF >= 1.15) & (E.T_N >= 100) & (E.T_PFstress > 1) & (E.Jahre_plus >= 4)
    for mu, nm in ((False, "ECHT"), (True, "MUENZE")):
        X = E[E.muenze == mu]; D = X[X.dev_ok]
        print(f"\n{nm}: {len(X)} Varianten | Entwicklung bestanden {len(D)} ({100 * len(D) / len(X):.1f} %) | davon Test-PF Median {D.T_PF.median():.2f}, "
              f"Test-PF >= 1,15: {(D.T_PF >= 1.15).sum()} | VOLL bestanden: {X.voll.sum()} ({100 * X.voll.mean():.2f} %)", flush=True)
    R_ = E[~E.muenze]; mz = E[E.muenze]
    print("\nEntwicklung bestanden je Zeitebene (echt / Muenze %):", {tf: f"{100 * R_[R_.TF == tf].dev_ok.mean():.1f} / {100 * mz[mz.TF == tf].dev_ok.mean():.1f}" for tf in ("5m", "15m", "1h", "4h")})
    print("Entwicklung bestanden je Ausstieg (echt / Muenze %):", {x: f"{100 * R_[R_.Ausstieg == x].dev_ok.mean():.1f} / {100 * mz[mz.Ausstieg == x].dev_ok.mean():.1f}" for x in R_.Ausstieg.unique()})
    top = R_[R_.E_N >= 100].sort_values("E_PF", ascending=False).head(10)
    print("\nTop 10 der Entwicklung (nach PF, N >= 100) - Test nur zur Information:")
    print(top[["TF", "Signal", "Filter", "Ausstieg", "E_N", "E_PF", "E_usd", "T_N", "T_PF", "T_usd", "Jahre_plus"]].to_string(index=False))
    rows = np.concatenate([TR[tuple(r[["TF", "Signal", "Filter", "Ausstieg"]])][0] for _, r in top.iterrows()]); pnl = np.concatenate([TR[tuple(r[["TF", "Signal", "Filter", "Ausstieg"]])][1] for _, r in top.iterrows()])
    pk = bewerte(rows, pnl); print(f"\nTOP-10-PAKET: Entwicklung PF {pk['E_PF']} ({pk['E_usd']:+,} $), TEST PF {pk['T_PF']} ({pk['T_usd']:+,} $), Jahre plus {pk['Jahre_plus']}/6")
    V = R_[R_.voll]; print(f"\nVOLL bestanden (echt): {len(V)}"); print(V[["TF", "Signal", "Filter", "Ausstieg", "E_N", "E_PF", "T_N", "T_PF", "E_usd", "T_usd", "Jahre_plus"]].head(40).to_string(index=False))
    erw = mz.voll.mean() * len(R_); print(f"Muenze voll bestanden: {mz.voll.sum()} von {len(mz)} -> erwartete Zufallstreffer bei {len(R_)} echten Varianten: {erw:.1f}")
    # gemeinsam mit r641
    E1 = pd.read_csv("nacht/r641_raster.csv"); E1["dev_ok"] = (E1.E_PF >= 1.2) & (E1.E_N >= 100) & (E1.E_PFstress > 1)
    E1["voll"] = E1.dev_ok & (E1.T_PF >= 1.15) & (E1.T_N >= 100) & (E1.T_PFstress > 1) & (E1.Jahre_plus >= 4)
    A = pd.concat([E1, E], ignore_index=True); Ar, Am = A[~A.muenze], A[A.muenze]
    print(f"\nr641 + r642 GEMEINSAM: echt {len(Ar)} Varianten, voll bestanden {Ar.voll.sum()} | Muenze {len(Am)}, voll {Am.voll.sum()} -> Erwartung {Am.voll.mean() * len(Ar):.1f}")
    urteil = (len(V) > max(3, 2 * erw)) or (pk["T_PF"] >= 1.15)
    print(f"\nURTEIL: {'Gold-Baustein gefunden' if urteil else 'kein Gold-Baustein (nicht besser als Zufall)'}")
