# r983: VIX-Sprung-Regel im FTMO-100K-Plan (EA-Endfassung). Vorab r983_vorab.json (Commit c4e6100).
# Aufruf: cd backtest/nacht && python3 r983_ftmo_vix.py
import warnings, openpyxl, numpy as np, pandas as pd; warnings.filterwarnings("ignore")
s45 = open("r945_bremse.py").read(); exec(s45[:s45.index("R = {}")])          # Y (Endfassung), T, Ro, ER, KA, wk, dt, C, konto(), lauf()
LOG.clear()
src = open("r835_mt5_gesamt.py").read(); exec(src[src.index("LOG = []"):src.index("B = {}")]); LOG.clear()   # deals()
s36 = open("r836_ftmo_kosten.py").read(); exec(s36[s36.index("def fifo(T):"):s36.index('q("r836 - FTMO-Kosten')])
EP = pd.Timestamp("2000-01-01")
# ---- VIX-Sprung-Folgetage (Wert strikt vor dem Tag)
F = pd.read_csv("../daten/fred_VIXCLS.csv", index_col=0, parse_dates=True, na_values=".").iloc[:, 0].dropna()
spr = (F.pct_change() > 0.10).rename("spr").reset_index().rename(columns={"observation_date": "dt"})
def sprung(tage):
    x = pd.merge_asof(pd.DataFrame({"dt": pd.DatetimeIndex(tage).normalize()}).sort_values("dt"), spr.sort_values("dt"), on="dt", allow_exact_matches=False)
    return pd.Series(x.spr.fillna(False).astype(bool).to_numpy(), index=pd.DatetimeIndex(tage))
# ---- Nasdaq-Deals: Ausstieg <- Einstieg (FIFO), Teil aus dem Einstiegs-Kommentar
D = deals("../mt5_berichte/2026-12-06_FTMO_NASDAQ_CASH_2021_-_heute_1.36_pf.xlsx"); D["vol"] = D.vol.astype(float)
rows = []
for p, r in fifo(D):
    k = str(p.kom); teil = "KA" if k.startswith("Kern A") else "KB" if k.startswith("Kern B") else "V3" if k.startswith("V3") else "IBS" if "IBS" in k else "?"
    rows.append(dict(teil=teil, ein_ny=(p.zeit - pd.Timedelta(hours=7)).normalize(), aus_tag=(r.zeit - pd.Timedelta(hours=1)).normalize(), norm=r.norm))
P = pd.DataFrame(rows); P["spr"] = sprung(P.ein_ny).to_numpy()
q(f"r983 - Nasdaq-Deals gepaart: {len(P)} | Teile {P.teil.value_counts().to_dict()} | an Sprung-Folgetagen eroeffnet: {P[P.spr].teil.value_counts().to_dict()}")
for t in ("KA", "KB", "V3", "IBS"):
    x = P[P.teil == t]; q(f"  {t:3s}: Sprung-Folgetag {x[x.spr].norm.mean():+7.0f} $/Trade (n {int(x.spr.sum())}) vs sonst {x[~x.spr].norm.mean():+7.0f} $/Trade")
def weg(teile):                                                              # Tagesbetrag der entfernten Nasdaq-Trades (am Ausstiegstag)
    x = P[P.spr & P.teil.isin(teile)]; return x.groupby("aus_tag").norm.sum().reindex(dt).fillna(0.0)
sp_dt = sprung(dt)
orb_tag = (Ro * adaptiv_w(ER.R, ER.ER, 1.25, 0.5).reindex(Ro.index).fillna(1.0) * 250).reindex(dt).fillna(0)
ka_tag = ((wk - 1) * KA.R * 224).reindex(dt).fillna(0)
Y0 = Y.copy()
Y1 = Y0 - weg(["KA"]) - (orb_tag + ka_tag).where(sp_dt, 0.0)
Y2 = Y1 - weg(["KB", "V3"])
q(f"  Sprung-Folgetage 2021-26: {int(sp_dt[dt >= '2021-01-01'].sum())} | ORB dort {orb_tag[sp_dt].sum():+,.0f} $ ({orb_tag[sp_dt].mean():+.0f}/Tag) vs sonst {orb_tag[~sp_dt].mean():+.0f}/Tag")
c = C[dt >= "2021-01-01"]; ERG = {}
for nm, yy in (("E0 Endfassung", Y0), ("N1 ohne Kern A + ORB", Y1), ("N2 ohne alle Tagesteile", Y2)):
    globals()["Y"] = yy.rename("y"); B = lauf("2021-01-01", "2026-12-31", "C0", n=1500)
    x = yy[dt >= "2021-01-01"]; mon = x.index.to_period("M"); ms = mon.unique(); E = []
    for k in range(len(ms) - 24 + 1):
        sel = (mon >= ms[k]) & (mon < ms[k] + 24); mo = np.array([(p - ms[k]).n for p in mon[sel]])
        az, geb, verl = konto(x[sel].values, c[sel].values, mo, "C0"); E.append(dict(summe=sum(b for _, b in az), verl=verl))
    E = pd.DataFrame(E); ERG[nm] = (E.summe.median(), int((E.verl > 0).sum()), B.summe.median() / 48, (B.verl > 0).mean())
    q(f"\n{nm}: echte Reihenfolge 48 Starts: Verluste {ERG[nm][1]}/48 | 24 M Median {ERG[nm][0]:,.0f} $ ({ERG[nm][0] / 24:,.0f} $/Mon) | schlechtester {E.summe.min():,.0f} $"
      f"\n   Bootstrap 2021-26: {ERG[nm][2]:,.0f} $/Mon (4 J.), Konto verloren {ERG[nm][3]:.0%}")
for nm in ("N1 ohne Kern A + ORB", "N2 ohne alle Tagesteile"):
    a, b = ERG["E0 Endfassung"], ERG[nm]
    ok = b[0] > a[0] and b[1] <= a[1] and b[3] <= a[3] and b[2] >= a[2]
    q(f"  {nm}: {'BESTANDEN' if ok else 'nicht bestanden'}")
open("r983_log.txt", "w").write("\n".join(LOG) + "\n")
