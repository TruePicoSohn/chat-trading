# Runde 41: Indikatoren auf allen Zeitrahmen (15m, 1h, 4h, Tag, Woche) + Volumenprofil-Lage (Tag/Woche/Monat/Jahr) als Filter
# fuer die Paket-Strategien (streng und gelockert). Auswertung 2024-2026 und zum Vergleich 2021-2023.
import sys, io, contextlib, numpy as np, pandas as pd; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import markt, scalp
from trend5 import trend_minute
from r34 import sim
def rsi(c, n=14):
    dlt = c.diff(); up = dlt.clip(lower=0).ewm(alpha=1 / n).mean(); dn = (-dlt.clip(upper=0)).ewm(alpha=1 / n).mean(); return 100 - 100 / (1 + up / dn)
def adx(k, n=14):
    up = k.h.diff(); dn = -k.l.diff(); tr = pd.concat([k.h - k.l, (k.h - k.c.shift()).abs(), (k.l - k.c.shift()).abs()], axis=1).max(axis=1)
    pdm = np.where((up > dn) & (up > 0), up, 0.0); mdm = np.where((dn > up) & (dn > 0), dn, 0.0); at = tr.ewm(alpha=1 / n).mean()
    pdi = 100 * pd.Series(pdm, k.index).ewm(alpha=1 / n).mean() / at; mdi = 100 * pd.Series(mdm, k.index).ewm(alpha=1 / n).mean() / at
    return (100 * (pdi - mdi).abs() / (pdi + mdi)).ewm(alpha=1 / n).mean()
def merkmale(m, t_ein, dr, stop):
    d = markt.lade(m).reset_index(drop=True); L = pd.read_pickle(f"nacht/r40_levels_{m}.pkl")
    j = np.searchsorted(d.t.to_numpy(), t_ein) - 1                 # letzte fertige Minute vor dem Einstieg
    c = d.c.to_numpy()[j]; F = {}
    wk = pd.to_datetime(d.tag, unit="D").dt.to_period("W-FRI").astype(str)
    for tf, key in (("15m", d.t // 900), ("1h", d.t // 3600), ("4h", (d.t - 4 * 3600) // 14400), ("Tag", d.tag), ("Woche", wk)):
        k = d.groupby(key.to_numpy()).agg(o=("o", "first"), h=("h", "max"), l=("l", "min"), c=("c", "last"))
        ind = pd.DataFrame({"ema": np.sign(k.c.ewm(span=20).mean() - k.c.ewm(span=50).mean()), "ema200": np.sign(k.c - k.c.ewm(span=200).mean()),
                            "rsi": rsi(k.c), "adx": adx(k), "bb": (k.c - k.c.rolling(20).mean()) / (2 * k.c.rolling(20).std()),
                            "kerze": np.sign(k.c - k.o)}).shift()          # nur fertige Kerzen
        v = ind.reindex(key.to_numpy()[j]).to_numpy()
        F[f"{tf} EMA20>50 in Richtung"] = dr * v[:, 0] > 0; F[f"{tf} ueber EMA200 in Richtung"] = dr * v[:, 1] > 0
        F[f"{tf} RSI in Richtung (>50 Long)"] = dr * (v[:, 2] - 50) > 0; F[f"{tf} RSI nicht ueberkauft (<70 Long)"] = np.where(dr == 1, v[:, 2] < 70, v[:, 2] > 30)
        F[f"{tf} ADX > 25"] = v[:, 3] > 25; F[f"{tf} ADX < 20"] = v[:, 3] < 20
        F[f"{tf} Bollinger in Richtung"] = dr * v[:, 4] > 0; F[f"{tf} letzte Kerze in Richtung"] = dr * v[:, 5] > 0
    alle_lv = []
    for blk, Z in L.items():
        z = Z.to_numpy()[j]; poc, vah, val, hh, ll = z[:, 0], z[:, 1], z[:, 2], z[:, 3], z[:, 4]
        F[f"Profil {blk}: ueber POC in Richtung"] = dr * (c - poc) > 0
        F[f"Profil {blk}: im Value Area"] = (c <= vah) & (c >= val)
        F[f"Profil {blk}: ausserhalb Value Area in Richtung"] = np.where(dr == 1, c > vah, c < val)
        alle_lv += [poc, vah, val, hh, ll]
    Lv = np.vstack(alle_lv).T; ab = (Lv - c[:, None]) * dr[:, None]; ab = np.where(ab > 0, ab, np.inf); platz = ab.min(1) / stop
    F["Platz bis naechste Marke >= 1R"] = platz >= 1; F["Platz bis naechste Marke >= 2R"] = platz >= 2; F["Platz bis naechste Marke < 1R"] = platz < 1
    return pd.DataFrame(F)
# ---------- Trade-Sets (streng = im Paket, locker = mehr Trades)
A = pd.read_pickle("nacht/r29_mgc.pkl")
def g29(ses, crv, tmin, filt): return A[(A.m == "MGC") & (A.ses == ses) & (A.crv == crv) & (A.tmin == tmin) & (A.filt == filt)]
def gold(tmin, filt):
    x = pd.concat([g29("crabel", 2, 3 if filt == "ruhig" else tmin, filt), g29("comex0820_15", 3, tmin, filt), g29("london03_15", 3, tmin, filt), g29("asien20_30", 3, tmin, filt)])
    tr = trend_minute("MGC"); t = x.t_ein.to_numpy(np.int64)
    return x.assign(trend_ok=True)
B = pd.read_pickle("nacht/r38_tr.pkl")
def ib(tmin):
    x = B[(B.m == "MNQ") & (B.strat == "S2 IB Limit, Ziel IB-Rand+50% (=75% ab Einstieg) (mit Groessenfilter)")]; return x[x.trend >= tmin]
src = open("nacht/r37.py").read().split("TRAIL = ")[0]
with contextlib.redirect_stdout(io.StringIO()): exec(src)
SETS = {"Gold ruhig (Paket)": ("MGC", gold(3, "ruhig")), "Gold alle Tage T>=2": ("MGC", gold(2, "alle")),
        "MES T>=3 (Paket)": ("ES", orb_tr("ES", 570, 5, (3, 1, 0, 0, 0, 0), lambda F: F["trend"] >= 3)),
        "MES alle": ("ES", orb_tr("ES", 570, 5, (3, 1, 0, 0, 0, 0), lambda F: F["trend"] > -9)),
        "MNQ-IB T>=3 (Paket)": ("MNQ", ib(3)), "MNQ-IB alle": ("MNQ", ib(-9))}
rows = []
for snm, (m, x) in SETS.items():
    x = x.reset_index(drop=True)
    if "dir" not in x:        # Richtung aus Stop/Ergebnis nicht bekannt -> ueber Einstiegskerze bestimmen
        d = markt.lade(m); j = np.searchsorted(d.t.to_numpy(), x.t_ein.to_numpy(np.int64))
        x["dir"] = 0
    x = x[x.dir != 0] if (x.dir != 0).any() else x
    if (x.dir == 0).all(): print("keine Richtung fuer", snm); continue
    F = merkmale(m, x.t_ein.to_numpy(np.int64), x.dir.to_numpy(), x.stop.to_numpy())
    R = x.R.to_numpy(); y = pd.to_datetime(x.t_aus, unit="s").dt.year.to_numpy(); neu = y >= 2024
    b_neu = scalp.pf(R[neu]); b_alt = scalp.pf(R[~neu])
    for fn in F.columns:
        mk = F[fn].to_numpy()
        rows.append(dict(set=snm, filter=fn, n=mk.sum(), anteil=mk.mean(), pf_24_26=scalp.pf(R[mk & neu]), basis_24_26=b_neu, pf_21_23=scalp.pf(R[mk & ~neu]), basis_21_23=b_alt,
                         wr_24_26=(R[mk & neu] > 0).mean()))
    print(snm, len(x), "Basis PF 2024-26", round(b_neu, 2), "2021-23", round(b_alt, 2), flush=True)
e = pd.DataFrame(rows); e.to_pickle("nacht/r41.pkl"); pd.set_option("display.width", 250); pd.set_option("display.max_rows", 400); f = lambda v: f"{v:.2f}"
e["plus_neu"] = e.pf_24_26 - e.basis_24_26; e["plus_alt"] = e.pf_21_23 - e.basis_21_23
for snm in SETS:
    x = e[(e.set == snm) & (e.anteil >= 0.3)].sort_values("plus_neu", ascending=False)
    print(f"\n== {snm}: beste Filter nach 2024-2026 (mind. 30 % der Trades bleiben)"); print(x.head(10).drop(columns="set").to_string(index=False, float_format=f))
print("\nAnteil Filter, die 2024-26 helfen UND 2021-23 helfen:", round(((e.plus_neu > 0) & (e.plus_alt > 0)).mean(), 2), "| nur 2024-26:", round(((e.plus_neu > 0) & (e.plus_alt <= 0)).mean(), 2))
