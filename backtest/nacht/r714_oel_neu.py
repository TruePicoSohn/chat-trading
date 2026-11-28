# r714: Rohoel Tagesbasis - Kalender, Raffineriemarge (3-2-1-Crack), Brent-WTI (Vorab nacht/r714_vorab.json). Rahmen wie r712.
import warnings; warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
src = open("nacht/r712_oel_tag.py").read().split('\nif __name__ == "__main__":')[0]; exec(src)
E = "/home/user/btc/eia/"


def kurve1(sheet):
    d = pd.read_excel(E + "PET_PRI_FUT_S1_D.xls", sheet_name=sheet, header=2, engine="xlrd").iloc[:, :2]; d.columns = ["datum", "c1"]
    d["datum"] = pd.to_datetime(d.datum); return d.dropna().set_index("datum").c1


def band(z, s, aus=0.5):
    """z > s -> +1, z < -s -> -1, halten bis |z| < aus."""
    pos = np.zeros(len(z)); cur = 0.0
    for t in range(len(z)):
        v = z[t]
        if not np.isfinite(v): pos[t] = 0.0; cur = 0.0; continue
        if v > s: cur = 1.0
        elif v < -s: cur = -1.0
        elif abs(v) < aus: cur = 0.0
        pos[t] = cur
    return pos


if __name__ == "__main__":
    pd.set_option("display.width", 230); pd.set_option("display.max_colwidth", 60)
    F = lade_futures(); C = lade_cot(); S = lade_spot(); pnl, roll = tagesergebnis(F); ds = pd.DatetimeIndex(F.datum); n = len(F)
    sig = pd.Series(pnl).rolling(60, min_periods=40).std().to_numpy(); preis = np.nancumsum(np.nan_to_num(pnl))
    V = {}
    # ---- Kalender
    tim = pd.Series(np.arange(n)).groupby([ds.year, ds.month]).cumcount().values + 1                 # Handelstag im Monat
    letzter = np.r_[ds.month[1:] != ds.month[:-1], True]
    nach = np.r_[letzter[1:], False]                                                                   # vorletzter Handelstag
    pos = np.zeros(n); pos[nach] = 1; pos[letzter] = 1; pos[(tim <= 2)] = 1                           # gehalten am letzten Tag und Tag 1-3
    V[("K Kalender", "Monatswechsel (letzter Tag + 3)")] = pos
    luecke = np.r_[(ds[1:] - ds[:-1]).days, 1]; wt = ds.weekday.values
    vor_feiertag = ((luecke > 1) & ~((wt == 4) & (luecke == 3))).astype(float)                         # Luecke, die nicht nur das Wochenende ist
    V[("K Kalender", "vor Feiertag long")] = np.r_[vor_feiertag[1:], 0.0]                              # gehalten AM Tag vor dem Feiertag (Entscheidung am Vortag)
    ex = np.zeros(n, bool); rj = np.flatnonzero(roll)
    for j in rj:
        ex[max(0, j - 6):j - 1] = True                                                                  # 5 Handelstage bis einschl. Verfallstag (Verfall = Rolltag - 1)
    V[("K Kalender", "Verfallswoche short")] = -ex.astype(float); V[("K Kalender", "Verfallswoche long")] = ex.astype(float)
    for w, nm in enumerate(["Mo", "Di", "Mi", "Do", "Fr"]):
        hold = np.r_[wt[1:] == w, False].astype(float)                                                  # Position zum Settlement t gilt fuer den Tag t+1
        V[("K Kalender", f"nur {nm} long")] = hold
    rn = ergebnis(np.ones(n), pnl, roll.astype(float), sig)
    dev = (ds >= DEV[0]) & (ds <= DEV[1]); mon_mittel = pd.Series(rn[dev]).groupby(ds.month[dev]).mean()
    print("Entwicklung: mittleres Tagesergebnis je Monat (R):", mon_mittel.round(3).to_dict())
    naechster = np.r_[ds.month[1:], ds.month[-1]]
    V[("K Kalender", "Jahreszeit (Monate aus Entwicklung)")] = np.sign(mon_mittel.reindex(naechster).values)
    # ---- Raffineriemarge
    G = pd.concat([kurve1("Data 2")[:"2005-12-31"], kurve1("Data 3")["2006-01-01":]]); H = kurve1("Data 4")
    crack = ((2 * G.reindex(ds).values * 42 + H.reindex(ds).values * 42 - 3 * F.c1.values) / 3)
    cr = pd.Series(crack)
    for L in (60, 120):
        z = ((cr - cr.rolling(L, min_periods=int(L * 0.7)).mean()) / cr.rolling(L, min_periods=int(L * 0.7)).std()).to_numpy()
        for s in (1.0, 1.5): V[("R Raffineriemarge", f"Marge z{L} > {s} long Rohoel")] = band(z, s)
    V[("R Raffineriemarge", "Marge-Trend 20 Tage")] = np.nan_to_num(np.sign((cr - cr.shift(20)).to_numpy()))
    # ---- Brent-WTI
    Sp = S.set_index("datum").wti; Bs = pd.read_excel(E + "PET_PRI_SPT_S1_D.xls", sheet_name="Data 1", header=2, engine="xlrd").iloc[:, [0, 2]]
    Bs.columns = ["datum", "brent"]; Bs["datum"] = pd.to_datetime(Bs.datum); Bs = Bs.dropna().set_index("datum").brent
    spr = (Bs - Sp).dropna()
    def bw(index, L, s):
        sp = spr.reindex(index).ffill(limit=3); z = ((sp - sp.rolling(L, min_periods=int(L * 0.7)).mean()) / sp.rolling(L, min_periods=int(L * 0.7)).std()).to_numpy()
        return band(z, s)
    for L in (60, 120):
        for s in (1.0, 1.5): V[("B Brent-WTI", f"Spread z{L} > {s}: WTI billig -> long")] = bw(ds, L, s)
    # ---- Auswertung
    rows = []; R = {}
    for (fam, nm), pos in V.items():
        r = ergebnis(np.nan_to_num(pos), pnl, roll.astype(float), sig); R[(fam, nm)] = r
        d = kennz(r, ds, *DEV, BL_DEV); t = kennz(r, ds, *TEST, BL_TEST)
        rows.append(dict(Familie=fam, Variante=nm, Zeit_im_Markt=f"{100 * np.mean(np.nan_to_num(pos) != 0):.0f} %", Sharpe_Dev=d["Sharpe"], Bloecke_Dev=d["Bloecke_plus"],
                         Sharpe_Test=t["Sharpe"], Bloecke_Test=t["Bloecke_plus"], Jahre_Test=t["Jahre_plus"]))
    T = pd.DataFrame(rows); T["robust_dev"] = (T.Sharpe_Dev >= 0.3) & (T.Bloecke_Dev >= 3)
    rng = np.random.default_rng(714)
    print("\n=== FAMILIENTEST (Entwicklung 1986-2005) gegen 100 zirkulaere Verschiebungen ===")
    for fam in T.Familie.unique():
        keys = [k for k in V if k[0] == fam]; echt = int(T[T.Familie == fam].robust_dev.sum()); zz = []
        for _ in range(100):
            sh = int(rng.integers(250, n - 250)); c = 0
            for k in keys:
                d = kennz(ergebnis(np.roll(np.nan_to_num(V[k]), sh), pnl, roll.astype(float), sig), ds, *DEV, BL_DEV); c += int(d["Sharpe"] >= 0.3 and d["Bloecke_plus"] >= 3)
            zz.append(c)
        zz = np.array(zz); tr = echt > np.quantile(zz, 0.95); T.loc[T.Familie == fam, "familie_traegt"] = tr
        print(f"  {fam:18s}: echt {echt} von {len(keys)} | verschoben Median {np.median(zz):.0f}, 95 % {np.quantile(zz, .95):.0f}, Max {zz.max()} -> {'TRAEGT' if tr else 'traegt nicht'}", flush=True)
    T.to_csv("nacht/r714_varianten.csv", index=False)
    print("\n=== ALLE VARIANTEN ==="); print(T.to_string(index=False))
    ref = ergebnis(signale(F, C, preis)[("F3 Trend+Carry", "Trend 60 + Carry C1-C2")], pnl, roll.astype(float), sig)
    print("\n=== AUSWAHL (vorab) ===")
    for fam in T.Familie.unique():
        X = T[(T.Familie == fam) & T.robust_dev].sort_values("Sharpe_Dev", ascending=False)
        if not len(X) or not T.loc[T.Familie == fam, "familie_traegt"].iloc[0]: print(f"  {fam}: keine Auswahl"); continue
        s = X.iloc[0]; ok = s.Sharpe_Test >= 0.3 and s.Bloecke_Test >= 2
        k = pd.DataFrame({"a": R[(fam, s.Variante)], "b": ref}).dropna().corr().iloc[0, 1]
        print(f"  {fam}: {s.Variante} | Dev {s.Sharpe_Dev} -> Test {s.Sharpe_Test} ({s.Bloecke_Test}/3, Jahre {s.Jahre_Test}) -> {'BESTANDEN' if ok else 'faellt durch'} | Korrelation zu Trend60+Carry {k:.2f}")
    # Zusatz Brent-WTI 2024-04..2026-11 mit WTI-Spot
    dS = pd.DatetimeIndex(Sp.index); pS = Sp.values; pnlS = np.r_[np.nan, np.diff(pS)]; sigS = pd.Series(pnlS).rolling(60, min_periods=40).std().to_numpy()
    print("\n=== ZUSATZ Brent-WTI 2024-04..2026-11 (WTI-Spot) ===")
    for L in (60, 120):
        for s in (1.0, 1.5):
            r = ergebnis(bw(dS, L, s), pnlS, np.zeros(len(pS)), sigS); z = kennz(r, dS, *ZUSATZ, [(2024, 2024), (2025, 2025), (2026, 2026)])
            print(f"  z{L} > {s}: Sharpe {z['Sharpe']}, Jahre {z['Jahre_plus']}")
