# r572: BUENDELN (Nutzer: "einzeln und gebuendelt mit anderen"). r571: 0 von 120 Indikator-Varianten bestehen einzeln -> Buendel/Filter:
#  A  Filter fuer den einzigen 16-Jahre-Ueberlebenden (Malaysian-SnR-Tagesdurchbruch, Stop 0,3 ATR, Ziel 2R): Tagestrend (Vortages-Schluss vs. SMA20 Tag),
#     VWAP-Seite (5m), Supertrend 15m, ADX15m > 25, RVOL (erste 30 Min > Mittel 20 Tage), Gap-Richtung. Je Filter: "passt" vs. "Gegenteil" vs. ohne.
#     VORAB: Filter hilft, wenn PF(passt) > PF(ohne) UND PF(Gegenteil) < PF(ohne) in ALLEN drei Zeitraeumen.
#  B  20 Indikator-Signale (15m, Stop 1 ATR, Ziel 2R) x 5 Zustands-Filter (Tagestrend, VWAP-Seite, Supertrend 15m, EMA 9/21 15m, ADX>25) nur "passt".
#     VORAB: bestanden, wenn PF >= 1,10 in allen drei Zeitraeumen und N >= 100 je Zeitraum.
#  C  Buendel = MSNR-Durchbruch + alle Bestandenen aus B (Tagessummen, je 1 Kontrakt) -> Kennzahlen je Zeitraum.
# Zustaende werden nur aus ABGESCHLOSSENEN Kerzen genommen (Zustand der letzten Kerze, die VOR der Ereignisminute endete).
import sys, itertools, time; sys.path.insert(0, "nacht")
import numpy as np, pandas as pd
import ict_lib as I
exec(open("nacht/r571_indikatoren.py").read().split('ZEITRAEUME = (')[0])
exec(open("nacht/r568_level_durchbruch.py").read().split('if __name__ == "__main__":')[0].replace("pf = lambda", "_pf = lambda"))

def zustaende(D, TF):
    """Je Minute: Zustand der letzten abgeschlossenen Kerze (kein Vorgriff)."""
    n = len(D["C"]); Z = {}
    for tf in (5, 15):
        S, atr, c, i0, i1 = TF[tf]; o, h, l, c2, _, _ = I.tf_kerzen(D, tf)
        pos = np.searchsorted(i1, np.arange(n), side="left") - 1                  # letzte Kerze mit Ende < Minute j
        pos = np.clip(pos, 0, len(i1) - 1)
        if tf == 15:
            st = supertrend(h, l, c2, atr, 3.0); Z["Supertrend 15m"] = st[pos]
            e = pd.Series(c2); Z["EMA 9/21 15m"] = np.sign((e.ewm(span=9, adjust=False).mean() - e.ewm(span=21, adjust=False).mean()).to_numpy())[pos]
            pc = np.r_[c2[0], c2[:-1]]; tr = np.maximum(np.maximum(h - l, np.abs(h - pc)), np.abs(l - pc))
            upm = np.r_[0, np.diff(h)]; dnm = np.r_[0, -np.diff(l)]; pdm = np.where((upm > dnm) & (upm > 0), upm, 0); ndm = np.where((dnm > upm) & (dnm > 0), dnm, 0)
            tr14 = pd.Series(tr).ewm(alpha=1 / 14, adjust=False).mean(); pdi = pd.Series(pdm).ewm(alpha=1 / 14, adjust=False).mean() / tr14; ndi = pd.Series(ndm).ewm(alpha=1 / 14, adjust=False).mean() / tr14
            adx = (100 * (pdi - ndi).abs() / (pdi + ndi + 1e-9)).ewm(alpha=1 / 14, adjust=False).mean().to_numpy(); Z["ADX15>25"] = np.where(adx[pos] > 25, 1, -1)
        if tf == 5:
            mi = D["MI"][i1]; tg = D["TAG"][i1]; rth = mi >= 570; g = pd.Series(np.where(rth, tg, -1)); v = np.add.reduceat(D["V"], i0); tp = (h + l + c2) / 3
            pv = pd.Series(np.where(rth, tp * v, 0.0)).groupby(g).cumsum().to_numpy(); vv = pd.Series(np.where(rth, v, 0.0)).groupby(g).cumsum().to_numpy()
            vw = np.where(rth & (vv > 0), pv / np.maximum(vv, 1e-9), np.nan); Z["VWAP-Seite"] = np.sign(c2 - vw)[pos]
    # Tagestrend: RTH-Tagesschluss vs. SMA20 (Vortag), Gap, RVOL
    MI, TAG, WT, C = D["MI"], D["TAG"], D["WT"], D["C"]
    idx = np.flatnonzero((MI >= 570) & (MI < 960) & (WT < 5)); u, st_ = np.unique(TAG[idx], return_index=True); en = np.r_[st_[1:], len(idx)]
    sch = pd.Series({t_: C[idx[b - 1]] for t_, b in zip(u, en)}); eroe = pd.Series({t_: D["O"][idx[a]] for t_, a in zip(u, st_)})
    vol30 = pd.Series({t_: D["V"][idx[a]:idx[min(a + 30, b - 1)]].sum() for t_, a, b in zip(u, st_, en)})
    trend = np.sign(sch - sch.rolling(20).mean()).shift(1); gap = np.sign(eroe - sch.shift(1)); rv = (vol30 / vol30.rolling(20).mean().shift(1))
    Z["Tagestrend"] = pd.Series(TAG).map(trend).fillna(0).to_numpy(); Z["Gap-Richtung"] = pd.Series(TAG).map(gap).fillna(0).to_numpy()
    rvm = pd.Series(TAG).map(rv).to_numpy(); Z["RVOL>1"] = np.where(MI < 600, 0, np.where(rvm > 1, 1, -1))   # RVOL erst ab 10:00 bekannt, davor neutral
    return Z

ZR = (("NQ 2010-18", "nq", (2010, 2018), True), ("MNQ 2019-22", "mnq", (2019, 2022), False), ("MNQ 2023-26", "mnq", (2023, 2026), False))
if __name__ == "__main__":
    t0 = time.time(); DS = {}
    for key, pfad in (("nq", "daten/nq_1m_db.parquet"), ("mnq", "daten/mnq_1m_db.parquet")):
        D, TF = daten(pfad); Z = zustaende(D, TF); D2, ev = ereignisse(pfad); DS[key] = (D, TF, Z, ev["L4"])
    print(f"vorbereitet ({time.time() - t0:.0f}s)", flush=True)
    # ---- A: Filter fuer MSNR-Durchbruch (Durchbruch-Richtung = -Rolle)
    def msnr_su(key, maske=None):
        D, TF, Z, e4 = DS[key]; E_ = np.array(e4, dtype=float); E_ = E_[np.argsort(E_[:, 0], kind="stable")]
        ei = E_[:, 0].astype(np.int64); lv = E_[:, 1]; ro = E_[:, 2].astype(np.int64); a = E_[:, 3]
        if maske is not None:
            m = maske(Z, ei, -ro); ei, lv, ro, a = ei[m], lv[m], ro[m], a[m]
        return ei, lv, ro, a
    def msnr_lauf(key, jahre, skal, maske=None):
        D = DS[key][0]; ei, lv, ro, a = msnr_su(key, maske); J = D["JAHR"]; kurs = pd.Series(D["CROH"]).groupby(J).median(); xs = []; ts = []
        for y in range(jahre[0], jahre[1] + 1):
            m = J[ei] == y
            if m.sum() == 0: continue
            f = kurs[y] / 20000.0 if skal else 1.0; R = np.clip(0.3 * a[m], 4 * f, 150 * f)
            out, fi, ex = I.sim(ei[m], ro[m], np.zeros(m.sum(), np.int64), lv[m], lv[m] - ro[m] * R, np.full(m.sum(), 2.0), ei[m] + 1,
                                D["O"], D["H"], D["L"], D["C"], D["MI"], D["TAG"], 1.74 * f, 955, 4.0 * f, 150.0 * f)
            ok = (fi >= 0) & ~np.isnan(out[:, 1]); xs.append(out[ok, 1] / f); ts.append(D["TAG"][fi[ok]])
        return (np.concatenate(xs), np.concatenate(ts)) if xs else (np.array([]), np.array([]))
    zeilen = []
    filter_namen = ["Tagestrend", "VWAP-Seite", "Supertrend 15m", "ADX15>25", "RVOL>1", "Gap-Richtung"]
    for fn in [None] + filter_namen:
        for art in (["ohne"] if fn is None else ["passt", "Gegenteil"]):
            if fn is None: mk = None
            elif fn in ("ADX15>25", "RVOL>1"): mk = (lambda Z, ei, d, fn=fn, art=art: (Z[fn][ei] == 1) if art == "passt" else (Z[fn][ei] == -1))
            else: mk = (lambda Z, ei, d, fn=fn, art=art: (Z[fn][ei] == d) if art == "passt" else (Z[fn][ei] == -d))
            z = {"Filter": fn or "-", "Art": art}
            for zr, key, jahre, skal in ZR:
                x, _ = msnr_lauf(key, jahre, skal, mk); z[f"N {zr}"] = len(x); z[f"PF {zr}"] = round(pf(x), 2) if len(x) else np.nan
            zeilen.append(z)
    A = pd.DataFrame(zeilen); pd.set_option("display.width", 250); pd.set_option("display.max_rows", 200)
    print("\n=== A: Filter fuer Malaysian-SnR-Tagesdurchbruch (Stop 0,3 ATR, Ziel 2R) ==="); print(A.to_string(index=False))
    ohne = A[A.Art == "ohne"].iloc[0]
    for fn in filter_namen:
        p_ = A[(A.Filter == fn) & (A.Art == "passt")].iloc[0]; g_ = A[(A.Filter == fn) & (A.Art == "Gegenteil")].iloc[0]
        hilft = all(p_[f"PF {zr}"] > ohne[f"PF {zr}"] and g_[f"PF {zr}"] < ohne[f"PF {zr}"] for zr, *_ in ZR)
        print(f"  {fn:15s}: {'HILFT (alle 3 Zeitraeume)' if hilft else 'hilft nicht durchgaengig'}")
    # ---- B: Indikator x Zustandsfilter
    zeilen = []; namen = list(DS["mnq"][1][15][0].keys()); bestanden = []
    for name, fn in itertools.product(namen, ["Tagestrend", "VWAP-Seite", "Supertrend 15m", "EMA 9/21 15m", "ADX15>25"]):
        z = {"Indikator": name, "Filter": fn}
        for zr, key, jahre, skal in ZR:
            D, TF, Z, _ = DS[key]; su = setups(D, TF, 15, name, 2.0); ei = np.minimum(su[0], len(D["C"]) - 1)        # Zustand inkl. Signalkerze
            m = (Z[fn][ei] == 1) if fn == "ADX15>25" else (Z[fn][ei] == su[1])
            r = lauf(D, tuple(x[m] for x in su), jahre, skal); x = r[0][0]; z[f"N {zr}"] = len(x); z[f"PF {zr}"] = round(pf(x), 2) if len(x) else np.nan
        zeilen.append(z)
    B = pd.DataFrame(zeilen); B.to_csv("nacht/r572_indikator_filter.csv", index=False)
    pfc = [f"PF {zr}" for zr, *_ in ZR]; nc = [f"N {zr}" for zr, *_ in ZR]
    ok = (B[pfc] >= 1.10).all(axis=1) & (B[nc] >= 100).all(axis=1)
    print(f"\n=== B: Indikator x Filter: bestanden {ok.sum()} von {len(B)} ===")
    if ok.sum(): print(B[ok].to_string(index=False))
    print("Beste 15 nach schwaechstem Zeitraum:"); print(B.assign(minPF=B[pfc].min(axis=1)).sort_values("minPF", ascending=False).head(15).to_string(index=False))
    # ---- C: Buendel
    print("\n=== C: Buendel (MSNR-Durchbruch + Bestandene aus B, Tagessummen) ===")
    for zr, key, jahre, skal in ZR:
        x, t = msnr_lauf(key, jahre, skal); teile = [pd.Series(x).groupby(t).sum()]
        for _, r in B[ok].iterrows():
            D, TF, Z, _ = DS[key]; su = setups(D, TF, 15, r.Indikator, 2.0); ei = np.minimum(su[0], len(D["C"]) - 1)
            m = (Z[r.Filter][ei] == 1) if r.Filter == "ADX15>25" else (Z[r.Filter][ei] == su[1]); rr_ = lauf(D, tuple(y[m] for y in su), jahre, skal)
            teile.append(pd.Series(rr_[0][0]).groupby(rr_[0][1]).sum())
        tag = pd.concat(teile, axis=1).fillna(0).sum(axis=1); n_tr = len(x) + sum(len(p) for p in teile[1:])
        print(f"  {zr}: Bausteine {len(teile)}, Trades {n_tr}, Handelstage {len(tag)}, Trades/Handelstag {n_tr / max(len(tag), 1):.2f}, "
              f"PF (Tage) {pf(tag.to_numpy()):.2f}, Summe {2 * tag.sum():+,.0f} $ je MNQ, Tage im Plus {100 * (tag > 0).mean():.0f} %")
    print(f"Laufzeit {time.time() - t0:.0f}s")
