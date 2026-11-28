# r713: Horizont erweitern (Vorab nacht/r713_vorab.json): (1) Trend+Carry unveraendert auf Heizoel/Benzin/Erdgas/Propan, (2) Goldman Roll, (3) Lagerbestaende.
import warnings; warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
src = open("nacht/r712_oel_tag.py").read().split('\nif __name__ == "__main__":')[0]; exec(src)        # lade_futures, rolltage, tagesergebnis, ergebnis, kennz, signale
E = "/home/user/btc/eia/"
BL_ALL = [(1994, 1999), (2000, 2005), (2006, 2011), (2012, 2017), (2018, 2024)]


def kurve(datei, sheet):
    d = pd.read_excel(E + datei, sheet_name=sheet, header=2, engine="xlrd"); d = d.iloc[:, :5]; d.columns = ["datum", "c1", "c2", "c3", "c4"]
    d = d.dropna(subset=["c1", "c2"]).reset_index(drop=True); d["datum"] = pd.to_datetime(d.datum); return d


def roll_daten(F):
    """je Kalendermonat der Tag mit der besten Uebereinstimmung C_k(t) ~ C_{k+1}(t-1)."""
    c = F[["c1", "c2", "c3", "c4"]].values.astype(float); n = len(c); sc = np.full(n, -np.inf)
    for t in range(1, n):
        s = 0.0; m = 0
        for k in range(3):
            a, b, e = c[t, k], c[t - 1, k], c[t - 1, k + 1]
            if np.isfinite(a) and np.isfinite(b) and np.isfinite(e): s += abs(a - b) - abs(a - e); m += 1
        if m: sc[t] = s
    ds = pd.DatetimeIndex(F.datum); roll = np.zeros(n, bool)
    for _, idx in pd.Series(np.arange(n)).groupby([ds.year, ds.month]):
        i = idx.values[np.argmax(sc[idx.values])]
        if sc[i] > 0: roll[i] = True
    return roll


def pnl_aus(F, roll):
    c1, c2 = F.c1.values, F.c2.values
    return np.r_[np.nan, np.where(roll[1:], c1[1:] - c2[:-1], c1[1:] - c1[:-1])]


def ergebnis_rel(pos, pnl, roll, sig, preis, rate):
    p = np.r_[0.0, pos[:-1]]; wechsel = np.abs(np.diff(np.r_[0.0, pos]))
    kosten = 0.5 * rate * preis * wechsel + rate * preis * np.abs(p) * roll
    return (p * np.nan_to_num(pnl) - kosten) / np.r_[np.nan, sig[:-1]]


def regeln(F, preis):
    V = signale(F, None, preis)
    return {"Trend 60 + Carry C1-C2": V[("F3 Trend+Carry", "Trend 60 + Carry C1-C2")], "Carry C1-C2 long/flat": V[("F2 Carry", "Carry C1-C2 long/flat")],
            "Trend 60 long/short": V[("F1 Trend", "Trend 60 Tage long/short")], "Buy & Hold gerollt": np.ones(len(F))}


if __name__ == "__main__":
    pd.set_option("display.width", 230); pd.set_option("display.max_colwidth", 50)
    # ---------------- Teil 1
    Cr = lade_futures(); roll_regel = rolltage(Cr.datum); roll_d = roll_daten(Cr)
    j1, j2 = np.flatnonzero(roll_regel), np.flatnonzero(roll_d)
    exakt = np.isin(j1, j2).mean(); pm1 = np.mean([np.min(np.abs(j2 - j)) <= 1 for j in j1])
    print(f"Pruefung datengetriebenes Rollen an Rohoel: {len(j2)} Rolltage, gleich wie Regel {100 * exakt:.0f} %, +-1 Tag {100 * pm1:.0f} %", flush=True)
    MK = {}
    pnlC, rollC = tagesergebnis(Cr); MK["Rohoel (Referenz, r712)"] = (Cr, pnlC, rollC.astype(float), None)
    for nm, datei, sheet, rate in (("Heizoel", "PET_PRI_FUT_S1_D.xls", "Data 4", 0.0005), ("Erdgas", "NG_PRI_FUT_S1_D.xls", "Data 2", 0.001),
                                   ("Propan", "PET_PRI_FUT_S1_D.xls", "Data 5", 0.0005)):
        F = kurve(datei, sheet); r = roll_daten(F); MK[nm] = (F, pnl_aus(F, r), r.astype(float), rate)
    G1 = kurve("PET_PRI_FUT_S1_D.xls", "Data 2"); G2 = kurve("PET_PRI_FUT_S1_D.xls", "Data 3")
    G1 = G1[G1.datum < "2006-01-01"]; G2 = G2[G2.datum >= "2006-01-01"]
    r1, r2 = roll_daten(G1), roll_daten(G2); p1, p2 = pnl_aus(G1, r1), pnl_aus(G2, r2); p2[0] = np.nan
    G = pd.concat([G1, G2]).reset_index(drop=True); MK["Benzin (NYH bis 2005, RBOB ab 2006)"] = (G, np.r_[p1, p2], np.r_[r1, r2].astype(float), 0.0005)
    rows = []; NORM = {}
    for nm, (F, pnl, roll, rate) in MK.items():
        preis = np.nancumsum(np.nan_to_num(pnl)); sig = pd.Series(pnl).rolling(60, min_periods=40).std().to_numpy(); ds = pd.DatetimeIndex(F.datum)
        for rn, pos in regeln(F, preis).items():
            r = ergebnis(pos, pnl, roll, sig) if rate is None else ergebnis_rel(pos, pnl, roll, sig, F.c1.values, rate)
            NORM[(nm, rn)] = pd.Series(r, index=ds)
            a = kennz(r, ds, "1990-01-01", "2024-12-31", BL_ALL); t = kennz(r, ds, *TEST, BL_TEST)
            rows.append(dict(Markt=nm, Regel=rn, Von=ds[0].year, Bis=ds[-1].year, Sharpe_gesamt=a["Sharpe"], Jahre_plus=a["Jahre_plus"], Sharpe_2006_24=t["Sharpe"],
                             Bloecke_2006_24=t["Bloecke_plus"], MaxRueck_R=a["MaxRueck_R"]))
    T1 = pd.DataFrame(rows); T1.to_csv("nacht/r713_teil1.csv", index=False)
    print("\n=== TEIL 1: Oel-Regel unveraendert auf andere Energie-Futures (ganze Historie = Aussertest fuer diese Maerkte) ===")
    print(T1.to_string(index=False))
    andere = T1[(T1.Regel == "Trend 60 + Carry C1-C2") & ~T1.Markt.str.startswith("Rohoel")]
    print(f"Erfolg (Sharpe >= 0,3 in >= 3 von 4 anderen Maerkten): {(andere.Sharpe_gesamt >= 0.3).sum()} von {len(andere)} -> {'JA' if (andere.Sharpe_gesamt >= 0.3).sum() >= 3 else 'NEIN'}")
    for rn in ("Trend 60 + Carry C1-C2", "Carry C1-C2 long/flat"):
        D = pd.concat({m: NORM[(m, rn)] for m in MK if not m.startswith("Propan")}, axis=1)
        port = D.mean(axis=1, skipna=True)
        for von, bis in (("1994-01-01", "2005-12-31"), ("2006-01-01", "2024-04-05")):
            x = port[von:bis].dropna(); print(f"  Energie-Portfolio ({rn}, Rohoel+Heizoel+Benzin+Erdgas, gleiches Risiko) {von[:4]}-{bis[:4]}: Sharpe {x.mean() / x.std() * np.sqrt(252):.2f}, "
                                              f"Jahre plus {(x.groupby(x.index.year).sum() > 0).sum()}/{x.index.year.nunique()}")
        print("   Korrelation der Maerkte (Tage, 2006-2024):", D["2006":"2024"].corr().round(2).values[np.triu_indices(len(D.columns), 1)].tolist())
    # ---------------- Teil 2 Goldman Roll
    print("\n=== TEIL 2: Goldman Roll - Spread long C2 / short C1 ===")
    rows = []
    for nm, (F, pnl, roll, rate) in MK.items():
        if nm.startswith("Propan"): continue
        ds = pd.DatetimeIndex(F.datum); nr = pd.Series(np.arange(len(ds))).groupby([ds.year, ds.month]).cumcount().values + 1   # Handelstag im Monat
        spread = (F.c2 - F.c1).values; ende_monat = np.r_[ds.month[1:] != ds.month[:-1], True]
        for fenster in (("Haupt (Schluss Tag 4 -> Tag 9)", 4, 9), ("Neben (Monatsende -> Tag 4)", 0, 4)):
            if fenster[1] == 0 and not nm.startswith("Rohoel"): continue
            ev = []
            for i in np.flatnonzero(nr == fenster[2]):
                if fenster[1] == 4:
                    k = np.flatnonzero((np.arange(len(ds)) < i) & (nr == 4));
                    if not len(k) or ds[k[-1]].month != ds[i].month: continue
                    a = k[-1]
                else:
                    k = np.flatnonzero(ende_monat[:i]);
                    if not len(k): continue
                    a = k[-1]
                if not (np.isfinite(spread[a]) and np.isfinite(spread[i])): continue
                kost = 0.04 if rate is None else rate * F.c1.values[a]
                rel = 1.0 if rate is None else F.c1.values[a]
                ev.append((ds[i], (spread[i] - spread[a] - kost) / rel))
            E_ = pd.DataFrame(ev, columns=["datum", "netto"])
            for von, bis in ((1990, 2004), (2005, 2010), (2011, 2024)):
                x = E_[(E_.datum.dt.year >= von) & (E_.datum.dt.year <= bis)].netto
                if len(x) < 10: continue
                rows.append(dict(Markt=nm, Fenster=fenster[0], Zeitraum=f"{von}-{bis}", n=len(x), Mittel=round(x.mean(), 4), t=round(x.mean() / x.std() * np.sqrt(len(x)), 2),
                                 Treffer=f"{100 * (x > 0).mean():.0f} %", Einheit="$/bbl" if rate is None else "Anteil vom Preis"))
    T2 = pd.DataFrame(rows); T2.to_csv("nacht/r713_teil2.csv", index=False); print(T2.to_string(index=False))
    h = T2[(T2.Markt.str.startswith("Rohoel")) & (T2.Fenster.str.startswith("Haupt")) & (T2.Zeitraum == "2011-2024")]
    print(f"Erfolg (Rohoel Haupt 2011-2024 Mittel > 0 und t >= 2): {'JA' if len(h) and h.Mittel.iloc[0] > 0 and h.t.iloc[0] >= 2 else 'NEIN'}")
    # ---------------- Teil 3 Lagerbestaende
    print("\n=== TEIL 3: Lagerbestand vs. 5-Jahres-Mittel derselben Woche -> Rohoel C1 eine Woche ===")
    W = pd.read_excel(E + "WCESTUS1w.xls", sheet_name="Data 1", header=2, engine="xlrd").iloc[:, :2]; W.columns = ["woche", "bestand"]
    W = W.dropna(); W["woche"] = pd.to_datetime(W.woche); W["kw"] = W.woche.dt.isocalendar().week.values; W["jahr"] = W.woche.dt.year
    mittel = []
    for _, r in W.iterrows():
        v = W[(W.kw == r.kw) & (W.jahr < r.jahr) & (W.jahr >= r.jahr - 5)].bestand; mittel.append(v.mean() if len(v) >= 4 else np.nan)
    W["abw"] = W.bestand - np.array(mittel); W["z"] = W.abw / W.abw.rolling(156, min_periods=104).std(); W["ab"] = W.woche + pd.Timedelta(days=5)   # Freitag -> Mittwoch
    ds = pd.DatetimeIndex(Cr.datum); idx = np.searchsorted(W.ab.values, ds.values, side="right") - 1
    abw = np.where(idx >= 0, W.abw.values[np.maximum(idx, 0)], np.nan); z = np.where(idx >= 0, W.z.values[np.maximum(idx, 0)], np.nan)
    sigC = pd.Series(pnlC).rolling(60, min_periods=40).std().to_numpy(); rows = []; L3 = {}
    for vn, pos in (("Defizit long / Ueberschuss short", np.nan_to_num(-np.sign(abw))), ("nur |z| > 1", np.nan_to_num(np.where(z < -1, 1, np.where(z > 1, -1, 0))))):
        r = ergebnis(pos, pnlC, rollC.astype(float), sigC); L3[vn] = pd.Series(r, index=ds)
        d = kennz(r, ds, "1990-01-01", "2005-12-31", [(1990, 1993), (1994, 1997), (1998, 2001), (2002, 2005)]); t = kennz(r, ds, *TEST, BL_TEST)
        rows.append(dict(Variante=vn, Sharpe_Dev=d["Sharpe"], Bloecke_Dev=d["Bloecke_plus"], Sharpe_Test=t["Sharpe"], Bloecke_Test=t["Bloecke_plus"], Jahre_plus_Test=t["Jahre_plus"]))
    T3 = pd.DataFrame(rows); T3.to_csv("nacht/r713_teil3.csv", index=False); print(T3.to_string(index=False))
    h = T3.iloc[0]; print(f"Erfolg (Hauptvariante Dev und Test Sharpe >= 0,3): {'JA' if h.Sharpe_Dev >= 0.3 and h.Sharpe_Test >= 0.3 else 'NEIN'}")
    K = pd.DataFrame({"Lager": L3["Defizit long / Ueberschuss short"], "Carry long/flat": NORM[("Rohoel (Referenz, r712)", "Carry C1-C2 long/flat")],
                      "T60+Carry": NORM[("Rohoel (Referenz, r712)", "Trend 60 + Carry C1-C2")]})["1990":"2024"]
    print("Korrelation (Tage 1990-2024):"); print(K.corr().round(2).to_string())
