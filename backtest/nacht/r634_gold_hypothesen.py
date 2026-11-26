# r634: Gold-Hypothesen (Vorab: nacht/r634_vorab.json, Commit 3389b33). NUR TICKS: 5-s-Raster aus allen HistData-Ticks (Bid/Ask) 2021-01..2026-11 (r633).
# Ausfuehrung mit echtem Bid/Ask; Signale nur aus Zeilen VOR der Einstiegszeile. Groesse 10 Unzen. Entwicklung 2021-23, Test 2024-26.
import sys, warnings; warnings.filterwarnings("ignore"); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd
exec(open("nacht/r633_gold_raster.py").read().split('if __name__ == "__main__":')[0])
t, q, n = lade(); BO, BH, BL, BC, AO, AH, AL, AC = (q[:, k].astype(np.float64) for k in range(8)); MID = (BC + AC) / 2
ny = pd.to_datetime(t, unit="s", utc=True).tz_convert("America/New_York"); sod = (ny.hour * 3600 + ny.minute * 60 + ny.second).to_numpy()
TS = (sod - 18 * 3600) % 86400                                                                        # Sekunden seit 18:00 (Handelstag-Beginn)
HT = ((ny + pd.Timedelta(hours=6)).tz_localize(None).normalize() - pd.Timestamp("2000-01-01")).days.to_numpy()   # Handelstag-Nummer
u, st = np.unique(HT, return_index=True); en = np.r_[st[1:], len(HT)]
JAHR = pd.to_datetime(u, unit="D", origin="2000-01-01").year.to_numpy(); WT = pd.to_datetime(u, unit="D", origin="2000-01-01").weekday.to_numpy()
hh = lambda h, m=0: ((h * 3600 + m * 60) - 18 * 3600) % 86400
OZ = 10.0
spanne = np.array([MID[a:b].max() - MID[a:b].min() for a, b in zip(st, en)]); ATR = np.full(len(u), np.nan)
for i in range(14, len(u)): ATR[i] = spanne[i - 14:i].mean()
print(f"Handelstage {len(u)} ({pd.to_datetime(u[0], unit='D', origin='2000-01-01').date()} .. {pd.to_datetime(u[-1], unit='D', origin='2000-01-01').date()})", flush=True)

def idx_ab(a, b, sek):
    k = a + np.searchsorted(TS[a:b], sek); return k if k < b else None

def handel(i0, side, stop, tp, ende, b):
    """Einstieg Eroeffnung Zeile i0; Ausstieg Stop/Ziel/Zeit (Eroeffnung der ersten Zeile >= ende). Rueckgabe $ je Unze."""
    e = AO[i0] if side == 1 else BO[i0]; j1 = ende if ende is not None else b
    if side == 1:
        sh = BL[i0:j1] <= stop if np.isfinite(stop) else np.zeros(j1 - i0, bool); th = BH[i0:j1] >= tp if np.isfinite(tp) else np.zeros(j1 - i0, bool)
    else:
        sh = AH[i0:j1] >= stop if np.isfinite(stop) else np.zeros(j1 - i0, bool); th = AL[i0:j1] <= tp if np.isfinite(tp) else np.zeros(j1 - i0, bool)
    ks = np.argmax(sh) if sh.any() else 10**9; kt = np.argmax(th) if th.any() else 10**9
    if ks <= kt and ks < 10**9:
        j = i0 + ks; o = BO[j] if side == 1 else AO[j]
        x = o if (j > i0 and ((side == 1 and o <= stop) or (side == -1 and o >= stop))) else stop
    elif kt < 10**9: x = tp
    else: x = (BO[j1] if side == 1 else AO[j1]) if j1 < b else (BC[b - 1] if side == 1 else AC[b - 1])
    return side * (x - e)

def h1(b_rel, w_min, modus="fade", tageslevel=False):
    z = []
    for i, (a, b) in enumerate(zip(st, en)):
        if WT[i] >= 5 or not np.isfinite(ATR[i]) or i == 0: continue
        if tageslevel:
            H, L = MID[st[i - 1]:en[i - 1]].max(), MID[st[i - 1]:en[i - 1]].min(); puf = b_rel * ATR[i]; spuf = 0.05 * ATR[i]; w0, w1, ex = hh(2), hh(12), hh(12, 30)
        else:
            k2 = idx_ab(a, b, hh(2))
            if k2 is None or k2 - a < 100: continue
            H, L = MID[a:k2].max(), MID[a:k2].min(); R = H - L; puf = b_rel * R; spuf = 0.1 * R; w0, w1, ex = hh(2), hh(11), hh(11, 30)
        i0w, i1w, iex = idx_ab(a, b, w0), idx_ab(a, b, w1), idx_ab(a, b, ex)
        if i0w is None or i1w is None: continue
        for seite in (1, -1):                                                                         # 1 = Bruch nach oben
            seg = MID[i0w:i1w]; br = seg > H + puf if seite == 1 else seg < L - puf
            if not br.any(): continue
            k = i0w + np.argmax(br)
            if modus == "mit":
                if k + 1 >= b: continue
                stop = (H + L) / 2; pnl = handel(k + 1, seite, stop, np.nan, iex, b); z.append((i, seite, pnl, handel(k + 1, -seite, 2 * (AO[k + 1] if seite == 1 else BO[k + 1]) - stop, np.nan, iex, b))); continue
            kw = k + np.searchsorted(t[k:b] - t[k], w_min * 60); kw = min(kw, i1w)
            zur = MID[k + 1:kw] < H if seite == 1 else MID[k + 1:kw] > L
            if not zur.any(): continue
            j = k + 1 + np.argmax(zur)
            if j + 1 >= b or (iex is not None and j + 1 >= iex): continue
            ext = MID[k:j + 1].max() if seite == 1 else MID[k:j + 1].min(); side = -seite
            stop = ext + spuf if side == -1 else ext - spuf
            pnl = handel(j + 1, side, stop, np.nan, iex, b)
            e = AO[j + 1] if side == 1 else BO[j + 1]; stop_g = 2 * e - stop                          # Spiegel fuer Zufallsrichtung
            z.append((i, side, pnl, handel(j + 1, -side, stop_g, np.nan, iex, b)))
    return pd.DataFrame(z, columns=["tag", "side", "usd_oz", "usd_oz_gegen"])

def h3(schwelle, gegen=False):
    z = []
    for i, (a, b) in enumerate(zip(st, en)):
        if WT[i] >= 5 or not np.isfinite(ATR[i]): continue
        k2, k8, ke = idx_ab(a, b, hh(2)), idx_ab(a, b, hh(8, 20)), idx_ab(a, b, hh(11, 30))
        if k2 is None or k8 is None or k8 - k2 < 100: continue
        R = MID[k8 - 1] - MID[k2 - 1]
        if abs(R) < schwelle * ATR[i]: continue
        side = int(np.sign(R)) * (-1 if gegen else 1); e = AO[k8] if side == 1 else BO[k8]; d = 0.5 * ATR[i]
        z.append((i, side, handel(k8, side, e - side * d, np.nan, ke, b), handel(k8, -side, (BO[k8] if side == 1 else AO[k8]) + side * d, np.nan, ke, b)))
    return pd.DataFrame(z, columns=["tag", "side", "usd_oz", "usd_oz_gegen"])

def h4(sig_ende):
    z = []
    for i, (a, b) in enumerate(zip(st, en)):
        if WT[i] >= 5: continue
        k8, k9, k12, k13 = idx_ab(a, b, hh(8, 20)), idx_ab(a, b, sig_ende), idx_ab(a, b, hh(12, 30)), idx_ab(a, b, hh(13, 30))
        if None in (k8, k9, k12, k13) or k9 - k8 < 50: continue
        R = MID[k9 - 1] - MID[k8 - 1]
        if R == 0: continue
        side = int(np.sign(R)); z.append((i, side, handel(k12, side, np.nan, np.nan, k13, b), handel(k12, -side, np.nan, np.nan, k13, b)))
    return pd.DataFrame(z, columns=["tag", "side", "usd_oz", "usd_oz_gegen"])

def h5():
    z = []
    for i, (a, b) in enumerate(zip(st, en)):
        k2 = idx_ab(a, b, hh(2))
        if k2 is None or WT[i] >= 5: continue
        z.append((i, 1, handel(a, 1, np.nan, np.nan, k2, b), handel(a, -1, np.nan, np.nan, k2, b)))
    return pd.DataFrame(z, columns=["tag", "side", "usd_oz", "usd_oz_gegen"])

def kennz(X, j0, j1, stress=0.0):
    X = X[(JAHR[X.tag] >= j0) & (JAHR[X.tag] <= j1)]; usd = (X.usd_oz.to_numpy() - stress) * OZ
    if len(X) < 5: return dict(N=len(X), PF=np.nan, Sharpe=np.nan, usd=0)
    alle = np.flatnonzero((JAHR >= j0) & (JAHR <= j1) & (WT < 5)); y = pd.Series(usd).groupby(X.tag.to_numpy()).sum().reindex(alle, fill_value=0.0)
    return dict(N=len(X), PF=round(usd[usd > 0].sum() / max(-usd[usd < 0].sum(), 1e-9), 2), Sharpe=round(y.mean() / y.std() * np.sqrt(252), 2) if y.std() > 0 else np.nan,
                usd=round(usd.sum()), Treffer=round(100 * (usd > 0).mean()))

def bewerte(name, X, nachbarn):
    E, T = kennz(X, 2021, 2023), kennz(X, 2024, 2026); Es, Tsk = kennz(X, 2021, 2023, 0.2), kennz(X, 2024, 2026, 0.2)
    jahre = {j: kennz(X, j, j)["usd"] for j in range(2021, 2027)}; plus = sum(v > 0 for v in jahre.values())
    nb = [(kennz(Y, 2021, 2023)["PF"], kennz(Y, 2024, 2026)["PF"]) for Y in nachbarn]; nb_ok = sum(1 for a, b in nb if a > 1 and b > 1)
    best = E["PF"] >= 1.15 and T["PF"] >= 1.15 and plus >= 4 and E["N"] >= 100 and T["N"] >= 100 and Es["PF"] > 1 and Tsk["PF"] > 1 and (nb_ok > len(nb) / 2 if nb else True)
    print(f"\n{name}\n  Entwicklung 21-23: {E} | Stress PF {Es['PF']}\n  Test 24-26:        {T} | Stress PF {Tsk['PF']}\n  Jahre $ (10 oz): {jahre} -> {plus}/6 plus"
          f"\n  Nachbarn PF (Entw./Test): {nb} -> {nb_ok}/{len(nb)} in beiden > 1\n  URTEIL: {'BESTANDEN' if best else 'nicht bestanden'}", flush=True)
    return dict(Hypothese=name, E_PF=E["PF"], T_PF=T["PF"], E_usd=E["usd"], T_usd=T["usd"], E_N=E["N"], T_N=T["N"], Jahre_plus=plus, Nachbarn_ok=f"{nb_ok}/{len(nb)}", bestanden=best)

if __name__ == "__main__":
    pd.set_option("display.width", 250)
    R = []
    R.append(bewerte("H1 Asien-Range-Fehlausbruch ausfaden (b 0,10, w 30)", h1(0.10, 30), [h1(0.05, 30), h1(0.20, 30), h1(0.10, 15), h1(0.10, 60)]))
    R.append(bewerte("H1b Vortages-Hoch/-Tief-Fehlausbruch ausfaden (b 0,05 ATR, w 30)", h1(0.05, 30, tageslevel=True),
                     [h1(0.02, 30, tageslevel=True), h1(0.10, 30, tageslevel=True), h1(0.05, 15, tageslevel=True), h1(0.05, 60, tageslevel=True)]))
    R.append(bewerte("H1k Kontrolle: Asien-Ausbruch MITgehen (b 0,10)", h1(0.10, 30, modus="mit"), []))
    R.append(bewerte("H3 London -> NY Fortsetzung (0,25 ATR)", h3(0.25), [h3(0.15), h3(0.35)]))
    R.append(bewerte("H3 Kontrolle Gegenrichtung (0,25 ATR)", h3(0.25, gegen=True), []))
    R.append(bewerte("H4 COMEX-Momentum 08:20-09:00 -> 12:30-13:30", h4(hh(9)), [h4(hh(8, 50)), h4(hh(9, 30))]))
    R.append(bewerte("H5 Asien-Drift long 18:00-02:00 (Beta-Kontrolle)", h5(), []))
    print("\n" + pd.DataFrame(R).to_string(index=False)); pd.DataFrame(R).to_csv("nacht/r634_gold_hypothesen.csv", index=False)
