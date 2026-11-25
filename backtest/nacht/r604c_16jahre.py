# r604c: Kern-Bot Fassung 5 auf 16 JAHREN Minutendaten (Nutzer 25.11.: "danach teste sie mit den 16 Jahre Daten" = Freigabe).
# Gleiche Logik wie der Pine-Nachbau r602 (A Eroeffnungsimpuls, B Vortages-Ausbruch bis 12:00, gleiche Richtung erlaubt, Tagessperre 600 $ nach geschlossenen Verlusten).
# Zeitraeume wie im 16-Jahre-Protokoll: NQ 2010-18 (Kosten, Stop-Grenzen und Ergebnis kursproportional auf NQ 20.000 normiert: f = Jahres-Median / 20.000),
# MNQ 2019-22, MNQ 2023-26 (ohne Normierung). Kosten streng 1,74 Pkt je Trade (x f). 3 MNQ je Bot.
import sys, warnings; sys.path.insert(0, "nacht"); warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
g = {"__name__": "modul"}; exec(open("nacht/r602_verbessern.py").read().rsplit('if __name__ == "__main__":', 1)[0], g)
pf = g["pf"]

def lade(pfad):
    K = pd.read_parquet(pfad, columns=["t", "c", "o_adj", "h_adj", "l_adj", "c_adj"])
    ny = pd.to_datetime(K.t, unit="s", utc=True).dt.tz_convert("America/New_York")
    return dict(O=K.o_adj.to_numpy(), H=K.h_adj.to_numpy(), L=K.l_adj.to_numpy(), C=K.c_adj.to_numpy(), MI=(ny.dt.hour * 60 + ny.dt.minute).to_numpy(),
                TAG=((ny.dt.tz_localize(None).dt.normalize() - pd.Timestamp("2000-01-01")) // pd.Timedelta("1D")).to_numpy(), WT=ny.dt.weekday.to_numpy(),
                JAHR=ny.dt.year.to_numpy(), CROH=K.c.to_numpy())

def trades(D, ae, jahre, skal):
    """Kandidaten ohne Kosten/Schlupf (TK=KOM=0) erzeugen, dann je Trade 1,74 Pkt x f abziehen und auf 20.000-Niveau normieren."""
    g.update({k: D[k] for k in ("O", "H", "L", "C", "MI", "TAG", "WT")}); g["TK"] = 0.0; g["KOM"] = 0.0
    kurs = pd.Series(D["CROH"]).groupby(D["JAHR"]).median(); tag_jahr = pd.Series(D["JAHR"], index=D["TAG"]).groupby(level=0).first(); out = []
    if skal:
        for y in range(jahre[0], jahre[1] + 1):
            f = kurs[y] / 20000.0; P = dict(g["BASIS"], **ae); P["rMax"] = 150.0 * f
            T = g["kandidaten"](P); T = T[T.tag.map(tag_jahr) == y].copy(); T["pkt"] = (T.pkt - 1.74 * f) / f; T["R"] = T.R / f; out.append(T)
    else:
        P = dict(g["BASIS"], **ae); T = g["kandidaten"](P); T = T[T.tag.map(tag_jahr).between(*jahre)].copy(); T["pkt"] = T.pkt - 1.74; out.append(T)
    return pd.concat(out), tag_jahr

def kennz(X, kal):
    y = X.groupby("tag").usd.sum().reindex(kal, fill_value=0.0); d = pd.Timestamp("2000-01-01") + pd.to_timedelta(kal, unit="D")
    m = pd.Series(y.values, index=d).groupby(d.strftime("%Y-%m")).sum()
    return {"Trades": len(X), "PF": round(pf(X.usd.values), 2), "$/Monat": round(m.mean()), "Monate positiv %": round(100 * (m > 0).mean()),
            "schlechtester Monat $": round(m.min()), "max. Rueckgang $": round((y.cumsum() - y.cumsum().cummax()).min()),
            "Sharpe": round(y.mean() / y.std() * np.sqrt(252), 2) if y.std() > 0 else np.nan}

if __name__ == "__main__":
    pd.set_option("display.width", 250); pd.set_option("display.max_rows", 200)
    DS = {"nq": lade("daten/nq_1m_db.parquet"), "mnq": lade("daten/mnq_1m_db.parquet")}
    ZR = (("NQ 2010-18 (normiert)", "nq", (2010, 2018), True), ("MNQ 2019-22", "mnq", (2019, 2022), False), ("MNQ 2023-26", "mnq", (2023, 2026), False))
    VAR = (("Fassung 5 (Standard)", dict(eine=False, bBis=720, limit=600.0)), ("Fassung 5, nur eine Position", dict(eine=True, bBis=720, limit=600.0)),
           ("Fassung 4", {}), ("nur A (Fassung-5-Regeln)", dict(eine=False, bBis=720, limit=600.0, nurA=True)), ("nur B (Fassung-5-Regeln)", dict(eine=False, bBis=720, limit=600.0, nurB=True)))
    zeilen = []; jahre_tab = {}
    for vn, ae in VAR:
        a2 = {k: v for k, v in ae.items() if k not in ("nurA", "nurB")}; P = dict(g["BASIS"], **a2)
        for zr, key, jahre, skal in ZR:
            D = DS[key]; T, tag_jahr = trades(D, a2, jahre, skal)
            if ae.get("nurA"): T = T[T.bot == "A"]
            if ae.get("nurB"): T = T[T.bot == "B"]
            X = g["regeln"](T, P); kal = np.array(sorted(set(int(t) for t in np.unique(D["TAG"][D["MI"] == 600]) if jahre[0] <= tag_jahr.get(t, 0) <= jahre[1])))
            zeilen.append({"Variante": vn, "Zeitraum": zr, **kennz(X, kal)})
            if vn.startswith("Fassung 5 (Standard)"):
                for y, G in X.groupby(X.tag.map(tag_jahr)): jahre_tab[y] = {"Trades": len(G), "PF": round(pf(G.usd.values), 2), "$ Jahr": round(G.usd.sum())}
            print(vn, zr, "fertig", flush=True)
    R = pd.DataFrame(zeilen); print(R.to_string(index=False)); R.to_csv("nacht/r604c_16jahre.csv", index=False)
    J = pd.DataFrame(jahre_tab).T; print("\nFassung 5 je Jahr (3 MNQ je Bot; 2010-18 auf heutiges Kursniveau normiert):"); print(J.to_string()); J.to_csv("nacht/r604c_jahre.csv")
    f5 = R[R.Variante == "Fassung 5 (Standard)"]
    print(f"\n16-JAHRE-PROTOKOLL (PF >= 1,10 in allen drei Zeitraeumen, N >= 100): {'BESTANDEN' if ((f5.PF >= 1.10) & (f5.Trades >= 100)).all() else 'NICHT bestanden'}")
