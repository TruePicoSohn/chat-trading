# r650: Vorab nacht/r650_vorab.json (Commit 1a2f6e8). Pruefung r649-B "Nachtbewegung setzt sich in NY fort". NUR TICKS.
# A Einstellungs-Umfeld Gold (288 + Placebo), B Beta-Check der r649-Regel, C Uebertragung auf MNQ-Ticks 2024-11..2026-11.
import sys, io, contextlib, warnings; warnings.filterwarnings("ignore"); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd, numba
src = open("nacht/r646_gold_breit.py").read().rsplit('if __name__ == "__main__":', 1)[0]
with contextlib.redirect_stdout(io.StringIO()): exec(src)
pf_ = lambda x: x[x > 0].sum() / max(-x[x < 0].sum(), 1e-9) if len(x) else np.nan
tsr_ = lambda sek: (sek - 18 * 3600) % 86400
blk = lambda jahr, x: [float(x[(jahr >= j0) & (jahr <= j1)].sum()) for _, j0, j1 in BLOECKE]

@numba.njit
def handel(e, x, sd, stopabst, MO_, MH_, ML_):
    """Einstieg MO[e], Ausstieg MO[x] oder Stop (Mitte, ab e+1; bei Luecke zur Eroeffnung). Rueckgabe $/oz brutto."""
    out = np.empty(len(e))
    for i in range(len(e)):
        ein = MO_[e[i]]; aus = MO_[x[i]]
        if stopabst[i] > 0:
            st = ein - sd[i] * stopabst[i]
            for r in range(e[i] + 1, x[i]):
                if sd[i] > 0 and ML_[r] <= st: aus = min(st, MO_[r]); break
                if sd[i] < 0 and MH_[r] >= st: aus = max(st, MO_[r]); break
        out[i] = sd[i] * (aus - ein)
    return out

def tagestabelle(ds_, de_, DAYR_, TSR_, MO_, MH_, ML_, MC_, zeiten):
    Z = []
    for a_, b_ in zip(ds_, de_):
        row = [int(DAYR_[a_]), a_, b_]
        for s in zeiten: k = a_ + np.searchsorted(TSR_[a_:b_], tsr_(s)); row.append(k if k < b_ else -1)
        Z.append(row)
    T = pd.DataFrame(Z, columns=["d", "a", "b"] + [f"k{s}" for s in zeiten]); kf = f"k{zeiten[-1]}"
    T = T[T[kf] > T.a].reset_index(drop=True)
    T["H"] = [float(MH_[a:k].max()) for a, k in zip(T.a, T[kf])]; T["L"] = [float(ML_[a:k].min()) for a, k in zip(T.a, T[kf])]; T["C"] = MC_[T[kf].values - 1]
    T["ATRv"] = pd.Series(atr(T.H.values, T.L.values, T.C.values, 20)).shift(1).to_numpy(); return T

if __name__ == "__main__":
    pd.set_option("display.width", 250); pd.set_option("display.max_columns", 30)
    START = {"18:00": None, "20:00": 20 * 3600, "00:00": 0}; EIN = {"08:20": 30000, "09:00": 32400, "09:30": 34200, "10:00": 36000}; AUS = {"12:00": 43200, "14:00": 50400, "16:25": 59100}
    zeiten = [20 * 3600, 0, 30000, 32400, 34200, 36000, 43200, 50400, 59100, 60900]
    T = tagestabelle(ds, de, DAYR, TSR, MO, MH, ML, MC, zeiten); T = T[WT_TAG[T.d.values] < 5].reset_index(drop=True)
    T["jahr"] = JAHR_TAG[T.d.values]; jahr = T.jahr.values; atrv = T.ATRv.values; nT = len(T); rng = np.random.default_rng(650)
    print(f"Handelstage {nT}", flush=True)
    # vorberechnen: Long-/Short-Ergebnis je (Einstieg, Ausstieg, Stop) fuer alle Tage
    LS = {}
    for en, es in EIN.items():
        for xn, xs in AUS.items():
            e = T[f"k{es}"].values.astype(np.int64); x = T[f"k{xs}"].values.astype(np.int64); ok = (e > T.a.values) & (x > e) & np.isfinite(atrv)
            for stn in ("kein Stop", "Stop 1 ATR"):
                sa = np.where(stn == "Stop 1 ATR", np.nan_to_num(atrv), 0.0)
                L = np.full(nT, np.nan); S = np.full(nT, np.nan); i = np.flatnonzero(ok)
                L[i] = handel(e[i], x[i], np.ones(len(i), np.int64), sa[i], MO, MH, ML) - 0.22; S[i] = handel(e[i], x[i], -np.ones(len(i), np.int64), sa[i], MO, MH, ML) - 0.22
                LS[(en, xn, stn)] = (L, S, ok)
    print("vorberechnet", flush=True)
    za = []
    for sn, ss in START.items():
        k0 = T.a.values if ss is None else T[f"k{ss}"].values
        for en, es in EIN.items():
            ke = T[f"k{es}"].values; r = np.where((k0 >= T.a.values) & (ke > k0), MC[np.maximum(ke - 1, 0)] - MO[np.maximum(k0, 0)], np.nan)
            for xn in AUS:
                for stn in ("kein Stop", "Stop 1 ATR"):
                    L, S, ok = LS[(en, xn, stn)]
                    for k in (0.25, 0.5, 0.75, 1.0):
                        sel = ok & np.isfinite(r) & (np.abs(r) > k * atrv); sd = np.sign(r[sel]); net = np.where(sd > 0, L[sel], S[sel]); bl = blk(jahr[sel], net)
                        plc = [pf_(np.where(rng.random(sel.sum()) < 0.5, L[sel], S[sel])) for _ in range(100)]; p95 = float(np.quantile(plc, 0.95))
                        za.append(dict(Start=sn, Ein=en, Aus=xn, Stop=stn, k=k, N=int(sel.sum()), PF=round(pf_(net), 3), Bl_pos=sum(b > 0 for b in bl), Bloecke=[round(b) for b in bl],
                                       Placebo95=round(p95, 3), robust=bool(pf_(net) >= 1.15 and sum(b > 0 for b in bl) >= 4 and pf_(net) > p95),
                                       PF_long=round(pf_(L[sel][sd > 0]), 3), PF_short=round(pf_(S[sel][sd < 0]), 3)))
    A = pd.DataFrame(za); A.to_csv("nacht/r650_umfeld.csv", index=False)
    print(f"\nA Umfeld Gold: {len(A)} Varianten, robust {A.robust.sum()} ({100 * A.robust.mean():.1f} %)")
    flaeche = True
    for dim in ("Start", "Ein", "Aus", "Stop", "k"):
        G = A.groupby(dim).agg(robust_pct=("robust", lambda s: 100 * s.mean()), PF_med=("PF", "median"), N_med=("N", "median"))
        print(f"  je {dim}:\n{G.round(2).to_string()}"); flaeche &= (G.robust_pct > 0).all()
    print(f"URTEIL A: {'ECHTE FLAECHE' if A.robust.mean() >= 0.25 and flaeche else 'keine belastbare Flaeche'} (Anteil {100 * A.robust.mean():.1f} %, jeder Wert mit robuster Variante: {flaeche})")
    print(A.sort_values("PF", ascending=False).head(25).to_string(index=False), flush=True)
    # ---------------- B Beta-Check ----------------
    L, S, ok = LS[("08:20", "16:25", "kein Stop")]; r = MC[T.k30000.values - 1] - MO[T.a.values]; e = T.k30000.values; x = T.k59100.values
    print("\nB Beta-Check r649-Regel (18:00 -> 08:20, Fortsetzung 08:20 -> 16:25, MGC):")
    for k in (0.0, 0.5):
        sel = ok & np.isfinite(atrv) & (np.abs(r) > k * atrv) & (r != 0); sd = np.sign(r[sel]); net = np.where(sd > 0, L[sel], S[sel])
        dat = np.where(sd > 0, BO[x[sel]] - AO[e[sel]], BO[e[sel]] - AO[x[sel]]).astype(np.float64)
        usd = net * OZ; eq = np.cumsum(usd); dd = (np.maximum.accumulate(np.r_[0, eq])[1:] - eq).max()
        print(f"  k={k}: N {sel.sum()}, PF {pf_(net):.2f}, Treffer {100 * (net > 0).mean():.0f} %, {net.mean():+.2f} $/oz je Trade | Long N {(sd > 0).sum()} PF {pf_(net[sd > 0]):.2f} "
              f"{net[sd > 0].sum():+.0f} $/oz | Short N {(sd < 0).sum()} PF {pf_(net[sd < 0]):.2f} {net[sd < 0].sum():+.0f} $/oz | Datenspread PF {pf_(dat):.2f} | "
              f"je 1 MGC {usd.sum():+,.0f} $, groesster Rueckgang {dd:,.0f} $")
        if k == 0.5: print("  je Jahr ($ je 1 MGC):", {int(j): round(float(usd[jahr[sel] == j].sum())) for j in range(2009, 2027)})
    # ---------------- C Uebertragung MNQ ----------------
    Zm = np.load("/tmp/claude-0/-home-user-chat-trading/753563d0-4c33-5f8a-8539-feba54a2882c/scratchpad/mnq5s.npz")
    tm, Om, Hm, Lm, Cm = Zm["t"], Zm["O"], Zm["H"], Zm["L"], Zm["C"]
    nym = pd.to_datetime(tm, unit="s", utc=True).tz_convert("America/New_York"); sodm = (nym.hour * 3600 + nym.minute * 60 + nym.second).to_numpy()
    TSRm = ((sodm - 18 * 3600) % 86400).astype(np.int64); DAYRm = ((nym + pd.Timedelta(hours=6)).tz_localize(None).normalize() - pd.Timestamp("2000-01-01")).days.to_numpy().astype(np.int64)
    dsm = np.r_[0, np.flatnonzero(np.diff(DAYRm)) + 1]; dem = np.r_[dsm[1:], len(DAYRm)]
    Tm = tagestabelle(dsm, dem, DAYRm, TSRm, Om, Hm, Lm, Cm, [34200, 57300, 60900])
    dat = pd.to_datetime(Tm.d.values, unit="D", origin="2000-01-01"); Tm = Tm[dat.weekday < 5].reset_index(drop=True); dat = pd.to_datetime(Tm.d.values, unit="D", origin="2000-01-01")
    hj = np.searchsorted(np.array(["2025-05-24", "2025-11-24", "2026-05-24"], dtype="datetime64[ns]"), dat.values, side="right")
    okm = (Tm.k34200.values > Tm.a.values) & (Tm.k57300.values > Tm.k34200.values) & np.isfinite(Tm.ATRv.values)
    rm = Cm[np.maximum(Tm.k34200.values - 1, 0)] - Om[Tm.a.values]; mv = Om[Tm.k57300.values] - Om[Tm.k34200.values]
    print("\nC MNQ: Nacht 18:00 -> 09:30, Handel 09:30 -> 15:55 (Pkt netto, Kosten 0,75):")
    for k in (0.25, 0.5, 0.75, 1.0):
        sel = okm & (np.abs(rm) > k * Tm.ATRv.values)
        for rn, s in (("Fortsetzung", 1), ("Umkehr", -1)):
            net = s * np.sign(rm[sel]) * mv[sel] - 0.75; hjs = [float(net[hj[sel] == q].sum()) for q in range(4)]
            ok_c = k == 0.5 and rn == "Fortsetzung" and pf_(net) >= 1.15 and sum(h > 0 for h in hjs) >= 3
            print(f"  k={k} {rn}: N {sel.sum()}, PF {pf_(net):.2f}, Summe {net.sum():+.0f} Pkt, Halbjahre {[round(h) for h in hjs]}{' -> UEBERTRAEGT SICH' if ok_c else ''}")
