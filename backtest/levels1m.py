# Volumenprofil je Handelstag aus 1m-Kerzen (Volumen gleichmaessig auf die Ticks von Tief bis Hoch verteilt)
# Tag = Globex-Sitzung 18:00-17:00 NY ("rth": nur 08:20-13:30 NY). Levels gelten fuer den FOLGETAG.
import sys; sys.path.insert(0, ".")
import numpy as np, pandas as pd, lib, markt
def profil_levels(d, tick, sitzung="voll", roh=False):
    x = d if sitzung == "voll" else d[(d.nymin >= 8*60+20) & (d.nymin < 13*60+30)]
    lo = np.round(x.l.to_numpy() / tick).astype(np.int64); hi = np.round(x.h.to_numpy() / tick).astype(np.int64)
    n = hi - lo + 1; q = x.v.to_numpy() / n
    rep = np.repeat(np.arange(len(x)), n)
    px = np.repeat(lo, n) + (np.arange(len(rep)) - np.repeat(np.cumsum(n) - n, n))
    df = pd.DataFrame({"tag": x.tag.to_numpy()[rep], "sym": x.sym.to_numpy()[rep], "pst": px, "q": np.repeat(q, n)})
    vp = df.groupby(["tag", "sym", "pst"]).q.sum().reset_index()
    hl = x.groupby("tag").agg(h=("h", "max"), l=("l", "min"), sym=("sym", "last"), nsym=("sym", "nunique"))
    rows = []
    for (tag, sym), g in vp.groupby(["tag", "sym"]):
        if hl.loc[tag, "nsym"] > 1 or hl.loc[tag, "sym"] != sym: continue
        s = g.set_index("pst").q
        poc, vah, val = lib.value_area(s * 1.0)            # value_area teilt durch 10 -> Tickeinheit anpassen
        f = tick * 10
        rows.append(dict(tag=tag, sym=sym, poc=poc*f, vah=vah*f, val=val*f, ph=hl.loc[tag, "h"], pl=hl.loc[tag, "l"]))
    L = pd.DataFrame(rows).sort_values("tag").reset_index(drop=True)
    if roh: return L
    # auf Folgetag schieben (nur wenn gleicher Kontrakt)
    nxt = L.shift(1)
    L = pd.DataFrame({"tag": L.tag, "ok": L.sym == nxt.sym, "poc": nxt.poc, "vah": nxt.vah, "val": nxt.val,
                      "pdh": nxt.ph, "pdl": nxt.pl})
    L = L[L.ok].drop(columns="ok").set_index("tag")
    # Vorwoche: Profil der Vorwoche waere aufwendiger -> Wochenhoch/-tief der Vorwoche
    return L
if __name__ == "__main__":
    d = markt.lade("MGC"); L = profil_levels(d, 0.1)
    echt = pd.read_parquet("levels.parquet").dropna(subset=["poc"])
    j = L.join(echt[["poc", "vah", "val"]], rsuffix="_tick", how="inner")
    for c in ("poc", "vah", "val"): print(c, "mittl. Abweichung 1m-Naeherung vs Tickprofil (Punkte):", round((j[c]-j[c+"_tick"]).abs().median(), 2), "n", len(j))
    print(L.tail())
