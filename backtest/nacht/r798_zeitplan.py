#!/usr/bin/env python3
# r798 (beschreibend, Nutzerfrage 30.11.2026 "wann wuerde erste Auszahlung etc. kommen"): Zeitplan fuer Plan C aus r797
# (ab 2.000 auszahlen, aus Auszahlungen bis zu 3 weitere Challenges, max. 4 Konten). Annahmen wie r797.
# Aufruf: python3 r798_zeitplan.py <kern_plus_alle.xlsx>
import sys, pandas as pd, numpy as np
from r796_ftmo_dauer import deals, tage
from r797_ftmo_flotte import flotte, GEB

LOG = []
def q(*a):
    s = " ".join(str(x) for x in a); print(s, flush=True); LOG.append(s)

if __name__ == "__main__":
    q("r798 - Zeitplan Plan C (ab 2.000 auszahlen + bis 3 weitere Konten, max. 4), Kern-Bot V2 + 9 Regeln je 10 %, Gebuehr 540, 80 %")
    # 1) Tester 2026, Start 02.01.2026
    A = deals(sys.argv[1]); A["vorher"] = A.saldo - A.gewinn - A.komm - A.swap; A["kern"] = A.vol > 1.0
    A["geld"] = np.where(A.kern, (A.gewinn + A.komm + A.swap) * 100000.0 / A.vorher, A.gewinn + A.komm + A.swap)
    t26 = tage(A, "geld", pd.bdate_range("2026-01-02", "2026-11-27"))
    ev = []; r = flotte(t26.values, t26.index, 0, len(t26), 2000, 4, log=ev)
    q("\n== Ablauf mit dem MT5-Tester 2026 (Start 02.01.2026)")
    kum = 0.0
    for d, nr, was, betrag in ev:
        kum += betrag
        q(f"   {d.date()}  Konto {nr}: {was:32s}" + (f" {betrag:+8,.0f}  | Stand netto {kum:+9,.0f}" if betrag else ""))
    E = pd.DataFrame(ev, columns=["d", "nr", "was", "b"])
    m = E.groupby(E.d.dt.to_period("M")).b.sum()
    q("   je Monat (Auszahlungen minus Gebuehren): " + " | ".join(f"{p.strftime('%m/%y')} {v:+,.0f}" for p, v in m.items()))
    # 2) r794-Reihe 2021-26: viele Starts
    _LOG = LOG; exec(open("r789_nasdaq_kombi.py").read().split('p("r789 -')[0]); LOG = _LOG
    REG = ["D01", "D06", "D12", "D14", "D18", "D28", "D32", "D35", "D118"]
    idx = pd.DatetimeIndex(sorted(set(V2.index) | set(dat[dat >= "2021-01-04"])))
    v2 = V2.reindex(idx).fillna(0); v2 = v2[(v2.index >= "2021-01-04") & (v2.index <= "2026-11-23")]
    r9 = pd.concat([ibs_tage(s, 0.10)[0] for s in REG], axis=1).fillna(0).sum(axis=1).reindex(v2.index).fillna(0)
    reihe = v2 + r9; x = reihe.values; dt = reihe.index
    erste_f, erste_a, erste_b, vier, mon = [], [], [], [], []
    for s in pd.date_range("2021-01-01", "2024-11-01", freq="MS"):
        i0 = int(dt.searchsorted(s)); i1 = int(dt.searchsorted(s + pd.DateOffset(months=24))); ev = []
        flotte(x, dt, i0, i1, 2000, 4, log=ev); E = pd.DataFrame(ev, columns=["d", "nr", "was", "b"]); t0 = dt[i0]
        f = E[E.was.str.startswith("funded")]; a = E[E.was.str.startswith("Auszahlung")]
        erste_f.append((f.d.iloc[0] - t0).days if len(f) else np.nan)
        erste_a.append((a.d.iloc[0] - t0).days if len(a) else np.nan); erste_b.append(a.b.iloc[0] if len(a) else np.nan)
        # wann 4 Konten gleichzeitig funded
        st = {}; t4 = np.nan
        for d, nr, was, b in ev:
            if was.startswith("funded"): st[nr] = 1
            if was == "verloren": st[nr] = 0
            if sum(st.values()) >= 4: t4 = (d - t0).days; break
        vier.append(t4)
        E["m"] = ((E.d - t0).dt.days // 30.44).astype(int) + 1
        mon.append(E.groupby("m").b.sum().reindex(range(1, 25)).fillna(0).values)
    M = np.array(mon); K = M.cumsum(axis=1)
    def z(v): v = pd.Series(v).dropna(); return f"Median {v.median():.0f} Tage (schnellster {v.min():.0f}, langsamster {v.max():.0f})"
    q(f"\n== r794-Reihe 2021-26, 47 Starts (Monatsanfang 2021-01 bis 2024-11), je 24 Monate")
    q(f"   erstes Konto funded:      {z(erste_f)}")
    q(f"   erste Auszahlung:         {z(erste_a)} | Betrag Median {np.nanmedian(erste_b):,.0f} (inkl. 540 Gebuehr zurueck)")
    q(f"   4 Konten gleichzeitig funded: {z(vier)}")
    q("   Monat | Auszahlung minus Gebuehren in diesem Monat: Median (25-75 %) | Summe seit Start: Median (25-75 %)")
    for k in (1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 12, 15, 18, 21, 24):
        c = M[:, k - 1]; s = K[:, k - 1]
        q(f"   {k:5d} | {np.median(c):+9,.0f} ({np.percentile(c, 25):+8,.0f} .. {np.percentile(c, 75):+8,.0f}) | {np.median(s):+9,.0f} ({np.percentile(s, 25):+8,.0f} .. {np.percentile(s, 75):+8,.0f})")
    q(f"   Monate 7-24 im Schnitt je Monat: Median {np.median(M[:, 6:].mean(axis=1)):+,.0f} | Monate ohne Auszahlung (7-24): {100 * (M[:, 6:] <= 0).mean():.0f} %")
    open("r798_log.txt", "w").write("\n".join(LOG) + "\n")
