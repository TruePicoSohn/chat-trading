# r703: Kern-Bot - kursproportionale Stop-Grenze statt fester 150 Pkt (Vorab nacht/r703_vorab.json, Commit aa0de28).
# Daten 2024-11-24..2026-11-23 (MNQ-Minuten, Kurse rueckgerechnet; Grenze proportional zum ROHEN Kurs des Jahres), 3 MNQ, Kosten 1,74 Pkt, eine Position, Tagessperre 600 $.
import sys, warnings; sys.path.insert(0, "nacht"); warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
src = open("nacht/r606_verbessern_ab2021.py").read().rsplit('if __name__ == "__main__":', 1)[0]
alt = '                    d = int(np.sign(mv)); R = P["aStop"] * atr\n'
assert src.count(alt) == 1
src = src.replace(alt, alt + ('                    if P.get("aRange"):\n'
                              '                        _pr = ii[(MI[ii] >= 555) & (MI[ii] < 570)]\n'
                              '                        R = (d * (C[j] - (L[_pr].min() if d == 1 else H[_pr].max()))) if len(_pr) >= 5 else np.nan\n'))
g = {"__name__": "modul"}; exec(src, g)
D, BASIS, KOST, kandidaten = g["D"], g["BASIS"], g["KOST"], g["kandidaten"]
A_, B_ = "2024-11-24", "2026-11-23"
tag_d = lambda t: (pd.Timestamp("2000-01-01") + pd.Timedelta(days=int(t))).strftime("%Y-%m-%d")
kurs = pd.Series(D["CROH"]).groupby(D["JAHR"]).median()


def angenommen(T, P):
    acc = []
    for tag, G in T.sort_values(["tag", "j_ein"]).groupby("tag"):
        of = []; an = []; n = 0
        for x in G.itertuples():
            of = [o for o in of if o.j_aus > x.j_ein]; geschl = sum(u for ja, u in an if ja <= x.j_ein)
            if geschl <= -P["limit"] or n >= P["maxT"] or of: continue
            u = x.pkt * 2 * 3; acc.append(dict(tag=tag, bot=x.bot, pkt=x.pkt, R=x.R, j_aus=x.j_aus)); of.append(x); an.append((x.j_aus, u)); n += 1
    return pd.DataFrame(acc)


def lauf(ae, grenze):
    teile = []
    for y in (2024, 2025, 2026):
        rmax = 150.0 if grenze == "150" else (1e9 if grenze == "ohne" else 0.0087 * kurs[y])
        P = dict(BASIS, eine=True, rMax=rmax, **ae); T = kandidaten(P, y, y)
        teile.append(T)
    T = pd.concat(teile); T["datum"] = T.tag.map(tag_d); T = T[(T.datum >= A_) & (T.datum <= B_)]
    return angenommen(T, dict(BASIS, eine=True))


def kennz(Z):
    Z = Z.copy(); Z["usd"] = Z.pkt * 2 * 3; Z["datum"] = Z.tag.map(tag_d)
    tage = pd.Series(0.0, index=pd.bdate_range(A_, B_).strftime("%Y-%m-%d")); tg = Z.groupby("datum").usd.sum(); tage.loc[tg.index.intersection(tage.index)] += tg[tg.index.intersection(tage.index)]
    eq = tage.cumsum(); mon = (pd.Timestamp(B_) - pd.Timestamp(A_)).days / 30.44
    pos, neg = Z.usd[Z.usd > 0].sum(), -Z.usd[Z.usd < 0].sum()
    j1 = tage[tage.index < "2025-11-24"]; j2 = tage[tage.index >= "2025-11-24"]
    sh = lambda x: x.mean() / x.std() * np.sqrt(252) if x.std() > 0 else np.nan
    return dict(Trades=len(Z), A=int((Z.bot == "A").sum()), B=int((Z.bot == "B").sum()), PF=round(pos / neg, 2), USD_Monat=round(Z.usd.sum() / mon), Sharpe=round(sh(tage), 2),
                Sharpe_J1=round(sh(j1), 2), Sharpe_J2=round(sh(j2), 2), USD_J1=round(j1.sum()), USD_J2=round(j2.sum()), MaxRueckgang=round((eq.cummax() - eq).max()))


if __name__ == "__main__":
    pd.set_option("display.width", 220)
    print("Kurs (Jahresmedian, roh):", kurs.loc[[2024, 2025, 2026]].round(0).to_dict(), "-> Grenze 0,87 %:", (0.0087 * kurs.loc[[2024, 2025, 2026]]).round(0).to_dict())
    rows = []
    for nm, ae in (("F5", {}), ("V2", dict(aRange=True))):
        for gr in ("150", "proportional", "ohne"):
            rows.append(dict(Bot=nm, Grenze=gr, **kennz(lauf(ae, gr)))); print(rows[-1], flush=True)
    R = pd.DataFrame(rows); R.to_csv("nacht/r703_stopgrenze.csv", index=False); print(); print(R.to_string(index=False))
    a, b = R[(R.Bot == "F5") & (R.Grenze == "150")].iloc[0], R[(R.Bot == "F5") & (R.Grenze == "proportional")].iloc[0]
    ok = b.Sharpe > a.Sharpe and b.USD_Monat > a.USD_Monat and b.MaxRueckgang <= 1.25 * a.MaxRueckgang and b.Sharpe_J1 >= a.Sharpe_J1 and b.Sharpe_J2 >= a.Sharpe_J2
    print(f"\nErfolg laut Vorab (F5 proportional besser als F5 150): {'JA' if ok else 'NEIN'}")
