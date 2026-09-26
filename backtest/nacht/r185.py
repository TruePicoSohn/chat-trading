# Runde 185: Kennzahlen je Baustein auf ECHTEN TICKS 2026 und Prop-Firmen: Zeit bis Bestehen / erste Auszahlung.
# Teil 1 (Ticks 2026): B, C, M, E aus r176 (tick-genau, ganzer Tag), P und Q aus r184 (Sekunden aus Ticks), A aus echten Ticks (r149, bis 12:00).
# Teil 2 (Prop): Minutenpfad des Pakets 2021-2026 (r167, Intraday-Pruefung), Start einer Eval an JEDEM Monatsanfang 2021-10..2026-03:
#   Anteil bestanden / geplatzt, Median Handelstage bis bestanden, bis 1. Auszahlung, Auszahlungen in 6 Monaten.
import sys; sys.path.insert(0, "nacht"); sys.path.insert(0, ".")
import numpy as np, pandas as pd
pf = lambda u: u[u > 0].sum() / -u[u < 0].sum() if (u < 0).any() else np.nan
def kz(nm, u, tage):
    u = np.asarray(u, float); tg = pd.Series(u).groupby(np.asarray(tage)).sum(); eq = tg.cumsum()
    return dict(Baustein=nm, Trades=len(u), Treffer=f"{(u > 0).mean():.0%}", PF=round(pf(u), 2), Summe=round(u.sum()), Je_Trade=round(u.mean(), 1),
                Max_Rueckgang=round((eq - eq.cummax()).min()), Trades_je_Monat=round(len(u) / 9, 1))
rows = []
T176 = pd.read_pickle("nacht/r176.pkl"); T176 = T176[T176.voll & (T176.tag >= "2026")]
names = {"B": "B ORB 09:30-09:45, 3R", "C": "C ORB 10:00-10:30, 2R", "M": "M Monatswechsel Long", "E": "E Eroeffnungs-Schub"}
for k, g in T176.groupby("strat"): rows.append(kz(names[k], g.usd, g.tag))
T184 = pd.read_parquet("nacht/r184_trades.parquet")
x = T184[(T184.einstieg == "PO3 Midnight Open") & T184["R:Wochen-POC-Seite"]]; v = x["3R|mit"].dropna(); rows.append(kz("P PO3 Midnight Open, 3R", v, x.tag[v.index]))
x = T184[(T184.einstieg == "BB-Squeeze 60m") & T184["R:240m-SMA50"]]; v = x["Trail 1R/1R|mit"].dropna(); rows.append(kz("Q BB-Squeeze 60m, Trail", v, x.tag[v.index]))
import re
A = open("nacht/r149.log").read().split("\n")[0]; print("A (echte Ticks 2026, aus r149):", A)
print("== Teil 1: Kennzahlen je Baustein auf ECHTEN TICKS 2026 (je 1 MNQ, 9 Monate):")
print(pd.DataFrame(rows).to_string(index=False))
# Teil 2
g = {}; exec(open("nacht/r168.py").read().split("TG = {mn")[0], g)
FIRMEN, MIX, tage_ = g["FIRMEN"], g["MIX"], g["tage"]
def ein_konto(T, R):
    ph = "eval"; bal = hoch_s = best = peak_i = 0.0; gt = 0; na = 0; tag_best = tag_aus = None; n6 = 0; start = T.index[0]
    ende6 = (pd.Timestamp(start) + pd.DateOffset(months=6)).strftime("%Y-%m-%d"); htage = 0; status = "offen"
    for tag, pnl, tief, hoch in zip(T.index, T.pnl.to_numpy(), T.tief.to_numpy(), T.hoch.to_numpy()):
        if pnl == 0 and tief == 0: continue
        htage += 1
        if R["dll"] and tief <= -R["dll"]: pnl = -R["dll"]; tief = -R["dll"]
        if R["intra"] and ph == "funded": peak_i = max(peak_i, bal + hoch); grenze = min(peak_i - R["dd"], 0.0)
        else: grenze = 100.0 if hoch_s >= R["dd"] + 100 else hoch_s - R["dd"]
        if bal + tief <= grenze: return (tag_best, tag_aus, n6, "geplatzt (Eval)" if ph == "eval" else "geplatzt (Funded)")
        bal += pnl; hoch_s = max(hoch_s, bal); best = max(best, pnl)
        if ph == "eval":
            if bal >= R["ziel"] and (R["kons"] is None or best <= R["kons"] * bal): ph = "funded"; tag_best = htage; bal = hoch_s = peak_i = 0.0; gt = 0
        else:
            gt += pnl >= max(R["gmin"], 1); frei = bal - R["puffer"]
            if gt >= R["nt"] and frei > 500:
                b = min(R["ant"] * frei, R["cap"]); bal -= b; gt = 0; na += 1
                if tag_aus is None: tag_aus = htage
                if tag <= ende6: n6 += 1
                if na >= R["maxa"]: return (tag_best, tag_aus, n6, "max. Auszahlungen")
    return (tag_best, tag_aus, n6, "laeuft")
AUSW = [("Lucid Flex 50K", "gleich", 2), ("Lucid Flex 150K", "r153-Mix", 1), ("Apex EOD 150K", "gleich", 3), ("Tradeify Select Flex 150K", "gleich", 4), ("Alpha Futures Adv 150K", "r153-Mix", 2)]
TG = {}; out = []
for fn, mn, k in AUSW:
    if mn not in TG: TG[mn] = tage_(MIX[mn])
    T = TG[mn] * k; starts = sorted(set(T.index.str[:7]))
    res = [ein_konto(T[T.index >= f"{s}-01"], FIRMEN[fn]) for s in starts if s >= "2021-10" and s <= "2026-03"]
    R_ = pd.DataFrame(res, columns=["tage_best", "tage_aus", "ausz_6m", "ende"])
    out.append(dict(Firma=fn, Groesse=f"{mn} x{k} ({sum(MIX[mn].values()) * k:.0f} Micros)", Starts=len(R_), Bestanden=f"{R_.tage_best.notna().mean():.0%}",
                    Eval_geplatzt=f"{(R_.ende == 'geplatzt (Eval)').mean():.0%}", Median_Tage_bis_bestanden=R_.tage_best.median(), Median_Tage_bis_1_Auszahlung=R_.tage_aus.median(),
                    Auszahlungen_in_6_Monaten=round(R_.ausz_6m.mean(), 1), Funded_spaeter_geplatzt=f"{(R_.ende == 'geplatzt (Funded)').mean():.0%}"))
print("\n== Teil 2: Prop-Firmen, Eval-Start an jedem Monatsanfang 10/2021-03/2026 (Minutenpfad, Intraday-Pruefung), Tage = Handelstage:")
print(pd.DataFrame(out).to_string(index=False))
