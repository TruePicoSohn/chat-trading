# Tages-Volumenblöcke der letzten N Tage (je Tag eigenes Profil: POC/VAH/VAL/Hoch/Tief) als Levels auf 1m
import sys; sys.path.insert(0, ".")
import numpy as np, pandas as pd, itertools, lib, scalp, levels1m
exec(open("levelscalp.py").read().split("Z = {")[0].replace("LV = levels1m.profil_levels(d, tick, SESS)\nd = d.join(LV, on=\"tag\")\n", ""))
R = levels1m.profil_levels(d, tick, SESS, roh=True).set_index("tag")   # Profil je Tag (unverschoben)
tage = R.index.to_numpy(); TYP = ["poc", "vah", "val", "ph", "pl"]
NMAX = 20
# Fuer jeden Tag t und Abstand j: Level von Tag t-j (gleicher Kontrakt), plus "nackt" = zwischen t-j+1..t-1 nicht beruehrt
hl = d.groupby("tag").agg(h=("h", "max"), l=("l", "min"), sym=("sym", "last"))
alle_tage = hl.index.to_numpy(); pos = {t: i for i, t in enumerate(alle_tage)}
rec = []
for t in alle_tage:
    i = pos[t]
    for j in range(1, NMAX + 1):
        if i - j < 0: break
        q = alle_tage[i - j]
        if q not in R.index or R.loc[q, "sym"] != hl.loc[t, "sym"]: continue
        zw = alle_tage[i - j + 1:i]
        H = hl.loc[zw, "h"].to_numpy(); Lw = hl.loc[zw, "l"].to_numpy()
        for ty in TYP:
            p = R.loc[q, ty]
            rec.append((t, j, ty, p, not ((Lw <= p) & (H >= p)).any()))
LV = pd.DataFrame(rec, columns=["tag", "j", "typ", "px", "nackt"])
print("Levels:", len(LV), "nackt-Anteil je typ:", LV.groupby("typ").nackt.mean().round(2).to_dict(), flush=True)

def sig_level(art, px_col, ab, von, bis):
    L = px_col; tz = (d.nymin >= von) & (d.nymin < bis) & (ptag == d.tag) & L.notna()
    up = d.trend >= ab; dn = d.trend <= -ab
    if art == "Abpraller":
        sL = tz & up & (pc > L) & (d.l <= L) & (d.c > L) & (d.c > d.o)
        sS = tz & dn & (pc < L) & (d.h >= L) & (d.c < L) & (d.c < d.o)
        stL = d.c - np.minimum(d.l, L) + 2 * tick; stS = np.maximum(d.h, L) - d.c + 2 * tick
    else:
        sL = tz & up & (pc <= L) & (d.c > L); sS = tz & dn & (pc >= L) & (d.c < L)
        stL = d.c - lo5 + 2 * tick; stS = hi5 - d.c + 2 * tick
    out = []
    for s, dr, st in ((sL, 1, stL), (sS, -1, stS)):
        out.append(d.loc[s, ["tag", "t_close"]].assign(stop=st[s], dir=dr))
    return pd.concat(out)

def sammle(art, ab, von, bis, N, nur_nackt, typen):
    x = LV[(LV.j <= N) & LV.typ.isin(typen)]
    if nur_nackt: x = x[x.nackt]
    out = []
    for (j, ty), g in x.groupby(["j", "typ"]):
        col = d.tag.map(g.set_index("tag").px)
        s = sig_level(art, col, ab, von, bis)
        out.append(s.assign(j=j, typ=ty).groupby(["tag", "dir"]).head(1))   # erste Beruehrung je Level und Richtung
    return pd.concat(out) if out else pd.DataFrame()

Z = {"NY": (8*60+20, 16*60), "03-16": (3*60, 16*60)}
TS = {"alle5": TYP, "POC": ["poc"], "VA": ["vah", "val"], "HL": ["ph", "pl"]}
for art, ab, (zn, (v, b)), N, nn, (tsn, ts) in itertools.product(("Ausbruch", "Abpraller"), (3, 5), Z.items(), (1, 5, 20), (False, True), TS.items()):
    if N == 1 and nn: continue
    sig = sammle(art, ab, v, b, N, nn, ts)
    if sig.empty: continue
    for k in (1.5, 2, 3):
        bewerte(f"{art} {tsn} N{N}{' nackt' if nn else ''}", sig, k, dict(trend=ab, zeit=zn))
e = pd.DataFrame(rows); e.to_pickle("multilevel.pkl"); pd.to_pickle(alle, "multilevel_tr.pkl")
pd.set_option("display.width", 260); pd.set_option("display.max_rows", 500)
f = lambda x: f"{x:.2f}"
print("Varianten:", len(e), "Anteil PF>1:", round((e.pf > 1).mean(), 2))
print(e[e.n >= 150].sort_values("pf", ascending=False).head(30).drop(columns=["avgR"]).to_string(float_format=f))
e["art"] = e.name.str.split().str[0]; e["N"] = e.name.str.extract(r"N(\d+)")[0]; e["nackt"] = e.name.str.contains("nackt")
e["ts"] = e.name.str.split().str[1]
for c in ("art", "ts", "N", "nackt", "trend", "zeit", "k"):
    print(c, e.groupby(c)[["pf", "pfL", "pfS"]].median().round(3).to_dict("index"))
