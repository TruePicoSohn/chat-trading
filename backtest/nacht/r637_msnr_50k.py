# r637: Malaysian SnR R&M des Nutzers mit SL 3 Ticks / TP 200 Ticks (Datei "2.8PF_mnq_sl3_ticks_tp_200_ticks") auf MNQ-TICKS (r586-Nachbau, Tick fuer Tick, Schlupf 1 Tick,
# 0,62 $/Seite wie in den Properties) - jetzt mit 50.000-$-Konto (Nutzer 26.11.: "mit 50k Account testen", "den meinte ich"): 1 Kontrakt fest wie im Pine.
# r586 bleibt unveraendert; die Einstiegszeit wird nur hier im Speicher an die Trade-Daten angehaengt (Textersetzung vor exec).
# (1) Normales 50K-Konto: Kontoverlauf. (2) Prop 50K: Verlustgrenze 2.000 $ nachlaufend auf Tagesschluss, rastet bei +2.100 ein; Bruch -> Konto verloren, neues Konto.
import sys, io, contextlib, warnings; warnings.filterwarnings("ignore"); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd
src = open("nacht/r586_msnr_rand_mitte.py").read().rsplit('if __name__ == "__main__":', 1)[0]
alt = 'pos = dict(d=o["d"], fill=fill, sl=sl, tp=tp, sid=ids[q], info=o["info"])'
assert src.count(alt) == 1, "Stelle in r586 nicht eindeutig"
src = src.replace(alt, 'pos = dict(d=o["d"], fill=fill, sl=sl, tp=tp, sid=ids[q], info=dict(o["info"], ts=int(t[kk]) // 10**9))')
g = {"__name__": "modul"}
with contextlib.redirect_stdout(io.StringIO()): exec(src, g)
I = g["I"]; D = I.lade_daten("daten/mnq_1m_db.parquet"); R = pd.read_parquet("daten/mnq_1m_db.parquet", columns=["t", "inst", "c", "c_adj"])
D["T"] = R.t.to_numpy(np.int64); D["INST"] = R.inst.to_numpy(np.int64); D["ADJ"] = (R.c_adj - R.c).to_numpy()
P = g["KONFIG"]["K2 Nutzer: SL 3 Ticks, TP 200 Ticks"]
for tf in (1, 5):
    Tr = pd.DataFrame(g["lauf"](D, P, tf=tf)); Tr["zeit"] = pd.to_datetime(Tr.ts, unit="s", utc=True).dt.tz_convert("America/New_York")
    Tr["tag"] = (Tr.zeit + pd.Timedelta(hours=6)).dt.date; Tr["usd"] = Tr.pnl * 2.0; Tr.to_csv(f"nacht/r637_trades_{tf}m.csv", index=False)
    x = Tr.usd.to_numpy(); eq = 50000 + np.cumsum(x); y = Tr.groupby("tag").usd.sum(); mon = Tr.groupby(Tr.zeit.dt.tz_localize(None).dt.to_period("M")).usd.sum()
    print(f"\n===== Chart {tf} Min: {len(Tr)} Trades ({Tr.zeit.min().date()} .. {Tr.zeit.max().date()}), Treffer {100 * (x > 0).mean():.1f} %, PF {x[x > 0].sum() / -x[x < 0].sum():.2f}")
    print(f"  Normal 50K: Ende {eq[-1]:,.0f} $ (netto {eq[-1] - 50000:+,.0f} $), tiefster Stand {eq.min():,.0f} $, Monate im Plus {(mon > 0).sum()} von {len(mon)}")
    print("  je Monat $:", {str(k): round(v) for k, v in mon.items()})
    bal = 0.0; peak = 0.0; mll = -2000.0; lock = False; verl = 0; leben = []; t0 = None; ziel = 0
    for tag, G in Tr.groupby("tag"):
        if t0 is None: t0 = tag
        bruch = False
        for u in G.usd:
            bal += u
            if bal <= mll: bruch = True; break
        if bruch:
            verl += 1; leben.append((pd.Timestamp(tag) - pd.Timestamp(t0)).days); bal = 0.0; peak = 0.0; mll = -2000.0; lock = False; t0 = tag; continue
        peak = max(peak, bal)
        if not lock:
            mll = max(mll, peak - 2000.0)
            if peak >= 2100.0: mll = 100.0; lock = True
        ziel += bal >= 3000.0
    print(f"  Prop 50K (MLL 2.000 nachlaufend): Konten verloren {verl} in {len(y)} Handelstagen, Lebensdauer Median {np.median(leben) if leben else float('nan'):.0f} Kalendertage, "
          f"Tage mit Konto >= +3.000 $ (Eval-Ziel): {ziel}", flush=True)
