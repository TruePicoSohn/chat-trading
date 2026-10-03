# KEY-LEVEL fuer MNQ (Nutzer-Filter): Vortag RTH (09:30-16:00) VAH/VAL/POC, PDH/PDL; Vorwoche RTH pwVAH/pwVAL/pwPOC; Sitzungs-VWAP (ab 18:00) und Wochen-VWAP (ab So 18:00).
# Volumenprofil aus 1m-Kerzen: Volumen gleichmaessig auf H-L verteilt (1-Punkt-Stufen), Value Area 70 % um den POC. Nur Vergangenheit: Profile vom VORtag/der VORwoche,
# VWAPs bis zur VORIGEN Minute. Ergebnis: Tabelle je 1m-Kerze (Zeit t = Kerzen-Beginn, UTC-Sekunden) mit allen Level-Preisen (Preise der 1m-Reihe, rueckwaerts angepasst).
import sys; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd, markt
LEVEL = ["VAH", "VAL", "POC", "PDH", "PDL", "pwVAH", "pwVAL", "pwPOC", "VWAP Sitzung", "VWAP Woche"]
def profil(h, l, v, schritt=1.0):
    lo = np.floor(l.min()); hi = np.ceil(h.max()); bins = np.arange(lo, hi + schritt, schritt); vol = np.zeros(len(bins))
    for a, b, w in zip(l, h, v):
        i0, i1 = int((np.floor(a) - lo) / schritt), int((np.ceil(b) - lo) / schritt); n = max(i1 - i0 + 1, 1); vol[i0:i0 + n] += w / n
    p = int(vol.argmax()); tot = vol.sum(); a, b = p, p; s = vol[p]
    while s < 0.7 * tot and (a > 0 or b < len(vol) - 1):
        va = vol[a - 1] if a > 0 else -1; vb = vol[b + 1] if b < len(vol) - 1 else -1
        if vb >= va: b += 1; s += vb
        else: a -= 1; s += va
    return bins[p], bins[b], bins[a]          # POC, VAH, VAL
def bauen():
    d = markt.lade("MNQ").reset_index(drop=True); ny = pd.to_datetime(d.t, unit="s", utc=True).dt.tz_convert("America/New_York")
    mi = (ny.dt.hour * 60 + ny.dt.minute).to_numpy(); ses = (ny + pd.Timedelta(hours=6)).dt.strftime("%Y-%m-%d").to_numpy()
    sesd = pd.to_datetime(pd.Series(ses)); woche = (sesd - pd.to_timedelta(sesd.dt.dayofweek, unit="D")).dt.strftime("%Y-%m-%d").to_numpy()   # Montag der Sitzungswoche
    rth = (mi >= 570) & (mi < 960); D = pd.DataFrame(dict(ses=ses, wo=woche, h=d.h, l=d.l, c=d.c, v=d.v.astype(float), rth=rth))
    tag = {}
    for s_, g in D[D.rth].groupby("ses"):
        poc, vah, val = profil(g.h.to_numpy(), g.l.to_numpy(), g.v.to_numpy()); tag[s_] = (vah, val, poc, g.h.max(), g.l.min())
    wo = {}
    for w_, g in D[D.rth].groupby("wo"):
        poc, vah, val = profil(g.h.to_numpy(), g.l.to_numpy(), g.v.to_numpy()); wo[w_] = (vah, val, poc)
    tage = sorted(tag); vt = {t: tag[tage[i - 1]] for i, t in enumerate(tage) if i > 0}
    wochen = sorted(wo); vw_ = {w: wo[wochen[i - 1]] for i, w in enumerate(wochen) if i > 0}
    out = pd.DataFrame({"t": d.t.to_numpy()})
    for j, k in enumerate(["VAH", "VAL", "POC", "PDH", "PDL"]): out[k] = pd.Series(ses).map(lambda s: vt.get(s, (np.nan,) * 5)[j]).to_numpy()
    for j, k in enumerate(["pwVAH", "pwVAL", "pwPOC"]): out[k] = pd.Series(woche).map(lambda w: vw_.get(w, (np.nan,) * 3)[j]).to_numpy()
    tp = ((d.h + d.l + d.c) / 3).to_numpy(); v = d.v.to_numpy(float)
    for k, key in (("VWAP Sitzung", ses), ("VWAP Woche", woche)):
        g = pd.Series(key); cpv = pd.Series(tp * v).groupby(g).cumsum(); cv = pd.Series(v).groupby(g).cumsum()
        out[k] = (cpv / cv.replace(0, np.nan)).groupby(g).shift(1).to_numpy()          # bis zur vorigen Minute
    out["c"] = d.c.to_numpy(); out.to_parquet("nacht/levels_mnq.parquet"); return out
if __name__ == "__main__":
    o = bauen(); print(o.dropna().tail(3).round(2).to_string()); print(len(o))
