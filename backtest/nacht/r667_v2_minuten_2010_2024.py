# r667: Vorab nacht/r667_vorab.json (Commit f73d2d1). V2 (A-Stop an der Gegenseite der Vor-Eroeffnungs-Range 09:15-09:29) gegen Fassung 5
# auf Minutendaten 2010-06..2024-11-24 (NQ 2010-18 normiert wie r604c, MNQ 2019-24). Nutzer-Freigabe nur fuer diese Frage. r602-Code im Speicher gepatcht.
import sys, warnings; sys.path.insert(0, "nacht"); warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
src = open("nacht/r602_verbessern.py").read().rsplit('if __name__ == "__main__":', 1)[0]
alt = '                    d = int(np.sign(mv)); R = P["aStop"] * atr\n'
assert src.count(alt) == 1
neu = alt + ('                    if P.get("aRange"):\n'
             '                        _pr = ii[(MI[ii] >= 555) & (MI[ii] < 570)]\n'
             '                        R = (d * (C[j] - (L[_pr].min() if d == 1 else H[_pr].max()))) if len(_pr) >= 5 else np.nan\n')
src = src.replace(alt, neu); g = {"__name__": "modul"}; exec(src, g); pf = g["pf"]
ENDE = (pd.Timestamp("2024-11-24") - pd.Timestamp("2000-01-01")).days
F5 = dict(eine=True, bBis=720, limit=600.0)

def lade(pfad):                                                   # wie r604c
    K = pd.read_parquet(pfad, columns=["t", "c", "o_adj", "h_adj", "l_adj", "c_adj"])
    ny = pd.to_datetime(K.t, unit="s", utc=True).dt.tz_convert("America/New_York")
    return dict(O=K.o_adj.to_numpy(), H=K.h_adj.to_numpy(), L=K.l_adj.to_numpy(), C=K.c_adj.to_numpy(), MI=(ny.dt.hour * 60 + ny.dt.minute).to_numpy(),
                TAG=((ny.dt.tz_localize(None).dt.normalize() - pd.Timestamp("2000-01-01")) // pd.Timedelta("1D")).to_numpy(), WT=ny.dt.weekday.to_numpy(),
                JAHR=ny.dt.year.to_numpy(), CROH=K.c.to_numpy())

def trades(D, ae, jahre, skal):                                   # wie r604c: Kandidaten ohne Kosten, dann 1,74 Pkt x f, normiert
    g.update({k: D[k] for k in ("O", "H", "L", "C", "MI", "TAG", "WT")}); g["TK"] = 0.0; g["KOM"] = 0.0
    kurs = pd.Series(D["CROH"]).groupby(D["JAHR"]).median(); tag_jahr = pd.Series(D["JAHR"], index=D["TAG"]).groupby(level=0).first(); out = []
    if skal:
        for y in range(jahre[0], jahre[1] + 1):
            f = kurs[y] / 20000.0; P = dict(g["BASIS"], **ae); P["rMax"] = 150.0 * f
            T = g["kandidaten"](P); T = T[T.tag.map(tag_jahr) == y].copy(); T["pkt"] = (T.pkt - 1.74 * f) / f; T["R"] = T.R / f; out.append(T)
    else:
        P = dict(g["BASIS"], **ae); T = g["kandidaten"](P); T = T[T.tag.map(tag_jahr).between(*jahre)].copy(); T["pkt"] = T.pkt - 1.74; out.append(T)
    return pd.concat(out), tag_jahr

def tagesreihe(D, ae, jahre, skal, bis=None):
    T, tag_jahr = trades(D, ae, jahre, skal); P = dict(g["BASIS"], **ae)
    kal = np.array(sorted(set(int(t) for t in np.unique(D["TAG"][D["MI"] == 600]) if jahre[0] <= tag_jahr.get(t, 0) <= jahre[1])))
    if bis is not None: kal = kal[kal <= bis]; T = T[T.tag <= bis]
    X = g["regeln"](T, P); return X.groupby("tag").usd.sum().reindex(kal, fill_value=0.0), X

sh = lambda y: y.mean() / y.std() * np.sqrt(252) if y.std() > 0 else np.nan
dd = lambda y: float((y.cumsum().cummax() - y.cumsum()).max())

if __name__ == "__main__":
    pd.set_option("display.width", 250)
    DS = {"nq": lade("daten/nq_1m_db.parquet"), "mnq": lade("daten/mnq_1m_db.parquet")}
    # Selbsttest gegen r604c
    for nm, key, j, sk in (("NQ 2010-18", "nq", (2010, 2018), True), ("MNQ 2019-22", "mnq", (2019, 2022), False)):
        y, X = tagesreihe(DS[key], F5, j, sk); print(f"Selbsttest F5 {nm}: Trades {len(X)}, PF {pf(X.usd.values):.2f}, Sharpe {sh(y):.2f}")
    VAR = {"F5": F5, "V2": dict(F5, aRange=True, aZiel=2.0), "V2 Ziel 1,5R": dict(F5, aRange=True, aZiel=1.5), "V2 Ziel 2,5R": dict(F5, aRange=True, aZiel=2.5)}
    BL = (("2010-12", "nq", (2010, 2012), True), ("2013-15", "nq", (2013, 2015), True), ("2016-18", "nq", (2016, 2018), True),
          ("2019-21", "mnq", (2019, 2021), False), ("2022-24", "mnq", (2022, 2024), False))
    Y = {}; zeilen = []; jahre = []
    for vn, ae in VAR.items():
        teile = []
        for bn, key, j, sk in BL:
            y, X = tagesreihe(DS[key], ae, j, sk, bis=ENDE); teile.append(y)
            zeilen.append(dict(Variante=vn, Block=bn, Trades=len(X), PF=round(pf(X.usd.values), 2), Sharpe=round(sh(y), 2),
                               USD_Monat=round(y.sum() / (len(y) / 21)), Rueckgang=round(dd(y)), A_Trades=int((X.bot == "A").sum()), A_USD=round(X[X.bot == "A"].usd.sum())))
        Y[vn] = pd.concat(teile)
        d_ = pd.Timestamp("2000-01-01") + pd.to_timedelta(Y[vn].index, unit="D")
        jahre.append(pd.Series(Y[vn].values, index=d_).groupby(d_.year).sum().rename(vn))
    Z = pd.DataFrame(zeilen); print("\n" + Z.to_string(index=False)); Z.to_csv("nacht/r667_bloecke.csv", index=False)
    J = pd.concat(jahre, axis=1).round(0); print("\nJe Jahr $ (3 MNQ; 2010-18 normiert):\n" + J.to_string()); J.to_csv("nacht/r667_jahre.csv")
    print("\nGESAMT 2010-06..2024-11-24:")
    for vn, y in Y.items(): print(f"  {vn}: Sharpe {sh(y):.2f}, $/Monat {y.sum() / (len(y) / 21):+.0f}, groesster Rueckgang {dd(y):.0f} $, Jahre V2 besser: "
                                  f"{int((J[vn] > J['F5']).sum()) if vn != 'F5' else '-'}/{len(J)}")
    b5 = Z[Z.Variante == "F5"].set_index("Block").Sharpe; b2 = Z[Z.Variante == "V2"].set_index("Block").Sharpe
    c1 = sh(Y["V2"]) > sh(Y["F5"]); c2 = int((b2 > b5).sum()); c3 = all(sh(Y[v]) >= sh(Y["F5"]) for v in ("V2 Ziel 1,5R", "V2 Ziel 2,5R")); c4 = dd(Y["V2"]) <= 1.25 * dd(Y["F5"])
    print(f"\nURTEIL: (1) Sharpe gesamt hoeher {c1} | (2) Bloecke besser {c2}/5 (noetig 4) | (3) Nachbarn >= F5 {c3} | (4) Rueckgang <= 125 % {c4} "
          f"-> {'V2 WIRD STANDARD' if (c1 and c2 >= 4 and c3 and c4) else 'F5 BLEIBT'}")
