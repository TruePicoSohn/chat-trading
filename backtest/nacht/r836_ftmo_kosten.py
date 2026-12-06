# r836: MT5-Tests des Nutzers (r835) auf FTMO-Kosten umgerechnet + EIN Konto ab Januar 2021 bis heute, Puffer 10.000 $.
# 1) Vantage-Kosten aus den Fuellungen messen: Spread = mittl. (Fuellung - Referenzkurs) bei Kaeufen - dasselbe bei Verkaeufen
#    (Referenz: HistData-Minuten NSXUSD/USDJPY/XAUUSD-Ticks, Binance BTCUSDT; konstante Kursabweichung kuerzt sich heraus). SL-Fuellungen getrennt (Schlupf).
# 2) Jeder Trade: + (FTMO-Kosten - Vantage-Spread) x Lots x Wert je Kurseinheit (aus dem Trade selbst). Schlupf und Swap wie Vantage.
# 3) FTMO-Tagesgrenze mit offenen Verlusten der Nacht-Positionen (Nasdaq-Rueckkauf, Gold) aus der Python-Rechnung r830.
# Aufruf: cd backtest/nacht && PYTHONPATH=. python3 r836_ftmo_kosten.py
import glob, os, sys, zipfile, io, openpyxl, numpy as np, pandas as pd, warnings; warnings.filterwarnings("ignore")
sys.path.insert(0, "/home/user/btc"); from lesen import lies, histdata_echt_utc
src = open("r835_mt5_gesamt.py").read(); exec(src[src.index("LOG = []"):src.index("B = {}")])     # q, pf, deals()
BER = {f.split("FTMO_")[1].split("_2021")[0]: deals(f) for f in sorted(glob.glob("../mt5_berichte/2026-12-06_FTMO_*_2021_-_heute_*.xlsx"))}
def utc(z): return (pd.Series(z) - pd.Timedelta(hours=7)).dt.tz_localize("America/New_York", ambiguous="NaT", nonexistent="shift_forward").dt.tz_convert("UTC").dt.tz_localize(None)
def minuten(pfad_glob, t_col="t"):
    K = pd.concat([pd.read_parquet(f) for f in sorted(glob.glob(pfad_glob))]).drop_duplicates(t_col).sort_values(t_col)
    return K.set_index(pd.to_datetime(K[t_col].to_numpy(), unit="s"))[["o", "c"]]
def btc_minuten():
    T = []
    for f in sorted(glob.glob("/home/user/btc/binance/BTCUSDT_1m_klines/BTCUSDT-1m-202[0-6]-*.zip")):
        z = zipfile.ZipFile(f); d = pd.read_csv(z.open(z.namelist()[0]), header=None, usecols=[0, 1, 4]); d.columns = ["t", "o", "c"]
        d = d[pd.to_numeric(d.t, errors="coerce").notna()].astype(float); d["t"] = np.where(d.t > 1e14, d.t / 1e6, d.t / 1e3); T.append(d)
    K = pd.concat(T).drop_duplicates("t").sort_values("t"); return K.set_index(pd.to_datetime(K.t.to_numpy(), unit="s"))[["o", "c"]]
def gold_minuten(tage):
    T = []
    for d in sorted(set(tage)):
        for dd in (d - pd.Timedelta(days=1), d, d + pd.Timedelta(days=1)):
            f = f"/home/user/btc/histdata/XAUUSD_ticks/{dd.year}/{dd.date()}.parquet"
            if os.path.exists(f):
                x = lies(f); t = histdata_echt_utc(x.t.to_numpy()); m = (x.bid.to_numpy() + x.ask.to_numpy()) / 2
                s = pd.Series(m, index=pd.to_datetime(t, unit="ms")); s = s[np.isfinite(s)]
                T.append(s.resample("1min").agg(["first", "last"]).dropna().rename(columns={"first": "o", "last": "c"}))
    K = pd.concat(T); return K[~K.index.duplicated()].sort_index()
def referenz(K, tu):
    m = tu.dt.floor("1min"); i = K.index.get_indexer(m); ok = i >= 0; r = np.full(len(tu), np.nan)
    o, c = K.o.to_numpy(), K.c.to_numpy(); sec = tu.dt.second.to_numpy()
    r[ok] = o[i[ok]] + (c[i[ok]] - o[i[ok]]) * sec[ok] / 60.0; return r
REF = {"NASDAQ_CASH": lambda tu: referenz(minuten("/home/user/ftmo-1/histdata_m1/NSXUSD_1m/*.parquet"), tu),
       "USDJPY": lambda tu: referenz(minuten("/home/user/btc/histdata/USDJPY_1m/*.parquet"), tu),
       "BTC": lambda tu: referenz(btc_minuten(), tu),
       "GOLD": lambda tu: referenz(gold_minuten(tu.dt.normalize()), tu)}
EURUSD = minuten("/home/user/btc/histdata/EURUSD_1m/*.parquet")
# FTMO-Kosten je Runde in Kurseinheiten (Annahmen, siehe Bericht): Index 1,5 Pkt ohne Kommission; Gold 0,25 $ + 0,0028 % vom Wert;
# USDJPY 0,3 Pip + 5 $/Lot; BTC: Spread wie Vantage + 0,065 % vom Wert
FTMO = {"NASDAQ_CASH": lambda px, vs: 1.5 + 0 * px, "GOLD": lambda px, vs: 0.25 + 0.000028 * px,
        "USDJPY": lambda px, vs: 0.003 + 5.0 / 100000 * px, "BTC": lambda px, vs: vs + 0.00065 * px}
def fifo(T):                                                                 # Ausstieg <- aeltester offener Einstieg gleicher Richtung + Lots
    offen, erg = [], []
    for r in T.itertuples():
        if r.ri == "in": offen.append(r); continue
        d = "sell" if r.typ == "buy" else "buy"; kand = [p for p in offen if p.typ == d and abs(p.vol - r.vol) < 1e-9] or [p for p in offen if p.typ == d]
        if not kand: continue
        p = kand[0]; offen.remove(p); erg.append((p, r))
    return erg
q("r836 - FTMO-Kosten statt Vantage-Kosten, 1 Konto ab Januar 2021")
SPR, KOR = {}, {}
for nm, T in BER.items():
    T["vol"] = T.vol.astype(float); T["px"] = T.px.astype(float); tu = utc(T.zeit); T["ref"] = REF[nm](tu)
    T["eff"] = T.px - T.ref; T["sl"] = T.kom.astype(str).str.startswith("sl ")
    def spread(sel):
        x = T[sel & T.ref.notna()].copy(); med = x.groupby("typ").eff.transform("median"); mad = (x.eff - med).abs().groupby(x.typ).transform("median")
        x = x[(x.eff - med).abs() <= 6 * mad + 1e-9]; b, s = x[x.typ == "buy"].eff, x[x.typ == "sell"].eff
        return b.mean() - s.mean(), np.sqrt(b.var() / len(b) + s.var() / len(s)), len(x)
    vs, se, n = spread(~T.sl); SPR[nm] = vs
    slt = T[T.sl & T.ref.notna()]; schl = (np.where(slt.typ == "buy", slt.eff, -slt.eff).mean() - vs / 2) if len(slt) else np.nan
    # Wert je Kurseinheit und Lot (EUR) aus den Trades selbst
    W = []
    for p, r in fifo(T):
        dpx = (r.px - p.px) * (1 if p.typ == "buy" else -1)
        if abs(dpx) > 20 * max(vs, 1e-9) and r.gew != 0: W.append(r.gew / (dpx * r.vol))
    wmed = float(np.median(W)); kosten_d, neu, fk = [], T.norm.copy(), pd.Series(0.0, index=T.index)
    for p, r in fifo(T):
        d = FTMO[nm](p.px, vs) - vs; eur = d * r.vol * wmed; idx = r.Index
        vor = T.konto.shift(1).fillna(T.konto.iloc[0] - T.net.iloc[0])[idx]; neu[idx] -= eur * 100000.0 / vor; kosten_d.append(eur * 100000.0 / vor); fk[idx] = FTMO[nm](p.px, vs) * r.vol * wmed * 100000.0 / vor
    T["norm_ftmo"] = neu; T["norm_ftmo15"] = neu - 0.5 * fk; KOR[nm] = sum(kosten_d)
    q(f"  {nm:12s} Vantage-Spread gemessen {vs:.4g} (+-{se:.2g}, {n} Fuellungen) | Schlupf je SL-Fuellung {schl:+.3g} | FTMO-Kosten je Runde {FTMO[nm](T.px.median(), vs):.4g} "
      f"| Wert je Einheit/Lot {wmed:.4g} EUR | Aenderung gesamt {-KOR[nm]:+,.0f} $ je 100K ({-KOR[nm] / 71:+,.0f}/Monat)")
def tagesreihe(sp):
    tag = {nm: T.groupby((T.zeit - pd.Timedelta(hours=1)).dt.normalize())[sp].sum() for nm, T in BER.items()}
    D = pd.DataFrame(tag).fillna(0.0); D = D.reindex(pd.date_range(D.index.min(), D.index.max(), freq="D")).fillna(0.0)
    return D[(D.index.weekday < 5) | (D.abs().sum(1) > 0)]
Dv, Df = tagesreihe("norm"), tagesreihe("norm_ftmo")
for nm in BER: o = BER[nm][BER[nm].ri != "in"]; q(f"  {nm:12s} PF Vantage {pf(o.norm):.2f} -> FTMO {pf(o.norm_ftmo):.2f} | je Monat {o.norm.sum() / 71:+,.0f} -> {o.norm_ftmo.sum() / 71:+,.0f} $")
alle_v = pd.concat([BER[n][BER[n].ri != "in"].norm for n in BER]); alle_f = pd.concat([BER[n][BER[n].ri != "in"].norm_ftmo for n in BER])
q(f"  GESAMT PF Vantage {pf(alle_v):.2f} -> FTMO {pf(alle_f):.2f} | je Monat {Dv.sum(1).sum() / 71:+,.0f} -> {Df.sum(1).sum() / 71:+,.0f} $")
# offene Verluste ueber Nacht (Python r830): Nasdaq-Rueckkauf + Gold
s830 = open("r830_plan_pruefung.py").read(); exec(s830[:s830.index("for nm, y, cr in")].replace("LOG.clear()", "pass"))
from r797_ftmo_flotte import flotte
def konto(D, puffer, carry=True, ab=2000):
    y = D.sum(1); dt = y.index; cr = (crN + cGold).reindex(dt).fillna(0.0).values if carry else None; ev = []
    r = flotte(y.values, dt, 0, len(dt), ab, 1, log=ev, puffer=puffer, carry=cr); return r, ev, dt
q(f"\nEIN KONTO ab {Df.index[0].date()} bis {Df.index[-1].date()} (FTMO Swing 100K, 80 %, Auszahlung alle 14 Tage ab 2.000 $ ueber dem Puffer):")
for nm, D, pu in (("Vantage-Kosten, Puffer 10.000", Dv, 10000), ("FTMO-Kosten,   Puffer 10.000", Df, 10000), ("FTMO-Kosten,   Puffer 5.000", Df, 5000),
                  ("FTMO-Kosten,   Puffer 2.500", Df, 2500)):
    r, ev, dt = konto(D, pu); az = [(d, b) for d, _, w, b in ev if w.startswith("Auszahlung")]
    q(f"  {nm}: {len(az)} Auszahlungen | ausgezahlt {r['aus']:,.0f} $ | Gebuehren {r['geb']:,.0f} $ | netto {r['netto']:+,.0f} $ (+ noch im Konto {r['offen']:,.0f}) | Konten verloren {r['verl']} | 1. Auszahlung {az[0][0].date() if az else '-'}")
r, ev, dt = konto(Df, 10000)
q("\n  Ablauf FTMO-Kosten, Puffer 10.000:")
for d, k, w, b in ev:
    if not w.startswith("Auszahlung"): q(f"    {d.date()} Konto {k}: {w}")
az = pd.Series({d: b for d, _, w, b in ev if w.startswith("Auszahlung")})
for j, s in az.groupby(az.index.year): q(f"    {j}: {len(s):2d} Auszahlungen, zusammen {s.sum():8,.0f} $ (im Schnitt {s.mean():,.0f} $)")
mon = (dt[-1] - pd.Timestamp(az.index[0])).days / 30.44
q(f"  ab 1. Auszahlung: {len(az)} Auszahlungen in {mon:.0f} Monaten = {az.sum() / mon:,.0f} $ je Monat | Abstand im Schnitt {(az.index[-1] - az.index[0]).days / max(len(az) - 1, 1):.0f} Tage")
yv = Df.sum(1); yc = yv + (crN + cGold).reindex(yv.index).fillna(0.0)
q(f"  schlimmster FTMO-Tag inkl. offener Nacht-Verluste {yc.min():+,.0f} $ ({yc.idxmin().date()}) | Tage <= -4.500 $: {(yc <= -4500).sum()}")
q("\n  Empfindlichkeit: FTMO-Kosten x1,5 (falls die Spreads hoeher sind):")
D15 = tagesreihe("norm_ftmo15"); r, ev, dt = konto(D15, 10000); az = [b for d, _, w, b in ev if w.startswith("Auszahlung")]
q(f"  FTMO-Kosten x1,5, Puffer 10.000: je Monat {D15.sum(1).sum() / 71:+,.0f} $ | {len(az)} Auszahlungen | ausgezahlt {r['aus']:,.0f} $ | netto {r['netto']:+,.0f} $ | Konten verloren {r['verl']}")
pd.DataFrame({"y": Df.sum(1), "carry": (crN + cGold).reindex(Df.index).fillna(0.0)}).to_parquet("r836_tage.parquet")   # fuer r838 (Prognose)
Df.assign(cR9=crN.reindex(Df.index).fillna(0.0), cGold=cGold.reindex(Df.index).fillna(0.0)).to_parquet("r836_bots.parquet")   # je Bot (r861)
open("r836_log.txt", "w").write("\n".join(LOG) + "\n")
