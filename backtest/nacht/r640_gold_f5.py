# r640: Fassung-5-Logik auf Gold XAUUSD (Vorab: nacht/r640_vorab.json). NUR TICKS: 5-s-Raster aus allen HistData-Ticks (Bid/Ask) 2021-01..2026-11.
import sys, io, contextlib, warnings; warnings.filterwarnings("ignore"); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd
g = {"__name__": "modul"}
with contextlib.redirect_stdout(io.StringIO()): exec(open("nacht/r634_gold_hypothesen.py").read().rsplit('if __name__ == "__main__":', 1)[0], g)
for k in ("t", "BO", "BH", "BL", "BC", "AO", "AH", "AL", "AC", "MID", "TS", "st", "en", "WT", "JAHR", "OZ", "idx_ab", "hh"): globals()[k] = g[k]
SITZ = {"G1 New York": dict(s0=(9, 30), ein=(9, 45), b_bis=(12, 0), aus=(15, 55), s1=(16, 0)),
        "G2 COMEX": dict(s0=(8, 20), ein=(8, 35), b_bis=(11, 0), aus=(13, 25), s1=(13, 30)),
        "G3 London": dict(s0=(3, 0), ein=(3, 15), b_bis=(6, 0), aus=(11, 30), s1=(11, 30))}

def ausgang(j0, side, e, stop, tp, ende, b):
    j1 = ende if ende is not None else b
    if j0 >= j1: x = (BO[j1] if side == 1 else AO[j1]) if j1 < b else (BC[b - 1] if side == 1 else AC[b - 1]); return side * (x - e), j1
    if side == 1: sh = BL[j0:j1] <= stop; th = BH[j0:j1] >= tp
    else: sh = AH[j0:j1] >= stop; th = AL[j0:j1] <= tp
    ks = np.argmax(sh) if sh.any() else 10**9; kt = np.argmax(th) if th.any() else 10**9
    if ks <= kt and ks < 10**9:
        j = j0 + ks; o = BO[j] if side == 1 else AO[j]; x = o if ((side == 1 and o <= stop) or (side == -1 and o >= stop)) else stop; return side * (x - e), j
    if kt < 10**9: return side * (tp - e), j0 + kt
    x = (BO[j1] if side == 1 else AO[j1]) if j1 < b else (BC[b - 1] if side == 1 else AC[b - 1]); return side * (x - e), j1

def lauf(S):
    s0, ein, bb, aus, s1 = (hh(*S[k]) for k in ("s0", "ein", "b_bis", "aus", "s1")); n = len(st)
    sp = np.full(n, np.nan); shi = np.full(n, np.nan); slo = np.full(n, np.nan)
    for i, (a, b) in enumerate(zip(st, en)):
        k0, k1 = idx_ab(a, b, s0), idx_ab(a, b, s1)
        if k0 is None: continue
        k1 = k1 if k1 is not None else b
        if k1 - k0 > 100: shi[i] = MID[k0:k1].max(); slo[i] = MID[k0:k1].min(); sp[i] = shi[i] - slo[i]
    z = []; letzte = []
    for i, (a, b) in enumerate(zip(st, en)):
        ok_tage = [j for j in letzte[-14:]]
        atr = np.mean(sp[ok_tage]) if len(ok_tage) == 14 else np.nan; vor = ok_tage[-1] if ok_tage else None
        if np.isfinite(sp[i]): letzte.append(i)
        if WT[i] >= 5 or not np.isfinite(atr) or vor is None or not np.isfinite(sp[i]): continue
        k0, ke, kb, kx = idx_ab(a, b, s0), idx_ab(a, b, ein), idx_ab(a, b, bb), idx_ab(a, b, aus)
        if None in (k0, ke, kb, kx) or ke - k0 < 20: continue
        frei = k0
        # A: Eroeffnungsimpuls
        mv = MID[ke - 1] - MID[k0]
        if abs(mv) > 0.15 * atr:
            d = int(np.sign(mv)); sig = MID[ke - 1]; R = 0.25 * atr; e = AO[ke] if d == 1 else BO[ke]
            pnl, jx = ausgang(ke, d, e, sig - d * R, sig + d * 2 * R, kx, b); z.append(dict(tag=i, bot="A", side=d, usd_oz=pnl, e=e, stop=sig - d * R, j=ke)); frei = jx + 1
        # B: Vortages-Sitzungsausbruch per Stop-Order (eine Position: erst nach A-Ausstieg)
        up, dn = shi[vor] + 0.01, slo[vor] - 0.01; vorher = MID[k0 - 1]
        aktiv_up, aktiv_dn = vorher < up, vorher > dn; R = 0.3 * atr; n_b = 0
        j = max(frei, k0)
        while j < kb and (aktiv_up or aktiv_dn) and n_b < 2:
            seg_u = (AH[j:kb] >= up) if aktiv_up else np.zeros(kb - j, bool); seg_d = (BL[j:kb] <= dn) if aktiv_dn else np.zeros(kb - j, bool)
            ku = np.argmax(seg_u) if seg_u.any() else 10**9; kd = np.argmax(seg_d) if seg_d.any() else 10**9
            if ku == 10**9 and kd == 10**9: break
            if ku < kd or (ku == kd and abs(up - AO[j + ku]) <= abs(BO[j + kd] - dn)): jj = j + ku; d = 1; e = max(AO[jj], up); lv = up; aktiv_up = False
            else: jj = j + kd; d = -1; e = min(BO[jj], dn); lv = dn; aktiv_dn = False
            pnl, jx = ausgang(jj + 1, d, e, lv - d * R, lv + d * 2 * R, kx, b); z.append(dict(tag=i, bot="B", side=d, usd_oz=pnl, e=e, stop=lv - d * R, j=jj)); n_b += 1; j = jx + 1
    return pd.DataFrame(z)

def kennz(X, j0, j1, stress=0.0):
    X = X[(JAHR[X.tag] >= j0) & (JAHR[X.tag] <= j1)]; usd = (X.usd_oz.to_numpy() - stress) * OZ
    if len(X) < 5: return dict(N=len(X), PF=np.nan, usd=0, Sharpe=np.nan)
    alle = np.flatnonzero((JAHR >= j0) & (JAHR <= j1) & (WT < 5)); y = pd.Series(usd).groupby(X.tag.to_numpy()).sum().reindex(alle, fill_value=0.0)
    return dict(N=len(X), PF=round(usd[usd > 0].sum() / max(-usd[usd < 0].sum(), 1e-9), 2), usd=round(usd.sum()), Sharpe=round(y.mean() / y.std() * np.sqrt(252), 2))

if __name__ == "__main__":
    pd.set_option("display.width", 250); R = []
    for nm, S in SITZ.items():
        X = lauf(S); X.to_csv(f"nacht/r640_trades_{nm.split()[0]}.csv", index=False)
        E, T = kennz(X, 2021, 2023), kennz(X, 2024, 2026); Es, Ts = kennz(X, 2021, 2023, 0.2), kennz(X, 2024, 2026, 0.2)
        jahre = {j: kennz(X, j, j)["usd"] for j in range(2021, 2027)}; plus = sum(v > 0 for v in jahre.values())
        best = E["PF"] >= 1.15 and T["PF"] >= 1.15 and plus >= 4 and E["N"] >= 100 and T["N"] >= 100 and Es["PF"] > 1 and Ts["PF"] > 1
        A_, B_ = X[X.bot == "A"], X[X.bot == "B"]
        print(f"\n{nm}: Trades {len(X)} (A {len(A_)}, B {len(B_)})\n  Entwicklung 21-23: {E} | Stress PF {Es['PF']}\n  Test 24-26:        {T} | Stress PF {Ts['PF']}\n"
              f"  Jahre $ (10 oz): {jahre} -> {plus}/6\n  nur A: {kennz(A_, 2021, 2023)['PF']} / {kennz(A_, 2024, 2026)['PF']} | nur B: {kennz(B_, 2021, 2023)['PF']} / {kennz(B_, 2024, 2026)['PF']}\n"
              f"  URTEIL: {'BESTANDEN' if best else 'nicht bestanden'}", flush=True)
        R.append(dict(Sitzung=nm, E_PF=E["PF"], T_PF=T["PF"], E_usd=E["usd"], T_usd=T["usd"], E_Sharpe=E["Sharpe"], T_Sharpe=T["Sharpe"], Jahre_plus=plus, bestanden=best))
    # Info: MGC-artige Kosten (Mitte +/- 0,05 $, Kommission 0,12 $/Unze je Runde)
    for b_, a_ in (("BO", "AO"), ("BH", "AH"), ("BL", "AL"), ("BC", "AC")):
        m = (g[b_] + g[a_]) / 2; g[b_][:] = m - 0.05; g[a_][:] = m + 0.05
    print("\nNur Information - MGC-artige Kosten (Spread 0,10 $ + Kommission 0,12 $/Unze):")
    for nm, S in SITZ.items():
        X = lauf(S); X["usd_oz"] -= 0.12; print(f"  {nm}: PF {kennz(X, 2021, 2023)['PF']} / {kennz(X, 2024, 2026)['PF']}, $ {kennz(X, 2021, 2023)['usd']} / {kennz(X, 2024, 2026)['usd']}, "
                                                f"Jahre plus {sum(kennz(X, j, j)['usd'] > 0 for j in range(2021, 2027))}/6", flush=True)
    print("\n" + pd.DataFrame(R).to_string(index=False)); pd.DataFrame(R).to_csv("nacht/r640_gold_f5.csv", index=False)
