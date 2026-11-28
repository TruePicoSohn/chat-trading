# r721: Nutzer hat den Vantage-EA (Kern-Bot V2 NAS100, Zinseszins) in MT5 ueber 2026 getestet: Einlage 100.000, Netto +103.095,
# PF 1,64, Equity-Rueckgang max 20.841 (11,58 %). Abgleich mit Python: V2-Trades 2026 (r667 auf MNQ-Minuten) mit den EA-Regeln
# Risiko 2 % vom Konto je Trade, Tagessperre = geschlossener Tagesverlust >= 1 x 2 % vom Tagesanfangs-Saldo, eine Position.
# Zum Vergleich: feste 17,5 $/Pkt (FTMO-EA) und 1 %/3 % Risiko. Beschreibend, keine Optimierung.
import sys, io, contextlib, warnings; warnings.filterwarnings("ignore"); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd
m67 = {"__name__": "modul"}
with contextlib.redirect_stdout(io.StringIO()): exec(open("nacht/r667_v2_minuten_2010_2024.py").read().rsplit('if __name__ == "__main__":', 1)[0], m67)
D = m67["lade"]("daten/mnq_1m_db.parquet")
V2, _ = m67["trades"](D, dict(m67["F5"], aRange=True, aZiel=2.0), (2026, 2026), False)
TAG0 = pd.Timestamp("2000-01-01")                      # wie r707
V2 = V2.sort_values(["tag", "j_ein"]).reset_index(drop=True)
V2["datum"] = TAG0 + pd.to_timedelta(V2.tag.astype(int), unit="D")
V2 = V2[V2.datum >= "2026-01-01"]
print(f"Daten bis {V2.datum.max().date()}, Signale (vor Sperre) {len(V2)}")

def lauf(prozent=2.0, fest=None, start=100000.0, sperre_r=1.0):
    eq = start; spitze = start; dd_usd = 0.0; dd_pct = 0.0; rows = []
    for tag, G in V2.groupby("tag"):
        tag0 = eq; offen_bis = -1; geschl = []
        for r in G.itertuples():
            zu = sum(u for ja, u in geschl if ja <= r.j_ein)
            lim = 1750.0 if fest else sperre_r * prozent / 100.0 * tag0
            if zu <= -lim or r.j_ein < offen_bis: continue
            v = fest if fest else eq * prozent / 100.0 / r.R          # $ je Punkt
            u = r.pkt * v; eq += u; geschl.append((r.j_aus, u)); offen_bis = r.j_aus
            rows.append(dict(datum=G.datum.iloc[0], usd=u, r_mult=r.pkt / r.R, eq=eq))
            spitze = max(spitze, eq); dd_usd = max(dd_usd, spitze - eq); dd_pct = max(dd_pct, (spitze - eq) / spitze * 100)
    T = pd.DataFrame(rows)
    gew = T.usd[T.usd > 0].sum(); verl = -T.usd[T.usd < 0].sum()
    tag = T.groupby("datum").usd.sum(); mon = T.groupby(T.datum.dt.to_period("M")).usd.sum()
    return dict(n=len(T), gew=(T.usd > 0).sum(), pf=gew / verl, netto=eq - start, dd_usd=dd_usd, dd_pct=dd_pct,
                schlechtester_tag=tag.min(), bester_tag=tag.max(), r_summe=T.r_mult.sum(), mon=mon, T=T)

for nm, kw in (("Zinseszins 2 % (wie Vantage-EA)", dict(prozent=2.0)), ("Zinseszins 1 %", dict(prozent=1.0)),
               ("Zinseszins 3 %", dict(prozent=3.0)), ("fest 17,5 $/Pkt (FTMO-EA)", dict(fest=17.5))):
    e = lauf(**kw)
    print(f"{nm:32s}: Trades {e['n']:3d} | Gewinner {e['gew']:3d} | PF {e['pf']:.2f} | Netto {e['netto']:+9.0f} $ ({e['netto']/1000:+.1f} %) | "
          f"groesster Rueckgang {e['dd_usd']:6.0f} $ ({e['dd_pct']:.1f} %) | schlechtester Tag {e['schlechtester_tag']:+7.0f} $ | Summe R {e['r_summe']:+.1f}")
e = lauf(prozent=2.0)
print("\nMonate (Zinseszins 2 %, Start 100.000):")
for p, u in e["mon"].items(): print(f"  {p}: {u:+8.0f} $")
T = e["T"]; print(f"\nR je Trade: Mittel {T.r_mult.mean():+.3f}, Median {T.r_mult.median():+.2f}, groesster Verlust {T.r_mult.min():+.2f} R, groesster Gewinn {T.r_mult.max():+.2f} R")
# Mit 200 $ Start (Live-Plan): gleiche Prozentrechnung (ohne Mindest-Lot-Rundung)
e2 = lauf(prozent=2.0, start=200.0)
print(f"Gleiche Trades mit 200 $ Start (ohne Lot-Rundung): Ende {200 + e2['netto']:.0f} $")

# 200 $ Start mit Mindest-Lot-Regel des EA (0,01 Lot = 0,2 $/Pkt wie r718 angenommen; Mindest-Lot erlaubt bis 25 % Risiko; Konto-Stopp unter 80 $)
def lauf200(start=200.0, prozent=2.0, je_lot=0.2, cap=25.0):
    eq = start; tiefst = eq; n_ausgelassen = 0; risiken = []
    for tag, G in V2.groupby("tag"):
        tag0 = eq; offen_bis = -1; geschl = []
        for r in G.itertuples():
            if eq < 0.4 * start: return eq, tiefst, n_ausgelassen, risiken, True
            zu = sum(u for ja, u in geschl if ja <= r.j_ein)
            if zu <= -prozent / 100.0 * tag0 or r.j_ein < offen_bis: continue
            einheit = r.R * je_lot; n = int(np.floor(eq * prozent / 100.0 / einheit))
            if n < 1: n = 1 if einheit / eq * 100 <= cap else 0
            if n == 0: n_ausgelassen += 1; continue
            risiken.append(n * einheit / eq * 100); u = r.pkt * je_lot * n; eq += u; tiefst = min(tiefst, eq)
            geschl.append((r.j_aus, u)); offen_bis = r.j_aus
    return eq, tiefst, n_ausgelassen, risiken, False
eq, tiefst, aus, ris, stopp = lauf200()
print(f"200 $ Start mit Mindest-Lot (2026): Ende {eq:.0f} $ | tiefster Stand {tiefst:.0f} $ | wegen >25 % Risiko ausgelassen {aus} | "
      f"echtes Risiko je Trade Median {np.median(ris):.1f} % (max {max(ris):.1f} %) | Konto-Stopp {'JA' if stopp else 'nein'}")
