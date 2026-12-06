# r881a (nur BEOBACHTEN, nur Lernzeitraum 2019-2022): BTC-Orderflow aus Binance-1m (aggressives Kaufvolumen) - wie verhaelt sich der Fluss?
# Aufruf: cd backtest/nacht && python3 r881a_btc_fluss_lernen.py
import glob, zipfile, numpy as np, pandas as pd
LOG = []
def q(s=""): print(s, flush=True); LOG.append(s)
T = []
for f in sorted(glob.glob("/home/user/btc/binance/BTCUSDT_1m_klines/BTCUSDT-1m-*.zip")):
    j = int(f[-11:-7])
    if j < 2018 or j > 2022: continue                                                  # NUR Lernzeitraum (+2018 fuer Vorlauf)
    z = zipfile.ZipFile(f); d = pd.read_csv(z.open(z.namelist()[0]), header=None, usecols=[0, 1, 4, 5, 8, 9]); d.columns = ["t", "o", "c", "v", "n", "tb"]
    d = d[pd.to_numeric(d.t, errors="coerce").notna()].astype(float); d["t"] = (np.where(d.t > 1e14, d.t / 1e6, d.t / 1e3)).astype(np.int64); T.append(d)
K = pd.concat(T).drop_duplicates("t").sort_values("t").reset_index(drop=True)
ny = pd.to_datetime(K.t.to_numpy(), unit="s").tz_localize("UTC").tz_convert("America/New_York").tz_localize(None); K.index = ny
K["imb"] = (2 * K.tb - K.v) / K.v.replace(0, np.nan); K["r"] = np.log(K.c / K.o)
q("r881a - BTC-Orderflow BEOBACHTEN (nur 2019-2022)")
x = K[K.index >= "2019-01-01"]
q(f"  1) gleichzeitig: Korrelation 1-Min-Imbalance mit 1-Min-Rendite {x.imb.corr(x.r):.2f} (erwartet hoch: der Aggressor bewegt den Preis)")
for h in (1, 5, 15, 60):
    fr = np.log(x.c.shift(-h) / x.c); q(f"  2) Vorhersage: Imbalance der letzten Minute vs Rendite naechste {h:2d} Min: Korr {x.imb.corr(fr):+.4f}")
H = x.resample("1h").agg({"v": "sum", "tb": "sum", "o": "first", "c": "last"}); H["imb"] = (2 * H.tb - H.v) / H.v; H["r"] = np.log(H.c / H.o)
q(f"  3) Stunden: gleichzeitig Korr {H.imb.corr(H.r):.2f} | Imbalance -> naechste Stunde {H.imb.corr(H.r.shift(-1)):+.3f} | Rendite -> naechste Stunde {H.r.corr(H.r.shift(-1)):+.3f}")
# 4) US-Vormittag-Fenster 08:30-11:00 und Folge 11:00-16:00
mi = x.index.hour * 60 + x.index.minute; Z = []
for tag, g in x[(mi >= 510) & (mi < 960)].groupby(x[(mi >= 510) & (mi < 960)].index.normalize()):
    if tag.day_of_week >= 5 or len(g) < 400: continue
    m_ = g.index.hour * 60 + g.index.minute; w, f_ = g[m_ < 660], g[m_ >= 660]
    if len(w) < 140 or len(f_) < 280: continue
    mv = np.log(w.c.iloc[-1] / w.o.iloc[0]); fo = np.log(f_.c.iloc[-1] / f_.o.iloc[0]); imb = (2 * w.tb.sum() - w.v.sum()) / w.v.sum()
    spaet = w[(w.index.hour * 60 + w.index.minute) >= 630]; imb_sp = (2 * spaet.tb.sum() - spaet.v.sum()) / spaet.v.sum()
    Z.append(dict(tag=tag, mv=mv, fo=fo, imb=imb, imb_sp=imb_sp, vol=w.v.sum(), n=w.n.sum()))
Z = pd.DataFrame(Z).set_index("tag"); Z["eff"] = Z.mv / Z.imb.replace(0, np.nan)
q(f"  4) Fenster 08:30-11:00 ({len(Z)} Tage): Korr Bewegung/Imbalance {Z.mv.corr(Z.imb):.2f}; Imbalance in Bewegungsrichtung an {(np.sign(Z.mv) == np.sign(Z.imb)).mean():.0%} der Tage")
Z["mit"] = np.sign(Z.imb) == np.sign(Z.mv); Z["folge"] = np.sign(Z.mv) * Z.fo
q(f"     Folge 11-16 Uhr in Richtung der Bewegung: Imbalance MIT {Z.folge[Z.mit].mean() * 1e4:+.1f} bp (n {Z.mit.sum()}) | GEGEN {Z.folge[~Z.mit].mean() * 1e4:+.1f} bp (n {(~Z.mit).sum()})")
gross = Z.mv.abs() > Z.mv.abs().quantile(0.6)
q(f"     nur grosse Bewegungen (oberste 40 %): MIT {Z.folge[Z.mit & gross].mean() * 1e4:+.1f} bp (n {(Z.mit & gross).sum()}) | GEGEN {Z.folge[~Z.mit & gross].mean() * 1e4:+.1f} bp (n {(~Z.mit & gross).sum()})")
sp = np.sign(Z.imb_sp) == np.sign(Z.mv)
q(f"     spaete Imbalance (10:30-11:00) in Richtung: {Z.folge[sp & gross].mean() * 1e4:+.1f} bp (n {(sp & gross).sum()}) | gegen: {Z.folge[~sp & gross].mean() * 1e4:+.1f} bp (n {(~sp & gross).sum()})")
qq = pd.qcut(Z.imb.abs(), 3, labels=["schwach", "mittel", "stark"])
for k in ("schwach", "mittel", "stark"): q(f"     |Imbalance| {k:7s}: Folge {Z.folge[(qq == k) & gross].mean() * 1e4:+6.1f} bp (n {((qq == k) & gross).sum()})")
qv = pd.qcut(Z.vol / Z.vol.rolling(20, min_periods=10).median().shift(1), 3, labels=["wenig", "normal", "viel"])
for k in ("wenig", "normal", "viel"): q(f"     Volumen {k:6s} (vs 20 Tage): Folge {Z.folge[(qv == k) & gross].mean() * 1e4:+6.1f} bp (n {((qv == k) & gross).sum()})")
open("r881a_log.txt", "w").write("\n".join(LOG) + "\n")
