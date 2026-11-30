#!/usr/bin/env python3
# r796 (beschreibend, Nutzerfrage 30.11.2026 "wie lange im Durchschnitt bis funded"): FTMO 100K 2-Step (Swing)
#   Phase 1 +10.000, Phase 2 +5.000, Tagesverlust max. 5.000, Gesamtverlust max. 10.000 (statisch), mind. 4 Handelstage je Phase,
#   keine Zeitgrenze. Gleitender Start an JEDEM Handelstag; nach bestandener Phase 1 startet Phase 2 einen Tag spaeter.
# Quellen:
#   (a) MT5-Tester des Nutzers 2026-01-01..2026-11-27 (Vantage NAS100ft, echte Ticks):
#       - nur die 9 Rueckkauf-Regeln (Bericht "Gewinn in Pips" -> /100 = Geld),
#       - Kern-Bot V2 (1,25 %) + 9 Regeln je 10 % (Bericht in EUR). Kern-Gewinne auf 100.000 zurueckgerechnet (Zinseszins raus).
#       Nur geschlossene Trades, Tag = Schlusstag (Serverzeit) -> offene Verluste ueber Nacht sind NICHT im Tagesverlust.
#   (b) r794-Tagesreihen 2021-01..2026-11 (Bewertung 16:00 NY inkl. offener Positionen, CFD-Kosten inkl. Haltekosten).
# Aufruf: python3 r796_ftmo_dauer.py <nur_9_regeln.xlsx> <kern_plus_alle.xlsx>
import sys, pandas as pd, numpy as np

LOG = []
def q(*a):
    s = " ".join(str(x) for x in a); print(s, flush=True); LOG.append(s)

def deals(pfad):
    d = pd.read_excel(pfad, header=None)
    k = [i for i in range(len(d)) if str(d.iloc[i, 0]).strip() in ("Trades", "Deals")][-1]
    D = d.iloc[k + 2:].copy()
    D.columns = ["zeit", "deal", "sym", "typ", "richtung", "vol", "preis", "auftrag", "komm", "swap", "gewinn", "saldo", "kommentar"]
    D = D[D.zeit.notna() & D.richtung.isin(["in", "out"])].copy()
    D["zeit"] = pd.to_datetime(D.zeit, format="%Y.%m.%d %H:%M:%S")
    for c in ["vol", "komm", "swap", "gewinn", "saldo"]:
        D[c] = pd.to_numeric(D[c].astype(str).str.replace(" ", ""), errors="coerce").fillna(0)
    return D[D.richtung == "out"].copy()

def tage(X, wert, alle_tage):
    t = X.groupby(X.zeit.dt.normalize())[wert].sum()
    return t.reindex(alle_tage).fillna(0.0)

def ftmo(tag, nochmal=False, pause=1, z1=10000.0, z2=5000.0, tmax=5000.0, gmax=10000.0, mint=4):
    """Je Starttag: Tage bis funded (Kalender), Zahl der Challenges, Phase-1-Dauer. nochmal=True: nach Fehlversuch neue Challenge am Folgetag."""
    x = tag.values; dt = tag.index; n = len(x); aus = []
    for i in range(n):
        j = i; phase = 1; cum = 0.0; ht = 0; versuche = 1; p1 = None; st = None
        while j < n:
            v = x[j]; cum += v; ht += v != 0
            if v <= -tmax or cum <= -gmax:
                if not nochmal: st = "verloren"; break
                versuche += 1; phase = 1; cum = 0.0; ht = 0; j += 1 + pause; continue
            if cum >= (z1 if phase == 1 else z2) and ht >= mint:
                if phase == 1:
                    p1 = (dt[j] - dt[i]).days; phase = 2; cum = 0.0; ht = 0; j += 1 + pause; continue
                st = "funded"; break
            j += 1
        aus.append((dt[i], st, (dt[min(j, n - 1)] - dt[i]).days if st else np.nan, p1, versuche))
    return pd.DataFrame(aus, columns=["start", "status", "tage", "p1", "versuche"])

def bericht(tag, nm, starts_bis=None):
    a = ftmo(tag); b = ftmo(tag, nochmal=True)
    if starts_bis is not None:
        a = a[a.start <= starts_bis]; b = b[b.start <= starts_bis]
    mon = tag.groupby(tag.index.to_period("M")).sum()
    q(f"\n  {nm}  ({mon.mean():+,.0f} je Monat, schlechtester Tag {tag.min():+,.0f}, Starttage {len(a)})")
    ok = a.status == "funded"; ver = a.status == "verloren"; offen = a.status.isna()
    q(f"    ein Versuch: funded {100 * ok.mean():.0f} % | verloren {100 * ver.mean():.0f} % | bis Datenende offen {100 * offen.mean():.0f} %")
    if ok.any():
        q(f"    Dauer bis funded (nur geschaffte): Median {a.tage[ok].median():.0f} Tage, Mittel {a.tage[ok].mean():.0f} Tage"
          f" | Phase 1 Median {a.p1[a.p1.notna()].median():.0f} Tage")
    tb = b.tage.fillna(1e9)
    for m in (1, 2, 3, 6, 12, 24):
        q(f"      funded innerhalb {m:2d} Monate (mit Neustart nach Fehlversuch): {100 * (tb <= m * 30.44).mean():3.0f} %")
    okb = b.status == "funded"
    if okb.any():
        q(f"    mit Neustart: Median {np.median(tb):.0f} Tage" + (" (ueber 50 % nicht geschafft)" if np.median(tb) > 1e8 else "") +
          f" | Challenges im Mittel {b.versuche[okb].mean():.2f} (max {b.versuche.max()})")
    return a, b

if __name__ == "__main__":
    f_r9, f_alle = sys.argv[1], sys.argv[2]
    q("r796 - Wie lange bis FTMO 100K funded? (Phase 1 +10.000, Phase 2 +5.000, Tag -5.000, gesamt -10.000, mind. 4 Tage, Start an jedem Handelstag)")
    # (a) Tester 2026
    R = deals(f_r9); R["geld"] = (R.gewinn + R.komm + R.swap) / 100.0
    A = deals(f_alle); A["vorher"] = A.saldo - A.gewinn - A.komm - A.swap
    A["kern"] = A.vol > 1.0
    A["geld"] = np.where(A.kern, (A.gewinn + A.komm + A.swap) * 100000.0 / A.vorher, A.gewinn + A.komm + A.swap)
    alle_tage = pd.bdate_range("2026-01-02", "2026-11-27")
    q(f"\n== (a) MT5-Tester 2026 (bis 27.11.) | nur 9 Regeln: {len(R)} Trades, {R.geld.sum():+,.0f} (Lots {sorted(R.vol.unique())})"
      f" | Kern+9: {len(A)} Trades, wie getestet {(A.gewinn + A.komm + A.swap).sum():+,.0f} EUR, ohne Zinseszins {A.geld.sum():+,.0f} EUR"
      f" (Kern {A.geld[A.kern].sum():+,.0f}, 9 Regeln {A.geld[~A.kern].sum():+,.0f}) | Swap/Kommission im Tester: {A.swap.sum() + A.komm.sum():.0f}")
    t_r9 = tage(R, "geld", alle_tage); t_alle = tage(A, "geld", alle_tage); t_kern = tage(A[A.kern], "geld", alle_tage)
    q("   (Starttage nur bis 29.05.2026, damit jeder Start mind. 6 Monate Daten hat)")
    b26 = pd.Timestamp("2026-05-29")
    bericht(t_r9, "nur 9 Regeln je 10 % (Tester 2026)", b26)
    bericht(t_alle, "Kern-Bot V2 + 9 Regeln (Tester 2026)", b26)
    bericht(t_kern, "Kern-Bot V2 allein (aus derselben Datei)", b26)
    a = ftmo(t_alle)
    q("\n    Kern+9, Start am ersten Handelstag des Monats (ein Versuch):")
    for mstart in pd.date_range("2026-01-01", "2026-10-01", freq="MS"):
        r = a[a.start >= mstart].iloc[0]
        q(f"      Start {r.start.date()}: " + (f"Phase 1 nach {r.p1:.0f} Tagen, funded nach {r.tage:.0f} Tagen ({(r.start + pd.Timedelta(days=r.tage)).date()})" if r.status == "funded"
                                                 else ("verloren" if r.status == "verloren" else (f"Phase 1 nach {r.p1:.0f} Tagen, Phase 2 bis 27.11. offen" if r.p1 == r.p1 else "bis 27.11. nicht geschafft"))))
    # (b) r794-Reihen 2021-2026
    q("\n== (b) Rechnung r794 (2021-01 bis 2026-11, Tagesbewertung inkl. offener Positionen, CFD-Kosten); Starttage bis 2024-11-22 (mind. 2 Jahre Vorlauf)")
    import os
    LOG_B = LOG; exec(open("r789_nasdaq_kombi.py").read().split('p("r789 -')[0]); LOG = LOG_B
    REG = ["D01", "D06", "D12", "D14", "D18", "D28", "D32", "D35", "D118"]
    idx = pd.DatetimeIndex(sorted(set(V2.index) | set(dat[dat >= "2021-01-04"])))
    v2 = V2.reindex(idx).fillna(0); v2 = v2[(v2.index >= "2021-01-04") & (v2.index <= "2026-11-23")]
    r9 = pd.concat([ibs_tage(s, 0.10)[0] for s in REG], axis=1).fillna(0).sum(axis=1)
    r9 = r9.reindex(v2.index).fillna(0)
    bis = pd.Timestamp("2024-11-22")
    bericht(r9, "nur 9 Regeln je 10 % (2021-26)", bis)
    bericht(v2, "Kern-Bot V2 allein (FTMO-Plan 1,25 %, 2021-26)", bis)
    bericht(v2 + r9, "Kern-Bot V2 + 9 Regeln je 10 % (2021-26)", bis)
    open("r796_log.txt", "w").write("\n".join(LOG) + "\n")
