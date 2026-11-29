# r726: MT5-Bericht des Nutzers "gold bot ueber nacht" (Gold_Nacht_AltNeu_Vantage_Asien_EA, XAUUSD M1 2024-01-01..2026-11-27, 100.000, 1 % + 1 %)
# gegen Python GNF (16:25) und G2 (Longs bis 02:00) aus r724. Achtung: Bericht mit "Gewinn in Pips" -> Swap = 0, Uebernacht-Kosten fehlen -> geschaetzt.
# Aufruf: python nacht/r726_gold_nacht_mt5.py <bericht.xlsx>
import sys, io, contextlib, warnings; warnings.filterwarnings("ignore"); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd, openpyxl
rows = list(openpyxl.load_workbook(sys.argv[1], read_only=True, data_only=True).worksheets[0].iter_rows(values_only=True))
ko = next(i for i, r in enumerate(rows) if r[0] == "Orders") + 2; kt = next(i for i, r in enumerate(rows) if r[0] == "Trades") + 2
SL = {int(r[1]): float(r[7]) for r in rows[ko:kt - 2] if r[1] is not None and r[7] not in (None, "")}
out = []; offen = None
for r in rows[kt:]:
    if r[3] not in ("buy", "sell"): continue
    if r[4] == "in": offen = r
    elif r[4] == "out" and offen is not None:
        d = 1 if offen[3] == "buy" else -1; ein = float(offen[6]); sl = SL.get(int(offen[7]), np.nan)
        out.append(dict(ein=pd.Timestamp(offen[0].replace(".", "-")), aus=pd.Timestamp(r[0].replace(".", "-")), dir=d, lots=float(offen[5]), p_ein=ein,
                        p_aus=float(r[6]), sl=sl, usd=float(r[10]), swap=float(r[9] or 0), saldo=float(r[11]), teile=offen[12]))
        offen = None
M = pd.DataFrame(out); M["datum"] = (M.ein - pd.Timedelta(hours=7)).dt.normalize()          # Server = NY + 7
M["R"] = M.dir * (M.p_aus - M.p_ein) / (M.p_ein - M.sl).abs(); M["nacht"] = (M.aus - M.ein).dt.total_seconds() > 9 * 3600
M["einh"] = np.where(M.teile.str.contains("NEU") & M.teile.str.contains("ALT"), 2.0, 1.0)
print(f"MT5: {len(M)} Trades, Netto {M.usd.sum():+.0f}, Swap im Bericht {M.swap.sum():.0f} (Gewinn in Pips -> kein Swap), ueber Nacht gehalten {M.nacht.sum()} (alle long: {bool((M[M.nacht].dir > 0).all())})")
# Uebernacht-Kosten schaetzen: 0,015 % vom Kurs je Nacht (Mittwochnacht dreifach), 100 oz je Lot
wt = (M.ein - pd.Timedelta(hours=7)).dt.weekday; faktor = np.where(wt == 2, 3.0, 1.0)
kost = (M.nacht * M.lots * 100 * M.p_ein * 0.00015 * faktor).sum()
print(f"geschaetzte Swap-Kosten: {kost:,.0f} $ (Stress x2: {2*kost:,.0f} $) bei Netto {M.usd.sum():,.0f} $")
# Python GNF / G2 je Tag (in R je Einheit) 2024-2026
src = open("nacht/r724_gold_live.py").read(); exec(src[:src.index("B = BLOECKE")])
def r_je_tag(art):
    z = []
    for i in I:
        sd = int(np.sign(rr[i])); ein = MO[e[i]]; stop = 0.5 * atrv[i]; st = ein - sd * stop
        aus, gest = weg(e[i], x[i], sd, st); g = sd * (aus - ein); kosten = 0.42; nacht = False
        if art == "G2" and (not gest) and wt_[i] <= 3 and k2[i] > x[i] and sd > 0:
            aus2, _ = weg(x[i], k2[i], sd, st); g = sd * (aus2 - ein); kosten += 0.00015 * MO[x[i]]; nacht = True
        z.append(dict(datum=pd.Timestamp("2000-01-01") + pd.Timedelta(days=int(T.d.values[i] + d0)), dir=sd, R=(g - kosten) / stop, nacht=nacht, einh=2.0 if q[i] > 0.75 else 1.0))
    return pd.DataFrame(z)
wt_ = wt_py = WT_TAG[T.d.values]
P1, P2 = r_je_tag("GNF"), r_je_tag("G2")
P1 = P1[(P1.datum >= "2024-01-01") & (P1.datum <= M.datum.max())]; P2 = P2[(P2.datum >= "2024-01-01") & (P2.datum <= M.datum.max())]
J = M.merge(P2, on="datum", suffixes=("_m", "_p")).merge(P1[["datum", "R"]].rename(columns={"R": "R_gnf"}), on="datum")
print(f"\nPython-Tage 2024-{M.datum.max().date()}: GNF {len(P1)}, MT5 {len(M)}; gleiche Tage {len(J)}, davon gleiche Richtung {int((J.dir_m == J.dir_p).sum())}")
print(f"  Ausgang gleich (Gewinn/Verlust): {100*(np.sign(J.R_m) == np.sign(J.R_p)).mean():.0f} % | ueber Nacht gehalten: MT5 {int(J.nacht_m.sum())}, Python {int(J.nacht_p.sum())}, beide {int((J.nacht_m & J.nacht_p).sum())}")
for nm, col in (("MT5 (ueber Nacht)", "R_m"), ("Python G2 (ueber Nacht)", "R_p"), ("Python GNF (16:25)", "R_gnf")):
    v = (J[col] * J.einh_m).values; print(f"  {nm:24s}: Summe {v.sum():+6.1f} R (Einheiten gewichtet), PF {v[v>0].sum()/-v[v<0].sum():.2f}")
nur_m = M[~M.datum.isin(J.datum)]; nur_p = P2[~P2.datum.isin(J.datum)]
print(f"  nur MT5: {len(nur_m)} Trades ({nur_m.R.sum():+.1f} R) | nur Python: {len(nur_p)} Tage ({nur_p.R.sum():+.1f} R)")
# Anteil der Uebernacht-Haltung am MT5-Ergebnis (Python-Differenz G2 - GNF an den gehaltenen Tagen, in $ mit MT5-Lots)
H = J[J.nacht_m]; stop_usd = (H.p_ein - H.sl).abs() * H.lots * 100
print(f"  Beitrag des Haltens bis 02:00 (Python G2-GNF an den MT5-Nachttagen, mit MT5-Groesse): {((H.R_p - H.R_gnf) * stop_usd).sum():+,.0f} $")
for y in (2024, 2025, 2026):
    X = M[M.datum.dt.year == y]; print(f"  MT5 {y}: {len(X)} Trades, {X.usd.sum():+,.0f} $, davon Nacht-Trades {int(X.nacht.sum())}")
