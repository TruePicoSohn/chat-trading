# r643: Gold weiter suchen - Vorab: nacht/r643_vorab.json (Commit 63b09ec). NUR TICKS (5-s-Raster Bid/Ask aus HistData-Ticks 2021-01..2026-11), intraday.
# A Trendfolge-Landschaft (Zeitebene x Signal x Trendfilter x Volatilitaet x Ausstieg), B Zerlegung (Muenze mit Trendfilter, Long/Short), C runde 25-$-Marken.
import sys, io, contextlib, warnings; warnings.filterwarnings("ignore"); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd, numba
g = {"__name__": "modul"}
with contextlib.redirect_stdout(io.StringIO()): exec(open("nacht/r641_gold_bibliothek.py").read().rsplit('if __name__ == "__main__":', 1)[0], g)
for k in ("t", "BO", "BH", "BL", "AO", "AH", "AL", "MC", "TSR", "DAYR", "FLAT", "EIN_SPAET", "JAHR_TAG", "OZ", "kerzen", "atr", "ema", "kreuz", "ereignisse"): globals()[k] = g[k]

@numba.njit
def sim4(ev_bar, ev_dir, ev_atr, opp_bar, first, nbar, BO, BH, BL, AO, AH, AL, TSR, DAYR, FLAT, modus, k, ein_spaet):
    """modus 2: Stop k x ATR + Gegensignal; modus 4: nachgezogener Stop k x ATR (Chandelier, vom besten Kurs seit Einstieg). Rueckgabe Zeile, Seite, $/Unze."""
    n = len(ev_bar); o_r = np.empty(n, np.int64); o_s = np.empty(n, np.int64); o_p = np.empty(n); m = 0; frei = -1
    for q in range(n):
        b = ev_bar[q]
        if b + 1 >= nbar: continue
        r0 = first[b + 1]
        if r0 <= frei or TSR[r0] > ein_spaet: continue
        fr = FLAT[DAYR[r0]]
        if r0 >= fr: continue
        s = ev_dir[q]; a = ev_atr[q]
        if not (a > 0): continue
        e = AO[r0] if s == 1 else BO[r0]; stop = e - s * k * a; ende = fr
        if modus == 2 and opp_bar[q] >= 0 and opp_bar[q] + 1 < nbar:
            ro = first[opp_bar[q] + 1]
            if ro < ende: ende = ro
        best = e; x = np.nan; rx = ende
        for r in range(r0, ende):
            if s == 1:
                if BL[r] <= stop: x = BO[r] if (r > r0 and BO[r] <= stop) else stop; rx = r; break
                if modus == 4 and BH[r] > best: best = BH[r]; stop = max(stop, best - k * a)
            else:
                if AH[r] >= stop: x = AO[r] if (r > r0 and AO[r] >= stop) else stop; rx = r; break
                if modus == 4 and AL[r] < best: best = AL[r]; stop = min(stop, best + k * a)
        if x != x: x = BO[ende] if s == 1 else AO[ende]
        o_r[m] = r0; o_s[m] = s; o_p[m] = s * (x - e); m += 1; frei = rx
    return o_r[:m], o_s[:m], o_p[:m]

def kz(rows, side, pnl):
    jahr = JAHR_TAG[DAYR[rows]]; usd = pnl * OZ; r = {}
    for nm, j0, j1 in (("E", 2021, 2023), ("T", 2024, 2026)):
        mk = (jahr >= j0) & (jahr <= j1); x = usd[mk]
        r[f"{nm}_N"] = int(mk.sum()); r[f"{nm}_PF"] = round(x[x > 0].sum() / max(-x[x < 0].sum(), 1e-9), 3) if mk.sum() > 4 else np.nan; r[f"{nm}_usd"] = round(x.sum())
        for sn, sv in (("L", 1), ("S", -1)):
            y = usd[mk & (side == sv)]; r[f"{nm}_PF_{sn}"] = round(y[y > 0].sum() / max(-y[y < 0].sum(), 1e-9), 3) if len(y) > 4 else np.nan
    r["Jahre_plus"] = int(sum(usd[jahr == j].sum() > 0 for j in range(2021, 2027))); return r

AUS = [("S1", 2, 1.0), ("S1,5", 2, 1.5), ("S2", 2, 2.0), ("S3", 2, 3.0), ("T1,5", 4, 1.5), ("T3", 4, 3.0)]
TFS = [("30m", 30), ("1h", 60), ("2h", 120), ("4h", 240)]; FILT = [100, 200, 400]; VOL = ["egal", "unruhig", "ruhig"]

if __name__ == "__main__":
    pd.set_option("display.width", 260); pd.set_option("display.max_columns", 40); pd.set_option("display.max_colwidth", 70)
    z = []; rng = np.random.default_rng(643)
    for tfn, m in TFS:
        K = kerzen(m); o, h, l, c = (K[x].astype(np.float64) for x in ("o", "h", "l", "c")); nb = len(c); a = atr(h, l, c); vr = a / np.maximum(atr(h, l, c, 100), 1e-12)
        e = {n_: ema(c, n_) for n_ in (10, 30, 20, 50, 90, 100, 200, 400)}; mb = pd.Series(c).rolling(20).mean().to_numpy(); sd = pd.Series(c).rolling(20).std().to_numpy()
        macd = ema(c, 12) - ema(c, 26)
        SIG = {"EMA 10/30": kreuz(e[10], e[30]), "EMA 20/50": kreuz(e[20], e[50]), "EMA 30/90": kreuz(e[30], e[90]),
               "Bollinger-Ausbruch": np.where(kreuz(c, np.nan_to_num(mb + 2 * sd)) == 1, 1, np.where(kreuz(c, np.nan_to_num(mb - 2 * sd)) == -1, -1, 0)), "MACD": kreuz(macd, ema(macd, 9))}
        for fl in FILT:
            tl, ts = c > e[fl], c < e[fl]
            for vn in VOL:
                vm = np.ones(nb, bool) if vn == "egal" else (vr > 1 if vn == "unruhig" else vr <= 1)
                for snm, sig in SIG.items():
                    eb, ed, ea, opp = ereignisse(sig, tl & vm, ts & vm, a)
                    for xn, mod, kk in AUS:
                        r_, s_, p_ = sim4(eb, ed, ea, opp, K["first"], nb, BO, BH, BL, AO, AH, AL, TSR, DAYR, FLAT, mod, kk, EIN_SPAET)
                        z.append(dict(Teil="A", TF=tfn, Signal=snm, Filter=fl, Vol=vn, Ausstieg=xn, **kz(r_, s_, p_)))
            # B: Muenze mit Trendfilter (nur Vol egal)
            for sd_ in range(20):
                ev = rng.random(nb) < 0.02; sig = np.where(ev, np.where(tl, 1, np.where(ts, -1, 0)), 0)
                eb, ed, ea, opp = ereignisse(sig, np.ones(nb, bool), np.ones(nb, bool), a)
                for xn, mod, kk in AUS:
                    r_, s_, p_ = sim4(eb, ed, ea, opp, K["first"], nb, BO, BH, BL, AO, AH, AL, TSR, DAYR, FLAT, mod, kk, EIN_SPAET)
                    z.append(dict(Teil="B Muenze+Trend", TF=tfn, Signal=f"Muenze {sd_}", Filter=fl, Vol="egal", Ausstieg=xn, **kz(r_, s_, p_)))
        print(f"{tfn} fertig ({len(z)})", flush=True)
    E = pd.DataFrame(z); E.to_csv("nacht/r643_landschaft.csv.gz", index=False)
    A = E[E.Teil == "A"]; B = E[E.Teil != "A"]; beide = lambda X: ((X.E_PF >= 1.1) & (X.T_PF >= 1.1) & (X.E_N >= 50) & (X.T_N >= 50))
    print(f"\nA Landschaft: {len(A)} Varianten, PF >= 1,1 in BEIDEN Zeitraeumen: {100 * beide(A).mean():.1f} % | Median-PF Entw./Test {A.E_PF.median():.2f} / {A.T_PF.median():.2f}")
    print(f"B Muenze+Trendfilter: {len(B)} Laeufe, PF >= 1,1 in beiden: {100 * beide(B).mean():.1f} % | Median-PF {B.E_PF.median():.2f} / {B.T_PF.median():.2f}")
    for dim in ("TF", "Signal", "Filter", "Vol", "Ausstieg"):
        G = A.groupby(dim).agg(E_PF=("E_PF", "median"), T_PF=("T_PF", "median"), beide_pct=("E_PF", lambda s: 100 * beide(A.loc[s.index]).mean()), L_T=("T_PF_L", "median"), S_T=("T_PF_S", "median"))
        print(f"\nje {dim} (Median-PF; beide% = Anteil PF >= 1,1 in beiden; L_T/S_T = Test-PF nur Long/nur Short):\n{G.round(2).to_string()}")
    GB = B.groupby(["TF", "Ausstieg"]).agg(E_PF=("E_PF", "median"), T_PF=("T_PF", "median")).unstack(); print(f"\nMuenze+Trend Median-PF je Zeitebene/Ausstieg:\n{GB.round(2).to_string()}")
    print(f"\nLong vs. Short in A (Median-PF): Entwicklung L {A.E_PF_L.median():.2f} / S {A.E_PF_S.median():.2f} | Test L {A.T_PF_L.median():.2f} / S {A.T_PF_S.median():.2f}")
    # Auswahl mit Nachbarn (nur Entwicklung)
    idx = {(r.TF, r.Signal, r.Filter, r.Vol, r.Ausstieg): r for r in A.itertuples()}; tfl = [x for x, _ in TFS]; aus_l = [x for x, _, _ in AUS]
    def nachbarn(r):
        out = []
        for dim, liste in (("TF", tfl), ("Filter", FILT)):
            v = getattr(r, dim); i = liste.index(v)
            for j in (i - 1, i + 1):
                if 0 <= j < len(liste):
                    key = dict(TF=r.TF, Signal=r.Signal, Filter=r.Filter, Vol=r.Vol, Ausstieg=r.Ausstieg); key[dim] = liste[j]; out.append(idx.get(tuple(key.values())))
        grp = aus_l[:4] if r.Ausstieg in aus_l[:4] else aus_l[4:]; i = grp.index(r.Ausstieg)
        for j in (i - 1, i + 1):
            if 0 <= j < len(grp): out.append(idx.get((r.TF, r.Signal, r.Filter, r.Vol, grp[j])))
        return [x for x in out if x is not None]
    kand = [r for r in A.itertuples() if r.E_N >= 100 and r.E_PF >= 1.1 and all(nb_.E_PF >= 1.1 for nb_ in nachbarn(r))]
    print(f"\nAuswahl-Kandidaten (Entw. N >= 100, PF >= 1,1, alle Nachbarn PF >= 1,1): {len(kand)}")
    if kand:
        w = max(kand, key=lambda r: r.E_PF)
        print(f"GEWAEHLT: {w.TF} | {w.Signal} | EMA{w.Filter} | Vol {w.Vol} | {w.Ausstieg}\n  Entwicklung: N {w.E_N}, PF {w.E_PF} ({w.E_usd:+,} $), Long {w.E_PF_L} / Short {w.E_PF_S}\n"
              f"  TEST:        N {w.T_N}, PF {w.T_PF} ({w.T_usd:+,} $), Long {w.T_PF_L} / Short {w.T_PF_S}, Jahre plus {w.Jahre_plus}/6")
    # C: runde Marken
    ny_h = pd.to_datetime(t, unit="s", utc=True).tz_convert("America/New_York").hour.to_numpy()
    K1 = kerzen(60); a1 = atr(K1["h"], K1["l"], K1["c"]); bar_of_row = np.searchsorted(K1["first"], np.arange(len(t)), side="right") - 1
    w0, w1, wx = ((h_ * 3600 - 18 * 3600) % 86400 for h_ in (3, 12)), None, None
    W0, W1, WX = (3 * 3600 - 18 * 3600) % 86400, (12 * 3600 - 18 * 3600) % 86400, (12 * 3600 + 1800 - 18 * 3600) % 86400
    ds = np.r_[0, np.flatnonzero(np.diff(DAYR)) + 1]; de = np.r_[ds[1:], len(DAYR)]
    def runde(versatz, modus):
        z = []
        for a_, b_ in zip(ds, de):
            k0 = a_ + np.searchsorted(TSR[a_:b_], W0); k1 = a_ + np.searchsorted(TSR[a_:b_], W1); kx = a_ + np.searchsorted(TSR[a_:b_], WX)
            if k1 - k0 < 100 or kx >= b_: continue
            atr_d = a1[max(bar_of_row[k0] - 1, 0)]; mid = MC[k0:k1]; frei = k0
            lv_lo = np.ceil((mid.min() - versatz) / 25) * 25 + versatz; lv_hi = np.floor((mid.max() - versatz) / 25) * 25 + versatz
            for lv in np.arange(lv_lo, lv_hi + 0.01, 25):
                s0 = np.sign(MC[k0] - lv)
                if s0 == 0: continue
                hit = np.flatnonzero(np.sign(mid - lv) != s0)
                if not len(hit): continue
                r = k0 + hit[0]
                if modus == "Abpraller": side = int(s0); r_e = r + 1                                     # von oben kommend (s0>0) -> long
                else:
                    weiter = np.flatnonzero((mid[hit[0]:] - lv) * (-s0) >= 0.1 * atr_d)
                    if not len(weiter): continue
                    r_e = k0 + hit[0] + weiter[0] + 1; side = int(-s0)
                if r_e <= frei or r_e >= kx: continue
                e = AO[r_e] if side == 1 else BO[r_e]; R = 0.5 * atr_d; stop = e - side * R; tp = e + side * R
                seg_s = (BL[r_e:kx] <= stop) if side == 1 else (AH[r_e:kx] >= stop); seg_t = (BH[r_e:kx] >= tp) if side == 1 else (AL[r_e:kx] <= tp)
                ks = np.argmax(seg_s) if seg_s.any() else 10**9; kt = np.argmax(seg_t) if seg_t.any() else 10**9
                if ks <= kt and ks < 10**9: x = stop; ex = r_e + ks
                elif kt < 10**9: x = tp; ex = r_e + kt
                else: x = BO[kx] if side == 1 else AO[kx]; ex = kx
                z.append((r_e, side, side * (x - e))); frei = ex
        Z = np.array(z) if z else np.zeros((0, 3)); return kz(Z[:, 0].astype(np.int64), Z[:, 1].astype(np.int64), Z[:, 2])
    print("\nC runde 25-$-Marken (03:00-12:00 NY, Stop 0,5 ATR1h, Ziel 1R):")
    for modus in ("Abpraller", "Durchbruch"):
        for vs, nm in ((0.0, "runde Marken"), (12.5, "Kontrolle +12,50 $")):
            k_ = runde(vs, modus); print(f"  {modus:<10} {nm:<18}: Entw. N {k_['E_N']} PF {k_['E_PF']} ({k_['E_usd']:+,} $) | Test N {k_['T_N']} PF {k_['T_PF']} ({k_['T_usd']:+,} $) | Jahre plus {k_['Jahre_plus']}", flush=True)
