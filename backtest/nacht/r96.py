# Runde 96: Strategien aus Studien, nachgebaut fuer die Futures (MES, MNQ, MGC, MCL), flat vor 16:10, Gebuehr 1,24 $ + 1 Tick je Seite.
#  1) Noise-Area-Momentum (Zarattini/Aziz/Barbon 2024 "Beat the Market", Concretum): sigma(minute) = Mittel |c/Open-1| der letzten 14 Tage
#     zur gleichen Minute; Band oben = max(Open, Vortagesschluss) x (1+sigma), unten = min(...) x (1-sigma). Pruefung alle 30 min ab 10:00:
#     ueber Band -> Long, unter Band -> Short; Stop (auf dem 30-min-Raster) = max(Band oben, VWAP) bzw. min(Band unten, VWAP); Ausstieg Sitzungsende.
#  2) Intraday-Momentum (Gao/Han/Li/Zhou, JFE 2018): Vorzeichen Rendite Vortagesschluss -> 10:00 bestimmt Richtung der letzten halben Stunde.
#  3) EIA (nur MCL, Mittwoch 10:30): a) Rendite 10:30-11:00 -> Richtung 14:00-14:30; b) 5-min-Spike 10:30-10:35 folgen / faden bis 11:00.
#  4) Gold London-PM-Fix (~10:00 NY): Bewegung 9:30-10:00 folgen / faden 10:00-10:30 bzw. 10:00-11:00.
# Zeitraeume 2021-23 | 01/24-06/25 | 07/25-09/26. Kontrolle: gleiche Einstiege mit Zufallsrichtung.
import sys, numpy as np, pandas as pd; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import markt, scalp
FEE = 1.24; T24, T257 = (pd.Timestamp(x, tz="UTC").timestamp() for x in ("2024-01-01", "2025-07-01")); RNG = np.random.default_rng(21)
SCHLUSS = {"ES": (570, 960), "MNQ": (570, 960), "MGC": (500, 810), "MCL": (540, 870)}    # Hauptsitzung (NY-Minuten) je Markt
rows = []; TRADES = {}
def bericht(name, m, te, usd, R=None):
    te = np.asarray(te); usd = np.asarray(usd, float)
    if len(usd) < 40: return
    P = [(te < T24), (te >= T24) & (te < T257), (te >= T257)]
    pf = [scalp.pf(usd[p]) if p.sum() >= 10 else np.nan for p in P]
    rows.append(dict(m=m, strategie=name, n=len(usd), wr=(usd > 0).mean(), pf=scalp.pf(usd), pf_21_23=pf[0], pf_24_H125=pf[1], pf_test=pf[2],
                     schwaechster=np.nanmin(pf), usd_je_trade=usd.mean(), usd_gesamt=usd.sum()))
    TRADES[(m, name)] = pd.DataFrame({"t": te, "usd": usd})
for m in ("ES", "MNQ", "MGC", "MCL"):
    tick, pv = markt.SPEC[m]; d = markt.lade(m).reset_index(drop=True); s0, s1 = SCHLUSS[m]
    x = d[(d.nymin >= s0) & (d.nymin < s1)].copy(); x["mi"] = x.nymin - s0
    tp = (x.h + x.l + x.c) / 3; x["pvv"] = tp * x.v; x["vwap"] = x.groupby("tag").pvv.cumsum() / x.groupby("tag").v.cumsum().replace(0, np.nan)
    op = x.groupby("tag").o.first(); cl = x.groupby("tag").c.last(); pcl = cl.shift()
    x["op"] = x.tag.map(op); x["pcl"] = x.tag.map(pcl); x["mv"] = (x.c / x.op - 1).abs()
    piv = x.pivot_table(index="tag", columns="mi", values="mv"); sig = piv.rolling(14, min_periods=10).mean().shift()     # nur Vortage
    L = sig.stack().rename("sig"); x = x.join(L, on=["tag", "mi"])
    x["ub"] = np.maximum(x.op, x.pcl) * (1 + x.sig); x["lb"] = np.minimum(x.op, x.pcl) * (1 - x.sig)
    kost = lambda: 2 * tick * pv + FEE
    # 1) Noise-Area
    for zufall in (False, True):
        te, usd = [], []
        for tg, g in x.groupby("tag"):
            g = g.dropna(subset=["ub", "lb", "vwap"])
            if len(g) < 60: continue
            mi = g.mi.to_numpy(); c = g.c.to_numpy(); o = g.o.to_numpy(); ub = g.ub.to_numpy(); lb = g.lb.to_numpy(); vw = g.vwap.to_numpy(); t = g.t.to_numpy()
            pos = 0; ein = 0.0; te0 = 0
            for i in range(len(g) - 1):
                if mi[i] < 29 or (mi[i] + 1) % 30 != 0: continue              # Kerze vor dem 30-min-Raster (Schluss = Rasterzeit)
                if pos == 1 and c[i] < max(ub[i], vw[i]) or pos == -1 and c[i] > min(lb[i], vw[i]):
                    usd.append(pos * (o[i + 1] - ein) * pv - kost()); te.append(te0); pos = 0
                if pos == 0:
                    s = 1 if c[i] > ub[i] else (-1 if c[i] < lb[i] else 0)
                    if s != 0:
                        if zufall: s = int(RNG.choice([-1, 1]))
                        pos = s; ein = o[i + 1]; te0 = t[i + 1]
            if pos != 0: usd.append(pos * (c[-1] - ein) * pv - kost()); te.append(te0)
        bericht("Noise-Area-Momentum" + (" (Zufall)" if zufall else ""), m, te, usd)
    # Hilfen: Preis zu einer Sitzungsminute je Tag
    px = x.pivot_table(index="tag", columns="mi", values="c"); pxo = x.pivot_table(index="tag", columns="mi", values="o"); tt = x.pivot_table(index="tag", columns="mi", values="t")
    def preis(minute, df=px): return df[minute - s0] if (minute - s0) in df.columns else pd.Series(np.nan, index=df.index)
    ende = s1 - 1                                                               # letzte Minute der Sitzung
    # 2) Intraday-Momentum: Vortagesschluss -> 10:00, Handel letzte halbe Stunde (Einstieg Open ende-29, Ausstieg Schluss ende)
    r1 = preis(599) / pcl.reindex(px.index) - 1; e_o = preis(ende - 29, pxo); e_c = preis(ende); t_e = preis(ende - 29, tt)
    for zufall in (False, True):
        for schwelle in (0.0, 0.002):
            ok = r1.notna() & e_o.notna() & e_c.notna() & (r1.abs() >= schwelle); s = np.sign(r1[ok]).to_numpy()
            if zufall: s = RNG.choice([-1, 1], size=len(s))
            usd = s * (e_c[ok] - e_o[ok]).to_numpy() * pv - kost()
            bericht(f"Intraday-Momentum (Schwelle {schwelle:.1%})" + (" (Zufall)" if zufall else ""), m, t_e[ok].to_numpy(), usd)
    wd = pd.to_datetime(tt.min(axis=1), unit="s", utc=True).dt.tz_convert("America/New_York").dt.dayofweek.to_numpy()
    if m == "MCL":
        mi_ = wd == 2
        r3 = (preis(659) / preis(630, pxo) - 1)[mi_]; a_o = preis(840, pxo)[mi_]; a_c = preis(869)[mi_]; t_a = preis(840, tt)[mi_]
        for zufall in (False, True):
            ok = r3.notna() & a_o.notna() & a_c.notna(); s = np.sign(r3[ok]).to_numpy()
            if zufall: s = RNG.choice([-1, 1], size=len(s))
            bericht("EIA: 10:30-11:00 -> 14:00-14:30" + (" (Zufall)" if zufall else ""), m, t_a[ok].to_numpy(), s * (a_c[ok] - a_o[ok]).to_numpy() * pv - kost())
        sp = (preis(634) - preis(630, pxo))[mi_]; b_o = preis(635, pxo)[mi_]; b_c = preis(659)[mi_]; t_b = preis(635, tt)[mi_]
        for art, f in (("folgen", 1), ("faden", -1)):
            ok = sp.notna() & b_o.notna() & b_c.notna() & (sp.abs() > 0); s = f * np.sign(sp[ok]).to_numpy()
            bericht(f"EIA-Spike 10:30-10:35 {art}, bis 11:00", m, t_b[ok].to_numpy(), s * (b_c[ok] - b_o[ok]).to_numpy() * pv - kost())
    if m == "MGC":
        mv = preis(599) - preis(570, pxo)
        for bis in (629, 659):
            b_o = preis(600, pxo); b_c = preis(bis); t_b = preis(600, tt)
            for art, f in (("folgen", 1), ("faden", -1)):
                ok = mv.notna() & b_o.notna() & b_c.notna() & (mv.abs() > 0); s = f * np.sign(mv[ok]).to_numpy()
                bericht(f"London-Fix: 9:30-10:00 {art}, 10:00-{(bis + 1) // 60}:{(bis + 1) % 60:02d}", m, t_b[ok].to_numpy(), s * (b_c[ok] - b_o[ok]).to_numpy() * pv - kost())
    print(m, len(rows), flush=True)
e = pd.DataFrame(rows); e.to_pickle("nacht/r96.pkl"); pd.to_pickle(TRADES, "nacht/r96_trades.pkl"); pd.set_option("display.width", 250)
print(e.to_string(index=False, float_format=lambda v: f"{v:.2f}"))
