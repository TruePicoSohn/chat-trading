# r712: MCL/Oel auf Tagesbasis - Trend, Carry, Trend+Carry, COT (Vorab nacht/r712_vorab.json). Daten im Datenrepo /home/user/btc (eia, cftc).
import zipfile, glob, warnings; warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
KOST = 0.035
DEV = ("1986-01-01", "2005-12-31"); TEST = ("2006-01-01", "2024-04-05"); ZUSATZ = ("2024-04-08", "2026-12-31")
BL_DEV = [(1986, 1990), (1991, 1995), (1996, 2000), (2001, 2005)]; BL_TEST = [(2006, 2011), (2012, 2017), (2018, 2024)]


def lade_futures():
    d = pd.read_excel("/home/user/btc/eia/PET_PRI_FUT_S1_D.xls", sheet_name="Data 1", header=2, engine="xlrd")
    d.columns = ["datum", "c1", "c2", "c3", "c4"]; d = d.dropna(subset=["c1", "c2"]).reset_index(drop=True)
    d["datum"] = pd.to_datetime(d.datum); return d


def lade_spot():
    d = pd.read_excel("/home/user/btc/eia/PET_PRI_SPT_S1_D.xls", sheet_name="Data 1", header=2, engine="xlrd")
    d = d.iloc[:, :2]; d.columns = ["datum", "wti"]; d["datum"] = pd.to_datetime(d.datum); return d.dropna().reset_index(drop=True)


def lade_cot():
    teile = []
    for f in sorted(glob.glob("/home/user/btc/cftc/deacot*.zip")):
        z = zipfile.ZipFile(f)
        for n in z.namelist():
            with z.open(n) as fh: c = pd.read_csv(fh, low_memory=False, dtype={"CFTC Contract Market Code": str})
            c = c[c["CFTC Contract Market Code"].astype(str).str.strip() == "067651"]
            teile.append(c[["As of Date in Form YYYY-MM-DD", "Open Interest (All)", "Noncommercial Positions-Long (All)", "Noncommercial Positions-Short (All)"]])
    c = pd.concat(teile); c.columns = ["datum", "oi", "ncl", "ncs"]; c["datum"] = pd.to_datetime(c.datum)
    c = c.drop_duplicates("datum").sort_values("datum").reset_index(drop=True); c["netto"] = (c.ncl - c.ncs) / c.oi
    return c


def rolltage(datum):
    """Tag NACH dem Verfall: Verfall = 3 Handelstage vor dem 25. (bzw. vor dem letzten Handelstag vor dem 25.)."""
    ds = pd.DatetimeIndex(datum); pos = {d: i for i, d in enumerate(ds)}; roll = np.zeros(len(ds), bool)
    for (y, m), _ in pd.Series(1, index=ds).groupby([ds.year, ds.month]):
        d25 = pd.Timestamp(y, m, 25); vor = ds[ds <= d25]
        if len(vor) == 0: continue
        ref = vor[-1]; i = pos[ref] - 3                                              # 25. selbst oder letzter Handelstag davor, minus 3 Handelstage
        if 0 <= i + 1 < len(ds): roll[i + 1] = True
    return roll


def tagesergebnis(F):
    roll = rolltage(F.datum)
    c1, c2 = F.c1.values, F.c2.values
    pnl = np.r_[np.nan, np.where(roll[1:], c1[1:] - c2[:-1], c1[1:] - c1[:-1])]
    # Pruefung: an Rolltagen liegt C1(t) naeher an C2(t-1) als an C1(t-1)
    j = np.flatnonzero(roll[1:]) + 1; nah = np.abs(c1[j] - c2[j - 1]) < np.abs(c1[j] - c1[j - 1])
    print(f"Rolltage: {roll.sum()} | C1(t) naeher an C2(t-1) als an C1(t-1): {100 * nah.mean():.0f} % (Kontrolle uebrige Tage: "
          f"{100 * (np.abs(c1[1:] - c2[:-1]) < np.abs(c1[1:] - c1[:-1]))[~roll[1:]].mean():.0f} %)", flush=True)
    return pnl, roll


def ergebnis(pos, pnl, roll, sig_n):
    """pos[t] = Position fuer den Tag t+1 (Entscheidung zum Settlement t). Risikonormiert mit sig_n[t] (Std.-Abw. bis t)."""
    p = np.r_[0.0, pos[:-1]]                                                         # gehaltene Position am Tag t
    wechsel = np.abs(np.diff(np.r_[0.0, pos]))                                       # Wechsel zum Settlement t
    brutto = p * np.nan_to_num(pnl)
    kosten = 0.5 * KOST * wechsel + KOST * np.abs(p) * roll
    norm = np.r_[np.nan, sig_n[:-1]]
    return (brutto - kosten) / norm


def kennz(r, datum, von, bis, bloecke):
    m = (datum >= von) & (datum <= bis) & np.isfinite(r); x = r[m]; j = datum[m].year
    if len(x) < 50: return dict(Sharpe=np.nan, Jahr_R=np.nan, Bloecke_plus=0, Jahre_plus="-", MaxRueck_R=np.nan)
    sh = x.mean() / x.std() * np.sqrt(252) if x.std() > 0 else 0.0; eq = np.cumsum(x)
    bp = sum(x[(j >= a) & (j <= b)].sum() > 0 for a, b in bloecke); js = pd.Series(x).groupby(j).sum()
    return dict(Sharpe=round(sh, 2), Jahr_R=round(x.mean() * 252, 1), Bloecke_plus=int(bp), Jahre_plus=f"{(js > 0).sum()}/{len(js)}", MaxRueck_R=round((np.maximum.accumulate(eq) - eq).max(), 1))


def signale(F, cot, preis):
    """Positionen je Variante (Entscheidung zum Settlement t). preis = gerollter (additiver) Preis."""
    V = {}; n = len(preis)
    for L in (10, 20, 60, 120, 250):
        s = np.sign(preis - np.r_[np.full(L, np.nan), preis[:-L]])
        V[("F1 Trend", f"Trend {L} Tage long/short")] = np.nan_to_num(s)
        V[("F1 Trend", f"Trend {L} Tage nur long")] = np.nan_to_num(np.maximum(s, 0))
    for N in (20, 55):
        hi = pd.Series(preis).rolling(N).max().shift(1).to_numpy(); lo = pd.Series(preis).rolling(N).min().shift(1).to_numpy()
        hi2 = pd.Series(preis).rolling(N // 2).max().shift(1).to_numpy(); lo2 = pd.Series(preis).rolling(N // 2).min().shift(1).to_numpy()
        pos = np.zeros(n); cur = 0.0
        for t in range(n):
            if np.isnan(hi[t]): pos[t] = 0; continue
            if cur <= 0 and preis[t] > hi[t]: cur = 1.0
            elif cur >= 0 and preis[t] < lo[t]: cur = -1.0
            elif cur > 0 and preis[t] < lo2[t]: cur = 0.0
            elif cur < 0 and preis[t] > hi2[t]: cur = 0.0
            pos[t] = cur
        V[("F1 Trend", f"Donchian {N}/{N // 2}")] = pos
    if F is not None:
        for nm, spr in (("C1-C2", F.c1.values - F.c2.values), ("C1-C4", F.c1.values - F.c4.values)):
            s = np.sign(np.nan_to_num(spr))
            V[("F2 Carry", f"Carry {nm} long/short")] = s
            V[("F2 Carry", f"Carry {nm} long/flat")] = np.maximum(s, 0)
        cs = np.sign(np.nan_to_num(F.c1.values - F.c2.values))
        for L in (20, 60, 120, 250):
            s = np.nan_to_num(np.sign(preis - np.r_[np.full(L, np.nan), preis[:-L]]))
            V[("F3 Trend+Carry", f"Trend {L} + Carry C1-C2")] = np.where(s == cs, s, 0.0)
    return V


def cot_signale(datum, cot):
    """COT (Dienstag) wird Freitag veroeffentlicht -> gilt ab dem Montag danach (Settlement Montag = Entscheidung)."""
    c = cot.copy(); c["ab"] = c.datum + pd.Timedelta(days=6)                         # Dienstag + 6 = Montag
    roll = c.netto.rolling(156, min_periods=104)
    c["z"] = (c.netto - roll.mean()) / roll.std(); c["pz"] = roll.rank(pct=True); c["d4"] = c.netto.diff(4)
    idx = np.searchsorted(c.ab.values, datum.values, side="right") - 1
    def lauf(col): return np.where(idx >= 0, c[col].values[np.maximum(idx, 0)], np.nan)
    z, pz, d4 = lauf("z"), lauf("pz"), lauf("d4")
    return {("F4 COT", "konträr |z| > 1,5"): np.nan_to_num(np.where(z > 1.5, -1, np.where(z < -1.5, 1, 0))),
            ("F4 COT", "konträr Perzentil 90/10"): np.nan_to_num(np.where(pz > 0.9, -1, np.where(pz < 0.1, 1, 0))),
            ("F4 COT", "Trend 4-Wochen-Aenderung"): np.nan_to_num(np.sign(d4))}


if __name__ == "__main__":
    pd.set_option("display.width", 250); pd.set_option("display.max_colwidth", 60); pd.set_option("display.max_rows", 100)
    F = lade_futures(); S = lade_spot(); C = lade_cot()
    print(f"Futures {F.datum.iloc[0].date()}..{F.datum.iloc[-1].date()} ({len(F)} Tage), Spot bis {S.datum.iloc[-1].date()}, COT {C.datum.iloc[0].date()}..{C.datum.iloc[-1].date()} ({len(C)} Wochen)", flush=True)
    pnl, roll = tagesergebnis(F); datum = pd.DatetimeIndex(F.datum)
    preis = np.nancumsum(np.nan_to_num(pnl)); sig = pd.Series(pnl).rolling(60, min_periods=40).std().to_numpy()
    V = signale(F, C, preis); V.update(cot_signale(datum, C))
    V[("Vergleich", "Buy & Hold gerollt (nur long)")] = np.ones(len(F))
    rows = []; R = {}
    for (fam, nm), pos in V.items():
        r = ergebnis(pos, pnl, roll.astype(float), sig); R[(fam, nm)] = r
        d = kennz(r, datum, *DEV, BL_DEV); t = kennz(r, datum, *TEST, BL_TEST)
        rows.append(dict(Familie=fam, Variante=nm, **{f"{k}_Dev": v for k, v in d.items()}, **{f"{k}_Test": v for k, v in t.items()},
                         Zeit_im_Markt=f"{100 * np.mean(pos != 0):.0f} %"))
    T = pd.DataFrame(rows); T["robust_dev"] = (T.Sharpe_Dev >= 0.3) & (T.Bloecke_plus_Dev >= 3)
    # Familientest: zirkulaere Verschiebung der Signale (gleiche Verschiebung je Familie), nur Entwicklung
    rng = np.random.default_rng(712); n = len(F)
    print("\n=== FAMILIENTEST (Entwicklung 1986-2005): robuste Varianten echt vs. 100 zirkulaere Verschiebungen ===")
    for fam in [f for f in T.Familie.unique() if f != "Vergleich"]:
        keys = [k for k in V if k[0] == fam]; echt = int(T[T.Familie == fam].robust_dev.sum()); zz = []
        for _ in range(100):
            sh = int(rng.integers(250, n - 250)); c = 0
            for k in keys:
                r = ergebnis(np.roll(V[k], sh), pnl, roll.astype(float), sig); d = kennz(r, datum, *DEV, BL_DEV)
                c += int(d["Sharpe"] >= 0.3 and d["Bloecke_plus"] >= 3)
            zz.append(c)
        zz = np.array(zz); tr = echt > np.quantile(zz, 0.95)
        print(f"  {fam:15s}: echt {echt} von {len(keys)} | verschoben Median {np.median(zz):.0f}, 95 % {np.quantile(zz, .95):.0f}, Max {zz.max()} -> {'TRAEGT' if tr else 'traegt nicht'}", flush=True)
        T.loc[T.Familie == fam, "familie_traegt"] = tr
    T.to_csv("nacht/r712_varianten.csv", index=False)
    sp = ["Familie", "Variante", "Zeit_im_Markt", "Sharpe_Dev", "Bloecke_plus_Dev", "Jahre_plus_Dev", "Sharpe_Test", "Bloecke_plus_Test", "Jahre_plus_Test", "Jahr_R_Test", "MaxRueck_R_Test", "robust_dev"]
    print("\n=== ALLE VARIANTEN (Entwicklung 1986-2005 | Test 2006-2024) ===")
    print(T[sp].to_string(index=False))
    print("\n=== AUSWAHL (vorab: je tragender Familie bester Entwicklungs-Sharpe unter den robusten) ===")
    for fam in [f for f in T.Familie.unique() if f != "Vergleich"]:
        X = T[(T.Familie == fam) & T.robust_dev].sort_values("Sharpe_Dev", ascending=False)
        if not len(X) or not T.loc[T.Familie == fam, "familie_traegt"].iloc[0]: print(f"  {fam}: keine Auswahl (Familie traegt nicht oder keine robuste Variante)"); continue
        s = X.iloc[0]; ok = s.Sharpe_Test >= 0.3 and s.Bloecke_plus_Test >= 2
        print(f"  {fam}: {s.Variante} | Dev Sharpe {s.Sharpe_Dev} | Test Sharpe {s.Sharpe_Test}, Bloecke {s.Bloecke_plus_Test}/3, Jahre {s.Jahre_plus_Test} -> {'BESTANDEN' if ok else 'faellt durch'}")
    # Zusatz 2024-04..2026-11 mit WTI-Spot (nur Trend/COT): gerollter Preis = Spot (keine Rollrendite)
    Sp = S[S.datum >= "1986-01-01"].reset_index(drop=True); dS = pd.DatetimeIndex(Sp.datum); pS = Sp.wti.values
    pnlS = np.r_[np.nan, np.diff(pS)]; sigS = pd.Series(pnlS).rolling(60, min_periods=40).std().to_numpy(); VS = signale(None, C, pS); VS.update(cot_signale(dS, C))
    print("\n=== ZUSATZ 2024-04..2026-11 (WTI-Spot als Ersatz fuer den Front-Kontrakt, ohne Rollen) ===")
    zr = []
    for k, pos in VS.items():
        r = ergebnis(pos, pnlS, np.zeros(len(pS)), sigS); z = kennz(r, dS, *ZUSATZ, [(2024, 2024), (2025, 2025), (2026, 2026)])
        zr.append(dict(Familie=k[0], Variante=k[1], Sharpe=z["Sharpe"], Jahre_plus=z["Jahre_plus"], Jahr_R=z["Jahr_R"]))
    print(pd.DataFrame(zr).to_string(index=False))
    pd.DataFrame(zr).to_csv("nacht/r712_zusatz_spot.csv", index=False)
