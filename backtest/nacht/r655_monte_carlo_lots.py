# r655: Vorab nacht/r655_vorab.json. Monte-Carlo mit Lots (XAUUSD-CFD 100 oz/Lot, MGC 10 oz) fuer GNF / GNF-ORB, auf heutige Schwankung skaliert. NUR TICKS.
import sys, io, contextlib, warnings; warnings.filterwarnings("ignore"); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd
s = open("nacht/r650_nacht_ny_pruefung.py").read().rsplit('if __name__ == "__main__":', 1)[0]
with contextlib.redirect_stdout(io.StringIO()): exec(s)
SCHLUPF = 0.20; NP = 10000

def gnf(T, m):
    a, k20, e, x, atrv = T.a.values, T.k72000.values, T.k30000.values, T.k59100.values, T.ATRv.values
    ok = (k20 >= a) & (e > k20) & (x > e) & np.isfinite(atrv); r = np.where(ok, MC[np.maximum(e - 1, 0)] - MO[np.maximum(k20, 0)], 0.0)
    i = np.flatnonzero(ok & (np.abs(r) > 0.5 * atrv)); sd = np.sign(r[i]).astype(np.int64)
    g = handel(e[i].astype(np.int64), x[i].astype(np.int64), sd, m * atrv[i], MO, MH, ML)
    return pd.DataFrame({"zeile": i, "brutto": g, "risiko": m * atrv[i], "spread": (AO[e[i]] - BO[e[i]]).astype(np.float64), "atr": atrv[i]})

def orb(T, kend_col, stopart):
    atrv = T.ATRv.values; a = T.a.values; k20, k0820, kend, k12, kz = T.k72000.values, T.k30000.values, T[kend_col].values, T.k43200.values, T.k59100.values
    ok = (k20 >= a) & (k0820 > k20) & (kend > k0820) & (k12 > kend) & (kz > k12) & np.isfinite(atrv)
    r = np.where(ok, MC[np.maximum(k0820 - 1, 0)] - MO[np.maximum(k20, 0)], 0.0); out = []
    for i in np.flatnonzero(ok & (np.abs(r) > 0.5 * atrv)):
        k0, k1, kx, kzz = int(k0820[i]), int(kend[i]), int(k12[i]), int(kz[i]); orh, orl = float(MH[k0:k1].max()), float(ML[k0:k1].min()); sd = 1 if r[i] > 0 else -1
        hit = np.flatnonzero(MH[k1:kx] > orh) if sd > 0 else np.flatnonzero(ML[k1:kx] < orl)
        if not len(hit): continue
        rr = k1 + hit[0]; ein = max(orh, float(MO[rr])) if sd > 0 else min(orl, float(MO[rr]))
        st = (orh + orl) / 2 if stopart == "Mitte" else (orl if sd > 0 else orh); risiko = abs(ein - st)
        if risiko <= 0: continue
        seg = ML[rr + 1:kzz] if sd > 0 else MH[rr + 1:kzz]; hs = np.flatnonzero(seg <= st) if sd > 0 else np.flatnonzero(seg >= st)
        aus = (min(st, float(MO[rr + 1 + hs[0]])) if sd > 0 else max(st, float(MO[rr + 1 + hs[0]]))) if len(hs) else float(MO[kzz])
        out.append((i, sd * (aus - ein), risiko, float(AO[rr] - BO[rr]), atrv[i]))
    return pd.DataFrame(out, columns=["zeile", "brutto", "risiko", "spread", "atr"])

def maxdd(eq):
    return (np.maximum.accumulate(np.concatenate([np.zeros((eq.shape[0], 1)), eq], axis=1), axis=1)[:, 1:] - eq).max(axis=1)

def serie(v):
    best = cur = 0
    for x in v: cur = cur + 1 if x < 0 else 0; best = max(best, cur)
    return best

if __name__ == "__main__":
    pd.set_option("display.width", 260); pd.set_option("display.max_columns", 30)
    T = tagestabelle(ds, de, DAYR, TSR, MO, MH, ML, MC, [20 * 3600, 30000, 30900, 31800, 43200, 59100, 60900]); T = T[WT_TAG[T.d.values] < 5].reset_index(drop=True)
    jahr = JAHR_TAG[T.d.values]; ATR_HEUTE = float(T.ATRv.values[-1]); PREIS = float(MC[-1]); nT = len(T)
    STRAT = {"GNF Stop 1 ATR": gnf(T, 1.0), "GNF Stop 0,5 ATR": gnf(T, 0.5), "ORB 08:35 / Mitte": orb(T, "k30900", "Mitte"), "ORB 08:35 / Gegenseite": orb(T, "k30900", "Gegenseite"),
             "ORB 08:50 / Mitte": orb(T, "k31800", "Mitte"), "ORB 08:50 / Gegenseite": orb(T, "k31800", "Gegenseite")}
    sp26 = np.median(np.concatenate([X.spread.values[jahr[X.zeile.values] == 2026] for X in STRAT.values()]))
    KOST = {"CFD": sp26 + SCHLUPF, "MGC": 0.22 + SCHLUPF}
    print(f"Heute: Gold {PREIS:,.0f} $, Tages-ATR20 {ATR_HEUTE:.1f} $/oz | Kosten je Runde: CFD {KOST['CFD']:.2f} $/oz (Median-Spread 2026 {sp26:.2f} + Schlupf {SCHLUPF}), MGC {KOST['MGC']:.2f} $/oz", flush=True)
    rng = np.random.default_rng(655)
    def pfade(n):
        starts = rng.integers(0, nT - 20, size=(NP, n // 20 + 1)); return (starts[:, :, None] + np.arange(20)[None, None, :]).reshape(NP, -1)[:, :n]
    P12, P36 = pfade(252), pfade(756)
    z1, z2, z3, z4 = [], [], [], []
    for sn, X in STRAT.items():
        for kn, kost in KOST.items():
            pnl_oz = X.brutto.values / X.atr.values * ATR_HEUTE - kost; stop_oz = X.risiko.values / X.atr.values * ATR_HEUTE; Rm = pnl_oz / (stop_oz + kost)
            tag_pnl = np.zeros(nT); tag_pnl[X.zeile.values] = pnl_oz; tag_R = np.zeros(nT); tag_R[X.zeile.values] = Rm; tag_stop = np.zeros(nT); tag_stop[X.zeile.values] = stop_oz
            z1.append(dict(Strategie=sn, Kosten=kn, Trades_Jahr=round(len(X) / 17.7), Treffer_pct=round(100 * (pnl_oz > 0).mean()), PF=round(pf_(pnl_oz), 2),
                           Gewinn_je_Trade_01Lot=round(10 * pnl_oz.mean(), 1), Stop_heute_oz=round(float(np.median(stop_oz)), 1), Risiko_je_Trade_01Lot=round(10 * float(np.median(stop_oz + kost)), 0),
                           R_je_Trade=round(Rm.mean(), 3), laengste_Verlustserie=serie(pnl_oz)))
            # feste Lots: pro 0,1 Lot (10 oz) rechnen, linear skalierbar
            for hn, P in (("12 Mon", P12), ("36 Mon", P36)):
                eq = np.cumsum(tag_pnl[P] * 10, axis=1); fin = eq[:, -1]; dd = maxdd(eq)
                z2.append(dict(Strategie=sn, Kosten=kn, Horizont=hn, Median=round(np.median(fin)), P5=round(np.quantile(fin, 0.05)), P95=round(np.quantile(fin, 0.95)),
                               P_Gewinn_pct=round(100 * (fin > 0).mean()), DD_Median=round(np.median(dd)), DD_95=round(np.quantile(dd, 0.95))))
                if hn == "12 Mon" and kn == "CFD":
                    d95 = np.quantile(dd, 0.95)
                    for konto in (10000, 25000, 50000, 100000):
                        z4.append(dict(Strategie=sn, Konto=konto, Lots_DD95_max10pct=np.floor(0.10 * konto / d95 * 0.1 * 100) / 100, Lots_DD95_max20pct=np.floor(0.20 * konto / d95 * 0.1 * 100) / 100))
            # Risiko-%: Zinseszins, Lots auf 0,01 abgerundet, mind. 0,01
            if kn == "CFD":
                for konto in (10000, 100000):
                    for rp in (0.005, 0.01, 0.02):
                        eqv = np.full(NP, float(konto)); peak = eqv.copy(); dd = np.zeros(NP)
                        for c in range(252):
                            idx = P12[:, c]; has = tag_stop[idx] > 0
                            lots = np.maximum(0.01, np.floor(eqv * rp / ((tag_stop[idx] + kost) * 100) * 100) / 100)
                            eqv = eqv + np.where(has, lots * 100 * tag_pnl[idx], 0.0); peak = np.maximum(peak, eqv); dd = np.maximum(dd, (peak - eqv) / peak)
                        ret = eqv / konto - 1
                        z3.append(dict(Strategie=sn, Konto=konto, Risiko_pct=100 * rp, Rendite_Median_pct=round(100 * np.median(ret), 1), Rendite_P5_pct=round(100 * np.quantile(ret, 0.05), 1),
                                       Rendite_P95_pct=round(100 * np.quantile(ret, 0.95), 1), P_Gewinn_pct=round(100 * (ret > 0).mean()), DD_Median_pct=round(100 * np.median(dd), 1),
                                       DD_95_pct=round(100 * np.quantile(dd, 0.95), 1), P_DD20_pct=round(100 * (dd >= 0.2).mean()), P_DD30_pct=round(100 * (dd >= 0.3).mean())))
        print(f"{sn} fertig", flush=True)
    A, B, C, D = (pd.DataFrame(x) for x in (z1, z2, z3, z4))
    for nm, X in (("kennzahlen", A), ("feste_lots", B), ("risiko_prozent", C), ("lot_empfehlung", D)): X.to_csv(f"nacht/r655_{nm}.csv", index=False)
    print("\n1) KENNZAHLEN je Trade, auf heute skaliert ($ je 0,1 Lot = 10 oz = 1 MGC):"); print(A.to_string(index=False))
    print("\n2) FESTE LOTS - Monte-Carlo, $ je 0,1 Lot (fuer 0,01 Lot /10, 0,5 Lot x5, 1,0 Lot x10):"); print(B.to_string(index=False))
    print("\n3) RISIKO-% vom Konto (CFD, 12 Monate, Zinseszins):"); print(C.to_string(index=False))
    print("\n4) LOT-EMPFEHLUNG (CFD, 12 Monate): groesste Lots, bei denen der 95-%-Rueckgang <= 10 % bzw. 20 % des Kontos bleibt:"); print(D.to_string(index=False))
