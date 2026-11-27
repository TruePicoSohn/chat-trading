# r662: Vorab nacht/r662_vorab.json. Gold mit KORRIGIERTEN Zeiten: A GNF-Uhrzeiten-Raster (1.920 + Placebo), B ORB mit Nachtfilter, C Sitzungsdrift. NUR TICKS.
import sys, io, contextlib, warnings; warnings.filterwarnings("ignore"); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd, numba
with contextlib.redirect_stdout(io.StringIO()): exec(open("nacht/gold_lader_korr.py").read())
s50 = open("nacht/r650_nacht_ny_pruefung.py").read(); exec(s50[s50.index("pf_ = lambda"):s50.rindex('if __name__ == "__main__":')])
KOST = 0.42

if __name__ == "__main__":
    pd.set_option("display.width", 260); pd.set_option("display.max_columns", 30); pd.set_option("display.max_rows", 200)
    START = {"18:00": None, "19:00": 19 * 3600, "20:00": 20 * 3600, "22:00": 22 * 3600, "00:00": 0}
    EIN = {"07:00": 25200, "07:20": 26400, "07:40": 27600, "08:00": 28800, "08:20": 30000, "08:40": 31200, "09:00": 32400, "09:30": 34200}
    AUS = {"12:00": 43200, "14:00": 50400, "15:25": 55500, "16:25": 59100}
    zeiten = sorted({v for v in list(START.values()) + list(EIN.values()) + list(AUS.values()) if v is not None} | {30900, 31800}, key=lambda s: (s - 64800) % 86400) + [60900]
    T = tagestabelle(ds, de, DAYR, TSR, MO, MH, ML, MC, zeiten); T = T[WT_TAG[T.d.values] < 5].reset_index(drop=True)
    jahr = JAHR_TAG[T.d.values]; atrv = T.ATRv.values; a = T.a.values; nT = len(T); rng = np.random.default_rng(662)
    print(f"Handelstage {nT}; Sitzungsbeginn-Probe: Anteil Tage mit erster Kerze 18:00-18:05 NY {np.mean(((TSR[a]) < 300)):.2f}", flush=True)
    # ---------------- A ----------------
    LS = {}
    for en, es in EIN.items():
        for xn, xs in AUS.items():
            e = T[f"k{es}"].values.astype(np.int64); x = T[f"k{xs}"].values.astype(np.int64); ok = (e > a) & (x > e) & np.isfinite(atrv); i = np.flatnonzero(ok)
            for stn, m in (("kein", 0.0), ("0,5 ATR", 0.5), ("1 ATR", 1.0)):
                sa = np.nan_to_num(atrv) * m; L = np.full(nT, np.nan); S = np.full(nT, np.nan)
                L[i] = handel(e[i], x[i], np.ones(len(i), np.int64), sa[i], MO, MH, ML) - KOST; S[i] = handel(e[i], x[i], -np.ones(len(i), np.int64), sa[i], MO, MH, ML) - KOST
                LS[(en, xn, stn)] = (L, S, ok)
    z = []
    for sn, ss in START.items():
        k0 = a if ss is None else T[f"k{ss}"].values
        for en, es in EIN.items():
            ke = T[f"k{es}"].values; r = np.where((k0 >= a) & (ke > k0), MC[np.maximum(ke - 1, 0)] - MO[np.maximum(k0, 0)], np.nan)
            for xn in AUS:
                for stn in ("kein", "0,5 ATR", "1 ATR"):
                    L, S, ok = LS[(en, xn, stn)]
                    for k in (0.25, 0.5, 0.75, 1.0):
                        sel = ok & np.isfinite(r) & (np.abs(r) > k * atrv); sd = np.sign(r[sel]); net = np.where(sd > 0, L[sel], S[sel]); bl = blk(jahr[sel], net)
                        plc = [pf_(np.where(rng.random(sel.sum()) < 0.5, L[sel], S[sel])) for _ in range(100)]; p95 = float(np.quantile(plc, 0.95))
                        z.append(dict(Start=sn, Ein=en, Aus=xn, Stop=stn, k=k, N=int(sel.sum()), PF=round(pf_(net), 3), Bl_pos=sum(b > 0 for b in bl), Bl=[round(10 * b) for b in bl],
                                      P95=round(p95, 3), usd_01lot=round(10 * net.sum()), robust=bool(pf_(net) >= 1.15 and sum(b > 0 for b in bl) >= 4 and pf_(net) > p95)))
    A = pd.DataFrame(z); A.to_csv("nacht/r662_gnf_raster.csv", index=False)
    print(f"\nA GNF-Raster korrigiert: {len(A)} Varianten, robust {A.robust.sum()} ({100 * A.robust.mean():.1f} %)")
    for dim in ("Start", "Ein", "Aus", "Stop", "k"):
        G = A.groupby(dim, sort=False).agg(robust_pct=("robust", lambda s: round(100 * s.mean(), 1)), PF_med=("PF", "median"), N_med=("N", "median"))
        print(f"  je {dim}: " + " | ".join(f"{i}: {r.robust_pct} % (PF {r.PF_med:.2f})" for i, r in G.iterrows()))
    print("\n  Robust-Anteil Einstieg x Nachtbeginn (%):"); print((100 * A.pivot_table(index="Ein", columns="Start", values="robust", aggfunc="mean")).round(0).reindex(list(EIN)).to_string())
    print("\n  Robust-Anteil Einstieg x Ausstieg (%):"); print((100 * A.pivot_table(index="Ein", columns="Aus", values="robust", aggfunc="mean")).round(0).reindex(list(EIN)).to_string())
    alt = A[(A.Start == "20:00") & (A.Ein == "08:20") & (A.Aus == "16:25") & (A.Stop == "0,5 ATR") & (A.k == 0.5)]
    print("\n  bisherige Bot-Regel:"); print(alt.to_string(index=False))
    print("\n  beste 30 nach PF (nur robuste):"); print(A[A.robust].sort_values("PF", ascending=False).head(30).to_string(index=False), flush=True)
    # ---------------- B ----------------
    k20, k0820, k12, k1625 = T.k72000.values, T.k30000.values, T.k43200.values, T.k59100.values
    ok0 = (k20 >= a) & (k0820 > k20) & (k12 > k0820) & (k1625 > k12) & np.isfinite(atrv); rB = np.where(ok0, MC[np.maximum(k0820 - 1, 0)] - MO[np.maximum(k20, 0)], 0.0); zb = []
    for spn, kend in (("08:20-08:35", T.k30900.values), ("08:20-08:50", T.k31800.values)):
        rows = []
        for i in np.flatnonzero(ok0 & (kend > k0820) & (k12 > kend)):
            q0, q1, qx, qz = int(k0820[i]), int(kend[i]), int(k12[i]), int(k1625[i]); orh, orl = float(MH[q0:q1].max()), float(ML[q0:q1].min())
            up = np.flatnonzero(MH[q1:qx] > orh); dn = np.flatnonzero(ML[q1:qx] < orl); iu = up[0] if len(up) else 10**9; idn = dn[0] if len(dn) else 10**9
            if iu == idn: continue
            if iu < idn: rr = q1 + iu; sd = 1; ein = max(orh, float(MO[rr]))
            else: rr = q1 + idn; sd = -1; ein = min(orl, float(MO[rr]))
            for stn in ("Gegenseite", "Mitte"):
                st = (orl if sd > 0 else orh) if stn == "Gegenseite" else (orh + orl) / 2; ris = abs(ein - st)
                if ris <= 0: continue
                seg = ML[rr + 1:qz] if sd > 0 else MH[rr + 1:qz]; hs = np.flatnonzero(seg <= st) if sd > 0 else np.flatnonzero(seg >= st)
                aus = (min(st, float(MO[rr + 1 + hs[0]])) if sd > 0 else max(st, float(MO[rr + 1 + hs[0]]))) if len(hs) else float(MO[qz])
                net = sd * (aus - ein) - KOST; rows.append((i, stn, sd, net, net / (ris + KOST)))
        Rw = pd.DataFrame(rows, columns=["i", "stop", "sd", "net", "R"])
        for kk in (0.0, 0.25, 0.5, 0.75):
            for stn in ("Gegenseite", "Mitte"):
                X = Rw[Rw.stop == stn]; q = np.abs(rB[X.i.values]) > kk * atrv[X.i.values]
                for rich, m in (("mit Nacht", (np.sign(rB[X.i.values]) == X.sd.values) & q), ("GEGEN Nacht", (np.sign(rB[X.i.values]) == -X.sd.values) & q)):
                    Y = X[m]; bl = blk(jahr[Y.i.values], Y.net.values)
                    zb.append(dict(Spanne=spn, k=kk, Stop=stn, Richtung=rich, N=len(Y), PF=round(pf_(Y.net.values), 3), Bl_pos=sum(b > 0 for b in bl), R_Trade=round(Y.R.mean(), 3),
                                   R_Jahr=round(Y.R.sum() / 17.7, 1), robust=bool(pf_(Y.net.values) >= 1.2 and sum(b > 0 for b in bl) >= 4)))
    B = pd.DataFrame(zb); B.to_csv("nacht/r662_orb.csv", index=False); print("\nB ORB mit Nachtfilter (korrigiert):"); print(B.to_string(index=False))
    # ---------------- C ----------------
    print("\nC Sitzungsdrift korrigiert (Mitte, Summe $/oz je Block):")
    zs = {}
    for nm, s0, s1 in (("Asien 18-02", None, 7200), ("London 02-08", 7200, 28800), ("NY 08-12", 28800, 43200), ("NY 12-16:55", 43200, 60900)):
        e = a if s0 is None else T[f"k{s0}"].values; x = T[f"k{s1}"].values if s1 != 60900 else T.k60900.values
        ok = (e >= a) & (x > e); mv = np.where(ok, MO[np.maximum(x, 0)] - MO[np.maximum(e, 0)], 0.0)
        b = blk(jahr, mv); print(f"  {nm}: {[round(v) for v in b]}  Vorzeichen gleich in {max(sum(v > 0 for v in b), sum(v < 0 for v in b))}/5")
