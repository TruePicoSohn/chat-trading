# r722 Teil 2: MT5-Bericht (Vantage-EA Kern V2, NAS100ft, Zinseszins 2 %, 2024-01-01..2026-11-27) gegen Python V2 (r667 auf MNQ-Minuten).
# Python mit den Lot-Regeln aus dem Bericht: 1 Lot NAS100ft = 100 $/Pkt, Schritt 0,1 Lot (abrunden), 2 % vom Konto, Mindest-Lot bis 25 %,
# Tagessperre = geschlossener Tagesverlust >= 2 % vom Tagesanfangs-Saldo, eine Position. Trade-Abgleich je Tag + Bot (A/B) + Richtung.
import sys, io, contextlib, warnings; warnings.filterwarnings("ignore"); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd
m67 = {"__name__": "modul"}
with contextlib.redirect_stdout(io.StringIO()): exec(open("nacht/r667_v2_minuten_2010_2024.py").read().rsplit('if __name__ == "__main__":', 1)[0], m67)
D = m67["lade"]("daten/mnq_1m_db.parquet")
V2, _ = m67["trades"](D, dict(m67["F5"], aRange=True, aZiel=2.0), (2024, 2026), False)
TAG0 = pd.Timestamp("2000-01-01")
V2 = V2.sort_values(["tag", "j_ein"]).reset_index(drop=True); V2["datum"] = TAG0 + pd.to_timedelta(V2.tag.astype(int), unit="D")
V2 = V2[V2.datum >= "2024-01-01"]
M = pd.read_csv("nacht/r722_mt5_trades.csv", parse_dates=["ein", "aus"])
M["datum"] = (M.ein - pd.Timedelta(hours=7)).dt.normalize()                       # Serverzeit (NY+7) -> NY-Datum
M["bot"] = np.where(M.art.str.startswith("Kern A"), "A", "B")
ENDE = min(V2.datum.max(), M.datum.max()); print(f"Python-Daten bis {V2.datum.max().date()}, MT5 bis {M.datum.max().date()} -> Vergleich bis {ENDE.date()}")
M = M[M.datum <= ENDE]

def sim(start=100000.0, prozent=2.0, je_lot=100.0, schritt=0.1, cap=25.0):
    eq = start; rows = []
    for tag, G in V2.groupby("tag"):
        tag0 = eq; offen_bis = -1; geschl = []
        for r in G.itertuples():
            zu = sum(u for ja, u in geschl if ja <= r.j_ein)
            if zu <= -prozent / 100.0 * tag0 or r.j_ein < offen_bis: continue
            lots = np.floor(eq * prozent / 100.0 / (r.R * je_lot) / schritt + 1e-9) * schritt
            if lots < schritt: lots = schritt if r.R * je_lot * schritt / eq * 100 <= cap else 0.0
            if lots == 0: continue
            u = r.pkt * je_lot * lots; eq += u; geschl.append((r.j_aus, u)); offen_bis = r.j_aus
            rows.append(dict(datum=G.datum.iloc[0], bot=r.bot, richtung=r.d, lots=lots, pkt=r.pkt, R=r.R, usd=u, saldo=eq))
    return pd.DataFrame(rows)

def kennz(T, start=100000.0):
    s = np.r_[start, T.saldo.values]; dd = (s - np.maximum.accumulate(s)); ddp = (dd / np.maximum.accumulate(s)).min() * 100
    g = T.usd[T.usd > 0].sum(); v = -T.usd[T.usd < 0].sum()
    return f"Trades {len(T):3d} | Treffer {100*(T.usd>0).mean():4.1f} % | PF {g/v:.2f} | Ende {s[-1]:9.0f} $ ({100*(s[-1]/start-1):+6.1f} %) | groesster Rueckgang {-dd.min():7.0f} $ ({-ddp:.1f} %)"

P = sim()
print("\nGANZER ZEITRAUM ab 100.000 $")
print("  MT5    :", kennz(M)); print("  Python :", kennz(P))
print("\nJE JAHR (jeweils mit Startsaldo des Jahres)")
for y in (2024, 2025, 2026):
    for nm, T in (("MT5", M), ("Python", P)):
        X = T[T.datum.dt.year == y]; vorher = T[T.datum.dt.year < y]; st = vorher.saldo.iloc[-1] if len(vorher) else 100000.0
        print(f"  {y} {nm:6s}: {kennz(X, st)}")
# Trade-Abgleich
M["key"] = M.datum.dt.strftime("%Y-%m-%d") + M.bot + M.richtung.astype(str); P["key"] = P.datum.dt.strftime("%Y-%m-%d") + P.bot + P.richtung.astype(str)
beide = set(M.key) & set(P.key); nur_m = M[~M.key.isin(beide)]; nur_p = P[~P.key.isin(beide)]
print(f"\nTRADE-ABGLEICH: gleich (Tag+Bot+Richtung) {len(beide)} | nur MT5 {len(nur_m)} | nur Python {len(nur_p)}")
J = M.merge(P, on="key", suffixes=("_m", "_p"))
J["gleich_vorzeichen"] = np.sign(J.pkt_m) == np.sign(J.pkt_p)
print(f"  bei gleichen Trades: Ergebnis gleiche Richtung (Gewinn/Verlust) {100*J.gleich_vorzeichen.mean():.0f} % | Punkte MT5 Summe {J.pkt_m.sum():+.0f} vs Python {J.pkt_p.sum():+.0f}")
print(f"  Punkte je Trade: MT5 {J.pkt_m.mean():+.1f}, Python {J.pkt_p.mean():+.1f}; Lots gleich {100*(np.isclose(J.lots_m, J.lots_p)).mean():.0f} %")
print(f"  nur MT5:    Summe {nur_m.usd.sum():+9.0f} $, Punkte {nur_m.pkt.sum():+.0f} | nach Bot {nur_m.bot.value_counts().to_dict()}")
print(f"  nur Python: Summe {nur_p.usd.sum():+9.0f} $, Punkte {nur_p.pkt.sum():+.0f} | nach Bot {nur_p.bot.value_counts().to_dict()}")
print("\n  nur MT5 (erste 25):"); print(nur_m[["datum", "art", "richtung", "lots", "pkt", "usd", "grund"]].head(25).to_string(index=False))
print("\n  nur Python (erste 25):"); print(nur_p[["datum", "bot", "richtung", "lots", "pkt", "usd"]].head(25).to_string(index=False))
# Feiertage/Halbtage: Trades im MT5, die ueber Nacht liefen
lang = M[(M.aus - M.ein).dt.total_seconds() > 7 * 3600]
print("\nMT5-Trades ueber Nacht gehalten (Boersen-Feiertag/Halbtag):"); print(lang[["ein", "aus", "art", "lots", "pkt", "usd"]].to_string(index=False))
print("  Python an diesen Tagen:", P[P.datum.isin(lang.datum)][["datum", "bot", "pkt", "usd"]].to_dict("records"))
# Anfangs-Rueckgang 2024
s = np.r_[100000.0, M.saldo.values]; i = np.argmin(s - np.maximum.accumulate(s)); iv = np.argmax(s[:i + 1])
print(f"\nGroesster Rueckgang MT5: von {s[iv]:.0f} ({M.datum.iloc[max(iv-1,0)].date()}) bis {s[i]:.0f} ({M.datum.iloc[i-1].date()})")
s2 = np.r_[100000.0, M.saldo.values]; rel = (s2 - np.maximum.accumulate(s2)) / np.maximum.accumulate(s2); i2 = np.argmin(rel)
print(f"Groesster RELATIVER Rueckgang MT5: {100*rel[i2]:.1f} % bis {M.datum.iloc[i2-1].date()} (Saldo {s2[i2]:.0f})")
print(f"Tiefster Saldo MT5: {s.min():.0f} $; Python: {min(100000.0, P.saldo.min()):.0f} $")
M[M.datum.dt.year == 2024].groupby(M.datum.dt.to_period("M")).usd.sum().pipe(lambda x: print("\nMT5 2024 je Monat:", x.round(0).to_dict()))
P[P.datum.dt.year == 2024].groupby(P.datum.dt.to_period("M")).usd.sum().pipe(lambda x: print("Python 2024 je Monat:", x.round(0).to_dict()))
