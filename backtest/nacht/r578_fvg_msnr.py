# r578: ICT-FVG kombiniert mit Malaysian SnR als ZIEL oder EINSTIEG (Nutzer 25.11.: "ict fvg mit malaysian snr als ziel oder eintritt"). Nur Nasdaq:
#   NQ-Future 2010-18 (Kosten/R kursproportional) | MNQ 2019-22 | MNQ 2023-26. Gepruefte Maschine ict_lib.sim (Limit-Fuellung erst 1 Tick durch, Gegenrichtung = Kontrolle).
# FVG (3 Kerzen, 5m/15m): bullisch wenn Tief(i) > Hoch(i-2), Zone [Hoch(i-2), Tief(i)]; baerisch gespiegelt. Bestaetigt mit Schluss von Kerze i (09:35-15:00 NY).
#   Einstieg: Limit an der nahen FVG-Kante ("Kante") oder in der Mitte ("CE"), gueltig 12 Kerzen bzw. bis 15:55; Stop = ferne FVG-Kante -/+ 0,1 ATR14 (Zeitebene).
# MSNR-Level (frisch, Tag oder 4h) aus msnr(): je Minute naechste frische Unterstuetzung unter / Widerstand ueber dem Kurs (nur Daten bis zu dieser Minute).
#   A0 FVG allein, Ziel 2R (Basis)                                     -> 2 TF x 2 Einstiege                 = 4
#   A1 FVG allein, Ziel = naechstes frisches MSNR-Level in Trade-Richtung (mind. 1R, sonst kein Trade)    -> x 2 HTF = 8
#   B  FVG-Zone enthaelt ein frisches MSNR-Level (+-0,1 ATR) = "Level als Einstieg", Ziel 2R oder MSNR      -> 2 HTF x 2 TF x 2 x 2 = 16
#   C  Verdraengungskerze (i-1) schliesst DURCH ein frisches MSNR-Level (Durchbruch, unser einziger 16-Jahre-Befund) und hinterlaesst die FVG ->
#      Ruecksetzer in die FVG in Durchbruch-Richtung, Ziel 2R / 3R / naechstes MSNR-Level                  -> 2 HTF x 2 TF x 2 x 3 = 24
#   NEU (Nutzer: "auch tages-, woechentliches, monatliches POC, VAL, VAH"): dieselben Rollen A1/B/C mit Volumenprofil-Leveln des VORTAGS / der VORWOCHE /
#   des VORMONATS (je POC, VAH, VAL; nur RTH 09:30-16:00, Value Area 70 % wie r567, Klassenbreite 0,02 % / 0,05 % / 0,1 % des Rohkurses), Saetze VP-Tag/-Woche/-Monat.
#   Ziel = naechstes der 3 Level in Trade-Richtung; Einstieg = eines der 3 Level in der FVG-Zone (+-0,1 ATR); Durchbruch = Verdraengungskerze schliesst durch eines.
#   NEU (Nutzer: "verschiedene Timeframes 1, 2, 3, 5, 15, 30 min etc"): FVG-Zeitebenen 1/2/3/5/10/15/30/60 Min -> 4 x (2 + 5x2 + 5x4 + 5x6) = 496 Varianten.
#   VORAB zusaetzlich: ein Bestandener zaehlt nur, wenn mind. eine BENACHBARTE Zeitebene (gleiche Einstellungen) in allen drei Zeitraeumen PF >= 1,05 hat. VORAB: bestanden = PF >= 1,10 in allen drei Zeitraeumen und N >= 100 je Zeitraum; "gegen" = Zufallsniveau.
#   Wenn etwas besteht: Nachbarschaft (Stop-Puffer 0/0,1/0,25 ATR, Gueltigkeit 6/12/24 Kerzen) vor jeder Aussage.
import sys, itertools, time, warnings; sys.path.insert(0, "nacht"); warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
import ict_lib as I
pf = lambda v: v[v > 0].sum() / max(-v[v < 0].sum(), 1e-9)
TFS = (1, 2, 3, 5, 10, 15, 30, 60)

def va(ii, H, L, V, CROH, bw_anteil):
    """Value Area 70 % wie r567 (POC, dann je 2 Klassen oben/unten vergleichen), Volumen je Minute gleichmaessig auf Hoch..Tief verteilt (vektorisiert)."""
    px = CROH[ii].mean(); bw = max(0.25, round(px * bw_anteil / 0.25) * 0.25)
    lo = np.floor(L[ii] / bw).astype(np.int64); hi = np.floor(H[ii] / bw).astype(np.int64); base = lo.min(); n = hi.max() - base + 1
    w = V[ii] / (hi - lo + 1); dif = np.zeros(n + 1); np.add.at(dif, lo - base, w); np.add.at(dif, hi - base + 1, -w); vol = np.cumsum(dif)[:n]
    p = int(np.argmax(vol)); lo_i = hi_i = p; acc = vol[p]; tot = vol.sum()
    while acc < 0.7 * tot and (lo_i > 0 or hi_i < n - 1):
        up = vol[hi_i + 1:hi_i + 3].sum() if hi_i < n - 1 else -1; dn = vol[max(0, lo_i - 2):lo_i].sum() if lo_i > 0 else -1
        if up >= dn: k = min(2, n - 1 - hi_i); acc += vol[hi_i + 1:hi_i + 1 + k].sum(); hi_i += k
        else: k = min(2, lo_i); acc += vol[lo_i - k:lo_i].sum(); lo_i -= k
    return (base + lo_i) * bw, (base + hi_i + 1) * bw, (base + p + 0.5) * bw

def vp_level(D, V):
    """je Minute (VAL, VAH, POC) des letzten ABGESCHLOSSENEN RTH-Tages / der Vorwoche / des Vormonats (Zuordnung ueber den NY-Kalendertag der Minute)."""
    H, L, MI, TAG, WT = D["H"], D["L"], D["MI"], D["TAG"], D["WT"]; CROH = D["CROH"]
    idx = np.flatnonzero((MI >= 570) & (MI < 960) & (WT < 5)); u, st = np.unique(TAG[idx], return_index=True); en = np.r_[st[1:], len(idx)]
    tage = [(int(t_), idx[a:b]) for t_, a, b in zip(u, st, en) if b - a >= 300]
    datum = pd.Timestamp("2000-01-01") + pd.to_timedelta([t for t, _ in tage], unit="D")
    schl = {"Tag": (np.array([t for t, _ in tage]), 0.0002), "Woche": (np.array([(t + 5) // 7 for t, _ in tage]), 0.0005),
            "Monat": (np.array(datum.year * 12 + datum.month - 1), 0.001)}
    datum_m = pd.Timestamp("2000-01-01") + pd.to_timedelta(TAG, unit="D")
    min_schl = {"Tag": TAG, "Woche": (TAG + 5) // 7, "Monat": np.asarray(datum_m.year * 12 + datum_m.month - 1)}
    out = {}
    for nm, (ks, bwa) in schl.items():
        uk = np.unique(ks); prof = np.array([va(np.concatenate([ii for (t, ii), kk in zip(tage, ks) if kk == q]), H, L, V, CROH, bwa) for q in uk])
        pos = np.searchsorted(uk, min_schl[nm], side="left") - 1                  # letzter Zeitraum STRENG vor dem eigenen
        lv = np.where(pos[:, None] >= 0, prof[np.maximum(pos, 0)], np.nan); out[f"VP-{nm}"] = lv
    return out

def laden(pfad):
    D = I.lade_daten(pfad); R_ = pd.read_parquet(pfad, columns=["c", "v"]); D["CROH"] = R_.c.to_numpy(np.float64); V = R_.v.to_numpy(np.float64)
    H, L, C = D["H"], D["L"], D["C"]; LV = {}
    for tfm, nm in ((1440, "Tag"), (240, "4h")):
        o, h, l, c, i0h, endh, atr_h = I.htf_kerzen(D, tfm); out = I.msnr(o, h, l, c, endh, atr_h, H, L, C, 120); LV[f"MSNR-{nm}"] = ("msnr", out[5], out[6])
    for nm, lv in vp_level(D, V).items(): LV[nm] = ("vp", lv, None)
    return D, LV

def ziel_zone_durch(art, A, B, C_ref, j_ref, j_vor, d, bot, top, tol, o_vor, c_vor):
    """Level-Logik je Anbieter: naechstes Level in Trade-Richtung (Ziel), Level in der FVG-Zone (Einstieg), Durchbruch der Verdraengungskerze."""
    if art == "msnr":
        sup, res = A, B; ziel = res[j_ref] if d == 1 else sup[j_ref]; eig = sup[j_ref] if d == 1 else res[j_ref]
        zone = np.isfinite(eig) & (eig >= bot - tol) & (eig <= top + tol)
        lvl = res[j_vor] if d == 1 else sup[j_vor]
        durch = np.isfinite(lvl) & (((o_vor < lvl) & (c_vor > lvl)) if d == 1 else ((o_vor > lvl) & (c_vor < lvl)))
    else:
        Lk = A[j_ref]; c_ = C_ref[:, None]
        with np.errstate(all="ignore"):
            ziel = np.nanmin(np.where(Lk > c_, Lk, np.nan), axis=1) if d == 1 else np.nanmax(np.where(Lk < c_, Lk, np.nan), axis=1)
        zone = ((Lk >= (bot - tol)[:, None]) & (Lk <= (top + tol)[:, None])).any(axis=1)
        Lb = A[j_vor]; lo_, hi_ = np.minimum(o_vor, c_vor)[:, None], np.maximum(o_vor, c_vor)[:, None]
        durch = ((Lb > lo_) & (Lb < hi_)).any(axis=1) & ((c_vor > o_vor) if d == 1 else (c_vor < o_vor))
    return ziel, zone, durch

def setups_alle(D, LV, puffer=0.1, gueltig=12):
    O, MI, WT = D["O"], D["MI"], D["WT"]; S = {}
    for tf in TFS:
        o, h, l, c, i0, i1 = I.tf_kerzen(D, tf); n = len(c)
        pc = np.r_[c[0], c[:-1]]; tr = np.maximum(np.maximum(h - l, np.abs(h - pc)), np.abs(l - pc)); atr = pd.Series(tr).ewm(alpha=1 / 14, adjust=False).mean().to_numpy()
        mi = MI[i1]; ok = (mi >= 575) & (mi < 900) & (WT[i1] < 5) & np.isfinite(atr)
        for d in (1, -1):
            if d == 1: k = np.flatnonzero((l[2:] > h[:-2]) & ok[2:]) + 2; top, bot = l[k], h[k - 2]          # bullisch: Zone [Hoch(i-2), Tief(i)]
            else: k = np.flatnonzero((h[2:] < l[:-2]) & ok[2:]) + 2; top, bot = l[k - 2], h[k]               # baerisch: Zone [Hoch(i), Tief(i-2)]
            a = atr[k]; pl = i1[k] + 1; ab = i1[np.minimum(k + gueltig, n - 1)] + 1
            for ein in ("Kante", "CE"):
                ent = (top if d == 1 else bot) if ein == "Kante" else (top + bot) / 2
                stop = bot - puffer * a if d == 1 else top + puffer * a; R = (ent - stop) * d
                def add(name, m, rr):
                    m = m & (pl < len(O)) & (R > 0)
                    if m.sum() == 0: return
                    X = np.c_[pl[m], np.full(m.sum(), d), np.zeros(m.sum()), ent[m], stop[m], rr[m] if np.ndim(rr) else np.full(m.sum(), rr), ab[m]]
                    S.setdefault(name, []).append(X)
                alle = np.ones(len(k), bool); add(f"A0 FVG {tf}m {ein} Ziel 2R", alle, 2.0)
                for hn, (art, A_, B_) in LV.items():
                    ziel_lv, m_b, m_c = ziel_zone_durch(art, A_, B_, D["C"][i1[k]], i1[k], i0[k - 1] - 1, d, bot, top, 0.1 * a, o[k - 1], c[k - 1])
                    rr_ms = (ziel_lv - ent) * d / np.where(R > 0, R, np.nan)
                    m_ms = np.isfinite(rr_ms) & (rr_ms >= 1.0); rr_ms = np.clip(np.nan_to_num(rr_ms), 0, 10)
                    add(f"A1 FVG {tf}m {ein} Ziel {hn}", m_ms, rr_ms)
                    add(f"B FVG an {hn} {tf}m {ein} Ziel 2R", m_b, 2.0); add(f"B FVG an {hn} {tf}m {ein} Ziel Level", m_b & m_ms, rr_ms)
                    for zn, rr in (("2R", 2.0), ("3R", 3.0)): add(f"C Durchbruch {hn} + FVG {tf}m {ein} Ziel {zn}", m_c, rr)
                    add(f"C Durchbruch {hn} + FVG {tf}m {ein} Ziel Level", m_c & m_ms, rr_ms)
    return {nm: np.concatenate(v) for nm, v in S.items()}

def lauf(D, X, jahre, skal):
    J = D["JAHR"]; kurs = pd.Series(D["CROH"]).groupby(J).median(); res = {0: [], 1: []}
    X = X[np.argsort(X[:, 0], kind="stable")]; P = X[:, 0].astype(np.int64)
    for y in range(jahre[0], jahre[1] + 1):
        m = J[np.minimum(P, len(J) - 1)] == y
        if m.sum() == 0: continue
        f = kurs[y] / 20000.0 if skal else 1.0
        out, fi, ex = I.sim(P[m], X[m, 1].astype(np.int64), X[m, 2].astype(np.int64), X[m, 3], X[m, 4], X[m, 5], X[m, 6].astype(np.int64),
                            D["O"], D["H"], D["L"], D["C"], D["MI"], D["TAG"], 1.74 * f, 955, 4.0 * f, 150.0 * f)
        for v in (0, 1): x = out[fi >= 0, v]; res[v].append(x[~np.isnan(x)] / f)
    return {v: np.concatenate(res[v]) if res[v] else np.array([]) for v in (0, 1)}

ZR = (("NQ 2010-18", "nq", (2010, 2018), True), ("MNQ 2019-22", "mnq", (2019, 2022), False), ("MNQ 2023-26", "mnq", (2023, 2026), False))
if __name__ == "__main__":
    t0 = time.time(); DS = {}
    for key, pfad in (("nq", "daten/nq_1m_db.parquet"), ("mnq", "daten/mnq_1m_db.parquet")):
        D, LV = laden(pfad); DS[key] = (D, setups_alle(D, LV))
    namen = sorted(set(DS["nq"][1]) | set(DS["mnq"][1])); print(f"{len(namen)} Varianten ({time.time() - t0:.0f}s)", flush=True)
    zeilen = []
    for nm in namen:
        z = {"Variante": nm}
        for zr, key, jahre, skal in ZR:
            D, S = DS[key]; r = lauf(D, S[nm], jahre, skal) if nm in S else {0: np.array([]), 1: np.array([])}
            for v, vn in ((0, "mit"), (1, "gegen")): z[f"{vn} PF {zr}"] = round(pf(r[v]), 2) if len(r[v]) else np.nan; z[f"{vn} N {zr}"] = len(r[v])
        zeilen.append(z)
    R = pd.DataFrame(zeilen); R.to_csv("nacht/r578_fvg_msnr.csv", index=False); pd.set_option("display.width", 250); pd.set_option("display.max_rows", 100)
    for vn in ("mit", "gegen"):
        pfc = [f"{vn} PF {zr}" for zr, *_ in ZR]; nc = [f"{vn} N {zr}" for zr, *_ in ZR]
        ok = (R[pfc] >= 1.10).all(axis=1) & (R[nc] >= 100).all(axis=1)
        print(f"\n{vn}: BESTANDEN {ok.sum()} von {len(R)}")
        print(R[["Variante"] + pfc + nc].assign(minPF=R[pfc].min(axis=1)).sort_values("minPF", ascending=False).to_string(index=False) if vn == "mit" else
              R[["Variante"] + pfc].assign(minPF=R[pfc].min(axis=1)).sort_values("minPF", ascending=False).head(10).to_string(index=False))
        print(f"  Median ({vn}):", R[pfc].median().round(2).to_dict())
    import re
    pfc = [f"mit PF {zr}" for zr, *_ in ZR]; nc = [f"mit N {zr}" for zr, *_ in ZR]; R["minPF"] = R[pfc].min(axis=1)
    R["tf"] = R.Variante.str.extract(r" (\d+)m ")[0].astype(int); R["Schluessel"] = R.Variante.str.replace(r" \d+m ", " Xm ", regex=True)
    ok = (R[pfc] >= 1.10).all(axis=1) & (R[nc] >= 100).all(axis=1); robust = []
    for i in np.flatnonzero(ok):
        r = R.iloc[i]; j = TFS.index(r.tf); nb = [TFS[q] for q in (j - 1, j + 1) if 0 <= q < len(TFS)]
        X = R[(R.Schluessel == r.Schluessel) & R.tf.isin(nb)]; robust.append((r.Variante, X.minPF.round(2).tolist(), bool((X.minPF >= 1.05).any())))
    print("\nVORAB Nachbar-Zeitebenen-Regel fuer Bestandene ('mit'):"); [print(f"  {v}: Nachbarn minPF {n_} -> {'ZAEHLT' if z else 'zaehlt nicht'}") for v, n_, z in robust]
    print("\nMedian minPF je Zeitebene:", R.groupby("tf").minPF.median().round(2).to_dict())
    print("Median minPF je Modell:", R.groupby(R.Variante.str[:2]).minPF.median().round(2).to_dict())
    print("Median minPF je Level-Satz:", {k: round(R[R.Variante.str.contains(k)].minPF.median(), 2) for k in ("MSNR-Tag", "MSNR-4h", "VP-Tag", "VP-Woche", "VP-Monat")})
    R.to_csv("nacht/r578_fvg_msnr.csv", index=False); print(f"Laufzeit {time.time() - t0:.0f}s")
