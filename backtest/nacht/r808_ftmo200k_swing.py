#!/usr/bin/env python3
# r808 (beschreibend, Investor: EIN FTMO 200K Swing): Kopie von r800 mit max. 1 Konto; alle FTMO-Regeln sind Prozent -> 200K = 100K-Rechnung x 2.
# r800-Kopf (Original), Nutzerfrage 30.11.2026 "mit allen Bots, also BTC, USDJPY, Gold etc."): Zeitplan erste Auszahlung und
# Plan C (ab 2.000 auszahlen, aus Auszahlungen bis 3 weitere Challenges, max. 4 Konten) fuer
#   (1) Nasdaq-V2 + 9 Regeln (wie r798), (2) FTMO-Plan r770 = Nasdaq-V2 1,25 % + Gold 0,625 % je Teil + BTC 0,625 % + USDJPY Monatsletzter 3 %,
#   (3) r770 + 9 Regeln je 10 %. Tagessummen (nicht die strenge Reihenfolge innerhalb des Tages wie r770), Annahmen wie r797.
import os, io, sys, contextlib, warnings
import pandas as pd, numpy as np
warnings.filterwarnings("ignore")
from r797_ftmo_flotte import flotte

LOG = []
def q(*a):
    s = " ".join(str(x) for x in a); print(s, flush=True); LOG.append(s)

def auswertung(reihe, nm):
    x = reihe.values; dt = reihe.index
    mon = reihe.groupby(reihe.index.to_period("M")).sum()
    f1, a1, b1, v4, MM, n12, n24, verl = [], [], [], [], [], [], [], []
    for s in pd.date_range("2021-01-01", "2024-11-01", freq="MS"):
        i0 = int(dt.searchsorted(s)); i24 = int(dt.searchsorted(s + pd.DateOffset(months=24))); ev = []
        r = flotte(x, dt, i0, i24, 2000, 1, log=ev); n24.append(r["netto"]); verl.append(r["verl"])
        n12.append(flotte(x, dt, i0, int(dt.searchsorted(s + pd.DateOffset(months=12))), 2000, 1)["netto"])
        E = pd.DataFrame(ev, columns=["d", "nr", "was", "b"]); t0 = dt[i0]
        f = E[E.was.str.startswith("funded")]; a = E[E.was.str.startswith("Auszahlung")]
        f1.append((f.d.iloc[0] - t0).days if len(f) else np.nan)
        a1.append((a.d.iloc[0] - t0).days if len(a) else np.nan); b1.append(a.b.iloc[0] if len(a) else np.nan)
        st = {}; t4 = np.nan
        for d, nr, w, b in ev:
            if w.startswith("funded"): st[nr] = 1
            if w == "verloren": st[nr] = 0
            if sum(st.values()) >= 4: t4 = (d - t0).days; break
        v4.append(t4)
        E["m"] = ((E.d - t0).dt.days // 30.44).astype(int) + 1
        MM.append(E.groupby("m").b.sum().reindex(range(1, 25)).fillna(0).values)
    M = 2 * np.array(MM); K = M.cumsum(axis=1); n12 = [2 * v for v in n12]; n24 = [2 * v for v in n24]; b1 = [2 * v for v in b1]   # 200K = x2
    md = lambda v: f"{np.nanmedian(v) / 30.44:4.1f} Mon. ({np.nanmin(v) / 30.44:.1f}-{np.nanmax(v) / 30.44:.1f})"
    q(f"\n  {nm}: {2 * mon.mean():+,.0f} $/Monat ohne Prop-Regeln (200K), schlechtester Tag {2 * reihe.min():+,.0f}, Monate plus {(mon > 0).mean():.0%}")
    q(f"    1. Konto funded {md(f1)} | 1. Auszahlung {md(a1)}, Betrag Median {np.nanmedian(b1):,.0f} ")
    q(f"    Summe netto nach Monat:  " + " | ".join(f"{k}: {np.median(K[:, k - 1]):+,.0f}" for k in (3, 4, 5, 6, 9, 12, 18, 24)))
    q(f"    12 Monate netto Median {np.median(n12):+,.0f} (schlechtester {min(n12):+,.0f}) | 24 Monate {np.median(n24):+,.0f} (schlechtester {min(n24):+,.0f})"
      f" | Konto in 24 M verloren (neu gekauft) {np.mean(verl):.2f}x | Monate 13-24 je Monat Median {np.median(M[:, 12:].mean(axis=1)):+,.0f}")

if __name__ == "__main__":
    hier = os.getcwd()
    # Nasdaq-V2 + 9 Regeln (r789/r794)
    _LOG = LOG; exec(open("r789_nasdaq_kombi.py").read().split('p("r789 -')[0]); LOG = _LOG
    REG = ["D01", "D06", "D12", "D14", "D18", "D28", "D32", "D35", "D118"]
    r9 = pd.concat([ibs_tage(s, 0.10)[0] for s in REG], axis=1).fillna(0).sum(axis=1)
    idx = pd.DatetimeIndex(sorted(set(V2.index) | set(dat[dat >= "2021-01-04"])))
    v2 = V2.reindex(idx).fillna(0); v2 = v2[(v2.index >= "2021-01-04") & (v2.index <= "2026-11-23")]
    # FTMO-Plan r770 (Tagesergebnis je Bot)
    os.chdir(".."); src = open("nacht/r770_plan_final.py").read()
    g = {"__name__": "modul"}
    with contextlib.redirect_stdout(io.StringIO()):
        exec(src[:src.index("# ---------------------------------------------------------------- 2)")], g)
    os.chdir(hier)
    tb = g["tag_bot"].copy(); tb.index = pd.DatetimeIndex(tb.index).normalize()
    alle_idx = pd.DatetimeIndex(sorted(set(tb.index) | set(v2.index)))
    alle_idx = alle_idx[(alle_idx >= "2021-01-04") & (alle_idx <= "2026-11-23")]
    plan = tb.sum(axis=1).reindex(alle_idx).fillna(0); r9a = r9.reindex(alle_idx).fillna(0); v2a = v2.reindex(alle_idx).fillna(0)
    q("r808 - EIN FTMO 200K Swing-Konto (Gebuehr 1.080, 80 % Anteil, Auszahlung ab 4.000 alle 14 Tage, nach Verlust neu kaufen) | 47 Starts 2021-01..2024-11, je 24 Monate")
    q(f"   Kontrolle Nasdaq-Teil r770 vs. V2 r789: Summe {tb['Nasdaq'].sum():,.0f} vs. {v2.sum():,.0f}")
    auswertung(plan, "(2) Alle Bots (Nasdaq-V2 + Gold + BTC + USDJPY, FTMO-Plan r770)")
    auswertung(plan + r9a, "(3) Alle Bots + 9 Regeln")
    open("r808_log.txt", "w").write("\n".join(LOG) + "\n")
