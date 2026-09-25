# Runde 98: Kalender- und Uebernacht-Effekte (Literatur), flat vor 16:10, Halten ab 18:00 erlaubt. Kosten 1,24 $ + 1 Tick je Seite.
#  1) Uebernacht-Drift MES/MNQ: Long 18:01 -> 03:00 / 08:00 / 09:29 (Kontrolle: Long 09:30 -> 15:59 = Tagessitzung; Short-Variante).
#  2) Gold-Nacht-Effekt MGC: Long 18:01 -> 08:19; Short 08:20 -> 13:29 (Kontrolle jeweils Gegenrichtung).
#  3) Monatswende (letzter + erste 3 Handelstage): Long 09:30 -> 15:59 MES/MNQ/MGC (Kontrolle: alle anderen Tage).
#  4) Pre-FOMC-Drift (Lucca/Moench): Long 09:30 -> 13:59 am FOMC-Tag (Kontrolle: alle anderen Tage gleiche Zeit).
# Ohne Stop (Zeitausstieg) und mit Notstop 1,5 % bzw. 1 x Tagesspanne-Schnitt. Zeitraeume 2021-23 | 01/24-06/25 | 07/25-09/26.
import sys, numpy as np, pandas as pd; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import markt, scalp
FEE = 1.24; T24, T257 = (pd.Timestamp(x, tz="UTC").timestamp() for x in ("2024-01-01", "2025-07-01")); rows = []
FOMC = ["2021-01-27", "2021-03-17", "2021-04-28", "2021-06-16", "2021-07-28", "2021-09-22", "2021-11-03", "2021-12-15", "2022-01-26", "2022-03-16", "2022-05-04",
        "2022-06-15", "2022-07-27", "2022-09-21", "2022-11-02", "2022-12-14", "2023-02-01", "2023-03-22", "2023-05-03", "2023-06-14", "2023-07-26", "2023-09-20",
        "2023-11-01", "2023-12-13", "2024-01-31", "2024-03-20", "2024-05-01", "2024-06-12", "2024-07-31", "2024-09-18", "2024-11-07", "2024-12-18", "2025-01-29",
        "2025-03-19", "2025-05-07", "2025-06-18", "2025-07-30", "2025-09-17", "2025-10-29", "2025-12-10", "2026-01-28", "2026-03-18", "2026-04-29", "2026-06-17"]
def fenster(d, von, bis, tick, pv, richtung, notstop=None, tage=None):
    """Je Handelstag: Einstieg Open der ersten Kerze >= von, Ausstieg Close der letzten Kerze < bis (NY-Minuten, von kann >= 1080 = Vorabend sein).
    notstop: Abstand in Preis (Serie je Tag) -> Ausstieg bei Beruehrung."""
    nm = d.nymin.to_numpy()
    if von >= 1080: sel = (nm >= von) | (nm < bis)
    else: sel = (nm >= von) & (nm < bis)
    x = d[sel]; g = x.groupby("tag"); o = g.o.first(); c = g.c.last(); hi = g.h.max(); lo = g.l.min(); t0 = g.t.first()
    if tage is not None: keep = o.index.isin(tage); o, c, hi, lo, t0 = o[keep], c[keep], hi[keep], lo[keep], t0[keep]
    ein = o + richtung * tick; aus = c - richtung * tick
    if notstop is not None:
        ns = notstop.reindex(o.index); stp = ein - richtung * ns
        getroffen = (lo <= stp) if richtung == 1 else (hi >= stp); aus = np.where(getroffen & ns.notna(), stp - richtung * tick, aus)
    usd = richtung * (aus - ein) * pv - FEE
    return t0.to_numpy(), np.asarray(usd, float)
def bericht(name, m, te, usd):
    if len(usd) < 20: return
    P = [(te < T24), (te >= T24) & (te < T257), (te >= T257)]; pf = [scalp.pf(usd[p]) if p.sum() >= 5 else np.nan for p in P]
    rows.append(dict(m=m, strategie=name, n=len(usd), wr=(usd > 0).mean(), pf=scalp.pf(usd), pf_21_23=pf[0], pf_24_H125=pf[1], pf_test=pf[2], usd_je_trade=usd.mean()))
for m in ("ES", "MNQ", "MGC", "MCL"):
    tick, pv = markt.SPEC[m]; d = markt.lade(m).reset_index(drop=True)
    tg = d[d.nymin < 970].groupby("tag").agg(H=("h", "max"), L=("l", "min"), C=("c", "last")); rng = (tg.H - tg.L).rolling(14).mean().shift()
    tag_datum = pd.to_datetime(d.groupby("tag").t.first(), unit="s", utc=True).dt.tz_convert("America/New_York")
    kal = (tag_datum + pd.Timedelta(hours=6)).dt.normalize().dt.tz_localize(None)          # Kalenderdatum des Handelstags
    for ns_name, ns in (("ohne Stop", None), ("Notstop 1x Tagesspanne", rng)):
        if m in ("ES", "MNQ"):
            for bis in (180, 480, 569):
                for r_ in (1, -1): bericht(f"Uebernacht {'Long' if r_ == 1 else 'Short'} 18:01->{bis // 60:02d}:{bis % 60:02d} ({ns_name})", m, *fenster(d, 1081, bis, tick, pv, r_, ns))
            bericht(f"Tagessitzung Long 09:30->15:59 ({ns_name})", m, *fenster(d, 570, 960, tick, pv, 1, ns))
        if m == "MGC":
            for r_ in (1, -1):
                bericht(f"Gold Nacht {'Long' if r_ == 1 else 'Short'} 18:01->08:19 ({ns_name})", m, *fenster(d, 1081, 500, tick, pv, r_, ns))
                bericht(f"Gold US-Sitzung {'Long' if r_ == 1 else 'Short'} 08:20->13:29 ({ns_name})", m, *fenster(d, 500, 810, tick, pv, r_, ns))
        # Monatswende und FOMC
        k = kal.reset_index(); k.columns = ["tag", "datum"]; k["ym"] = k.datum.dt.to_period("M")
        k["rang_vorn"] = k.groupby("ym").cumcount(); k["rang_hinten"] = k.groupby("ym").cumcount(ascending=False)
        tom = k[(k.rang_vorn <= 2) | (k.rang_hinten == 0)].tag.to_numpy(); sonst = k[~k.tag.isin(tom)].tag.to_numpy()
        s0 = {"ES": 570, "MNQ": 570, "MGC": 500, "MCL": 540}[m]; s1 = {"ES": 960, "MNQ": 960, "MGC": 810, "MCL": 870}[m]
        bericht(f"Monatswende Long Hauptsitzung ({ns_name})", m, *fenster(d, s0, s1, tick, pv, 1, ns, tom))
        bericht(f"KONTROLLE uebrige Tage Long Hauptsitzung ({ns_name})", m, *fenster(d, s0, s1, tick, pv, 1, ns, sonst))
        fomc = k[k.datum.isin(pd.to_datetime(FOMC))].tag.to_numpy(); nicht = k[~k.tag.isin(fomc)].tag.to_numpy()
        if m in ("ES", "MNQ"):
            bericht(f"Pre-FOMC Long 09:30->13:59 ({ns_name})", m, *fenster(d, 570, 840, tick, pv, 1, ns, fomc))
            bericht(f"KONTROLLE Nicht-FOMC Long 09:30->13:59 ({ns_name})", m, *fenster(d, 570, 840, tick, pv, 1, ns, nicht))
    print(m, len(rows), flush=True)
e = pd.DataFrame(rows); e.to_pickle("nacht/r98.pkl"); pd.set_option("display.width", 250); pd.set_option("display.max_rows", 200)
print(e.to_string(index=False, float_format=lambda v: f"{v:.2f}"))
