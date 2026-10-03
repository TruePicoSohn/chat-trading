# Runde 373: Nutzer-Idee "bis Trendende halten, Stop nachziehen, aber mit Luft zum Atmen" – Renko 4/6 (Nutzer-Auswahl in ATAS) und 12/24/adaptiv.
# Pruefung r373_renko4_vs_24.png: unser Renko 4 (klassisch, Umkehr 2 Steine) ~62 Kerzen/min vs ATAS-Bild ~45/min an ruhigerem Tag -> gleiche Bauweise.
# Ausstieg: tm 0 = festes Ziel 3/4 Steine (Vergleich) | tm 1 = Stop unter jedem neuen bestaetigten Swing-Tief (atmet mit Struktur) | tm 2 = Stop k Steine hinter bestem Kurs (k 3/5/8/12)
#   immer zusaetzlich raus beim CHoCH. Einstieg Limit im Ruecksetzer (1 Tick / 3 Steine unter Hoch). Lucid-Kosten. Auswahl Lernen (2/3) -> Test (1/3).
import sys, itertools; sys.argv = ["x"]
exec(open("nacht/r370.py").read().split("\nif __name__ == ")[0].split("BOX = (")[0])
exec(open("nacht/r373_maschine.py").read())
BOX = ("4", "6", "12", "24", "q1")
AUS = [(0, 3, 0), (0, 4, 0), (1, 0, 0), (2, 0, 3), (2, 0, 5), (2, 0, 8), (2, 0, 12)]
CFG = list(itertools.product(BOX, (5, 6), ((0, 0.0), (2, 3.0)), AUS))
def sitzung(sn):
    Z = []; liste = []
    for di, (tg, px, ts, sz, sg, ts0, te, vor) in enumerate(tage(sn)):
        liste.append(tg)
        for ci, (b, zz, (em, rr), (tm, z, k)) in enumerate(CFG):
            o = maschine_t(px, ts, box_von(b, vor), zz, em, rr, z, tm, k, 1, te)
            if len(o): Z.append(np.column_stack([np.full(len(o), ci), np.full(len(o), di), (o[:, 0] - 0.5) * 2, o[:, 7], (ts[o[:, 2].astype(int)] - ts[o[:, 1].astype(int)]) / 60000]))
    np.savez_compressed(f"nacht/r370_daten/r373_{sn}.npz", A=np.concatenate(Z), tage=np.array(liste)); print(sn, len(liste), flush=True)
if __name__ == "__main__":
    import multiprocessing as mp
    with mp.Pool(4) as pool: pool.map(sitzung, list(SITZ))
    from metriken import kennzahlen
    pd.set_option("display.width", 400); pd.set_option("display.max_rows", 400); pd.set_option("display.max_columns", 40)
    def pf(v): v = np.asarray(v); return round(v[v > 0].sum() / max(-v[v <= 0].sum(), 1e-9), 2) if len(v) else np.nan
    rows = []
    for sn in SITZ:
        z = np.load(f"nacht/r370_daten/r373_{sn}.npz"); A = z["A"]; nT = len(z["tage"]); nL = int(nT * 2 / 3)
        for ci, (b, zz, (em, rr), (tm, zs, k)) in enumerate(CFG):
            R = A[A[:, 0] == ci]; L = R[:, 1] < nL; v = R[:, 2]
            rows.append(dict(Sitzung=sn, Renko=b, Swing=zz, Einstieg="1 Tick" if em == 0 else "3 Steine", Ausstieg={0: f"Ziel {zs} Steine", 1: "Stop unter Swing (Struktur)", 2: f"Trail {k} Steine"}[tm],
                             TpT_L=round(L.sum() / nL, 1), WR_L=round((v[L] > 0).mean() * 100, 1), PF_L=pf(v[L]), PnL_L=round(v[L].sum() / nL, 1),
                             TpT_T=round((~L).sum() / (nT - nL), 1), WR_T=round((v[~L] > 0).mean() * 100, 1), PF_T=pf(v[~L]), PnL_T=round(v[~L].sum() / (nT - nL), 1),
                             Haltedauer_min=round(np.median(R[:, 4]), 1), Anteil_CHoCH=f"{(R[:, 3] == 3).mean():.0%}"))
    R = pd.DataFrame(rows); R.to_csv("nacht/r373_trail.csv", index=False)
    print("\nMedian PF Lernen | Test je Ausstieg x Renko (alle Sitzungen):")
    P = R.groupby(["Ausstieg", "Renko"]).agg(L=("PF_L", "median"), T=("PF_T", "median")); P["x"] = P.L.map("{:.2f}".format) + " | " + P["T"].map("{:.2f}".format); print(P.x.unstack().to_string())
    print("\nMedian Winrate je Ausstieg:"); print(R.groupby("Ausstieg")[["WR_L", "WR_T", "TpT_L", "Haltedauer_min"]].median().to_string())
    print("\nBeste LERN-Variante je Sitzung x Ausstieg-Art (>= 3 Trades/Tag) -> Test:")
    R["Art"] = R.Ausstieg.str.split().str[0]
    W = R[R.TpT_L >= 3].sort_values("PF_L", ascending=False).groupby(["Sitzung", "Art"]).head(1).sort_values(["Sitzung", "Art"])
    print(W.drop(columns=["Art"]).to_string(index=False))
    print("\nNur Renko 4 und 6 (Nutzer-Auswahl): beste Lern-Variante je Sitzung -> Test:")
    print(R[R.Renko.isin(["4", "6"]) & (R.TpT_L >= 3)].sort_values("PF_L", ascending=False).groupby("Sitzung").head(2).to_string(index=False))
