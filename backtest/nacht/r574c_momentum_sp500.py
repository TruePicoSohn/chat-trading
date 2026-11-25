# r574c: Aussertest der NACHTRAEGLICH aufgefallenen Teilfamilie "Vormittags-Momentum" (aus r574b) auf einem bei der Suche NICHT benutzten Markt: S&P 500.
# Daten: HistData SPXUSD 1-Minute (CFD-Ersatz, NY-Ortszeit) 2010-2026, nur voruebergehend im Scratchpad (Nutzerwunsch: keine anderen Marktdaten behalten).
# Regel (unveraendert aus r574b): um t (Schluss Minute t-1) Kurs - Eroeffnung 09:30 > k x Tages-ATR (14 RTH-Spannen, nur Vortage) -> folgen, Markt zur naechsten Minute,
#   Stop 0,25 x Tages-ATR, Ziel 2R oder 15:55. Teilfamilie: t in {10:00, 10:15, 10:30, 10:45, 11:00, 11:30} x k in {0,1..0,5} x 2 Ziele = 60 Varianten.
# Kosten MES-realistisch: 1,0 Pkt je Runde (2,48 $ Gebuehr + 2 Ticks = ~5 $) bei S&P 6.000, kursproportional (R-Grenzen 1,2..45 Pkt ebenso).
# VORAB-URTEIL: bestaetigt, wenn >= 50 % der 60 Varianten PF >= 1,05 in BEIDEN Zeitraeumen (S&P 2010-18, S&P 2019-26) haben UND der Median des schwaecheren
#   Zeitraums >= 1,05 ist. Gegenrichtung als Zufallskontrolle mit ausgegeben. Zusaetzlich (nur beschreibend) die volle 560er-Familie wie in r574b.
import sys, itertools, time, warnings; sys.path.insert(0, "nacht"); warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
exec(open("nacht/r574b_momentum_nachbarn.py").read().split("if __name__")[0])
SPX = "/tmp/claude-0/-home-user-chat-trading/753563d0-4c33-5f8a-8539-feba54a2882c/scratchpad/histdata/SPX_1m.parquet"
ZR_SP = (("S&P 2010-18", (2010, 2018)), ("S&P 2019-26", (2019, 2026)))

def lauf3(D, P, d, sd, rr, jahre):
    J = D["JAHR"]; kurs = pd.Series(D["CROH"]).groupby(J).median(); res = {0: [], 1: []}
    o_ = np.argsort(P, kind="stable"); P, d, sd = P[o_], d[o_], sd[o_]; ok = P < len(D["O"]); P, d, sd = P[ok], d[ok], sd[ok]; ref = D["C"][P - 1]
    for y in range(jahre[0], jahre[1] + 1):
        m = J[P] == y
        if m.sum() == 0: continue
        f = kurs[y] / 6000.0
        out, fi, ex = I.sim(P[m], d[m], np.ones(m.sum(), np.int64), np.zeros(m.sum()), ref[m] - d[m] * sd[m], np.full(m.sum(), rr), P[m] + 1,
                            D["O"], D["H"], D["L"], D["C"], D["MI"], D["TAG"], 1.0 * f, 955, 1.2 * f, 45.0 * f)
        for v in (0, 1): x = out[fi >= 0, v]; res[v].append(x[~np.isnan(x)] / f)
    return {v: np.concatenate(res[v]) if res[v] else np.array([]) for v in (0, 1)}

if __name__ == "__main__":
    t0 = time.time(); D, tage, T, TF = vorbereiten(SPX); print(f"S&P: {len(tage)} RTH-Tage {D['JAHR'].min()}-{D['JAHR'].max()} ({time.time() - t0:.0f}s)", flush=True)
    zeilen = []
    for (t, k, s, rr, refart) in itertools.product(ZEITEN, (0.1, 0.2, 0.3, 0.4, 0.5), (0.25, 0.5), (2.0, 0.0), ("Eroeffnung", "Vortagesschluss")):
        su = setups(D, tage, T, t, k, s, refart); z = dict(t=f"{t // 60}:{t % 60:02d}", k=k, s=s, Ziel=f"{rr:g}R" if rr else "15:55", Ref=refart)
        for zr, jahre in ZR_SP:
            r = lauf3(D, *su, rr, jahre)
            for v, vn in ((0, "mit"), (1, "gegen")): z[f"{vn} PF {zr}"] = pf(r[v]); z[f"{vn} N {zr}"] = len(r[v])
        zeilen.append(z)
    R = pd.DataFrame(zeilen).round(3); R.to_csv("nacht/r574c_momentum_sp500.csv", index=False); pd.set_option("display.width", 250)
    teil = R.t.isin(["10:00", "10:15", "10:30", "10:45", "11:00", "11:30"]) & (R.s == 0.25) & (R.Ref == "Eroeffnung")
    for vn in ("mit", "gegen"):
        pfc = [f"{vn} PF {zr}" for zr, _ in ZR_SP]; m = R[pfc].min(axis=1)
        for nm, sel in (("Teilfamilie Vormittag (60, VORAB)", teil), ("volle Familie (560, beschreibend)", np.ones(len(R), bool))):
            print(f"{vn:5s} {nm}: >= 1,05 in beiden: {100 * (m[sel] >= 1.05).mean():.0f} % | Median schwaecherer Zeitraum {m[sel].median():.2f} | "
                  f"Median je Zeitraum {R.loc[sel, pfc].median().round(2).to_dict()} | N-Median {int(R.loc[sel, f'{vn} N S&P 2010-18'].median())}/{int(R.loc[sel, f'{vn} N S&P 2019-26'].median())}")
    m = R[[f"mit PF {zr}" for zr, _ in ZR_SP]].min(axis=1)
    ok = ((m[teil] >= 1.05).mean() >= 0.5) and (m[teil].median() >= 1.05)
    print(f"\nVORAB-URTEIL Vormittags-Momentum auf S&P 500: {'BESTAETIGT' if ok else 'NICHT bestaetigt'}")
    X = R[teil].assign(minPF=m[teil]).groupby("t", sort=False)[["mit PF S&P 2010-18", "mit PF S&P 2019-26", "minPF"]].median().round(2); print(X.to_string())
