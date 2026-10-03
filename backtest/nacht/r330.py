# Runde 330 (Nacht-Zyklus 24): UEBERNACHT-DRIFT (Aktienindizes verdienen ueberwiegend nachts) - reine Nachtfenster auf MNQ und MES, Lucid-tauglich (flat vor 09:30).
# Einstieg 18:00 / 20:00 / 00:00 / 02:00 / 04:00, Ausstieg 03:00 / 06:00 / 08:29 / 09:29, nur long (und short als Spiegel). Filter: alle Tage / nach rotem RTH-Tag / nach gruenem /
# ueber/unter SMA20 / Montag-Nacht (So-Abend) / Freitag-Nacht ausgeschlossen. Kosten 1,74 Pkt (MNQ) bzw. 1,0 (MES). Vergleich: Tagsueber 09:30-16:00 long.
import sys, itertools; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
from rahmen304 import *
def tny(h, m=0): return ((h * 60 + m) - 1080) % 1440
rows = []
for mk in ("MNQ", "ES"):
    X = matrizen(mk); O, C = X["O"], X["C"]; S = len(C); e = X["end"]; D = X["D"]; wd = X["datum"].dayofweek.to_numpy()
    rth_rot = pd.Series(D.c < D.ro).shift(1).fillna(False).to_numpy(bool); sma = (D.c > D.c.rolling(20).mean()).shift(1).fillna(False).to_numpy(bool)
    F = {"alle Naechte": np.ones(S, bool), "nach rotem RTH-Tag": rth_rot, "nach gruenem RTH-Tag": ~rth_rot, "ueber SMA20": sma, "unter SMA20": ~sma, "Sonntagnacht (Montags-Sitzung)": wd == 0}
    for (eh, ah) in itertools.product((18, 20, 0, 2, 4), (3, 6, 8.483, 9.483)):
        i0 = tny(eh); i1 = tny(int(ah), int(round((ah % 1) * 60)))
        if i1 <= i0: continue
        r_long = (C[:, i1] - C[:, i0] if eh != 18 else C[:, i1] - O[:, 0]) - X["kost"]
        for fn, m in F.items():
            for rn, r in (("long", r_long), ("short", -(r_long + X["kost"]) - X["kost"])):
                v = r[m & np.isfinite(r)]; p_ = X["per"][m & np.isfinite(r)]
                rows.append(dict(Markt=mk, Fenster=f"{eh:02d}:00 -> {int(ah):02d}:{int(round((ah % 1) * 60)):02d}", Filter=fn, Richtung=rn, N=len(v),
                                 PF_L=round(pf(v[p_ == 0]), 2), PF_P=round(pf(v[p_ == 1]), 2), PF_T=round(pf(v[p_ == 2]), 2), Summe=round(v.sum() * X["usd"])))
    rt = (C[:, e - 1] - O[:, tny(9, 30)]) - X["kost"]; p_ = X["per"]
    rows.append(dict(Markt=mk, Fenster="TAGSUEBER 09:30 -> 16:00", Filter="alle", Richtung="long", N=S, PF_L=round(pf(rt[p_ == 0]), 2), PF_P=round(pf(rt[p_ == 1]), 2), PF_T=round(pf(rt[p_ == 2]), 2), Summe=round(np.nansum(rt) * X["usd"])))
R = pd.DataFrame(rows); R["besteht"] = (R.PF_L > 1) & (R.PF_P > 1) & (R.PF_T > 1); R.to_csv("nacht/r330_nacht.csv", index=False)
pd.set_option("display.width", 220); pd.set_option("display.max_rows", 120)
print(R.groupby(["Markt", "Richtung"]).besteht.mean().round(2))
for mk in ("MNQ", "ES"):
    Y = R[(R.Markt == mk) & (R.Filter.isin(["alle Naechte", "alle"])) & (R.Richtung == "long")]; print(f"\n{mk} alle Naechte long:"); print(Y.drop(columns=["Markt", "Filter", "Richtung"]).to_string(index=False))
    Z = R[(R.Markt == mk) & R.besteht & (R.Richtung == "long")].assign(s=lambda q: np.minimum(q.PF_L, q.PF_P)).sort_values("s", ascending=False).head(12)
    print(f"{mk} beste bestandene (long):"); print(Z.drop(columns=["Markt", "s", "besteht"]).to_string(index=False))
