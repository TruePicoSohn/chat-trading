"""Backtest-Bausteine fuer MGC auf echten Ticks.

Ausfuehrung auf Sekundenkerzen:
  - Market-Einstieg: erste Sekunde NACH dem Signal, Eroeffnung + 1 Tick Schlupf
  - Limit-Einstieg/-Ziel: nur gefuellt, wenn der Kurs 1 Tick DURCH den Preis handelt
  - Stop: Stop-Preis (bzw. schlechtere Eroeffnung bei Luecke) + 1 Tick Schlupf
  - Stop und Ziel in derselben Sekunde: Stop zaehlt
  - Gebuehr 1,24 $ pro Kontrakt hin und zurueck
  - Tagesschluss: spaetestens 16:10 New York wird zum Markt geschlossen
"""
import numpy as np, pandas as pd
from numba import njit

TICK = 0.1
PV = 10.0          # $ pro Punkt (MGC)
FEE = 1.24         # $ pro Kontrakt hin und zurueck
HIER = "/tmp/claude-0/-home-user-chat-trading/753563d0-4c33-5f8a-8539-feba54a2882c/scratchpad/mgc/"

# ------------------------------------------------------------------ Daten
def lade():
    sek = pd.read_parquet(HIER + "sek.parquet")
    mn = pd.read_parquet(HIER + "min.parquet")
    vp = pd.read_parquet(HIER + "vp.parquet")
    for d in (sek, mn):
        k = "sek" if "sek" in d else "t"
        ny = pd.to_datetime(d[k].to_numpy(), unit="s", utc=True).tz_convert("America/New_York")
        d["nymin"] = ny.hour * 60 + ny.minute
        d["dow"] = ny.dayofweek
    return sek, mn, vp

def value_area(q_by_px, anteil=0.70):
    """q_by_px: Series Preisstufe (int, Preis*10) -> Volumen. Gibt POC, VAH, VAL (Preise)."""
    px = q_by_px.index.to_numpy(); q = q_by_px.to_numpy().astype(float)
    order = np.argsort(px); px = px[order]; q = q[order]
    i = int(np.argmax(q)); lo = hi = i; ges = q.sum(); akt = q[i]
    while akt < anteil * ges and (lo > 0 or hi < len(q) - 1):
        up = q[hi + 1] if hi < len(q) - 1 else -1
        dn = q[lo - 1] if lo > 0 else -1
        if up >= dn: hi += 1; akt += up
        else: lo -= 1; akt += dn
    return px[i] / 10, px[hi] / 10, px[lo] / 10

def tageslevels(mn, vp):
    """Levels, die fuer einen Handelstag gelten (alles vom Vortag bzw. der Vorwoche)."""
    tage = np.sort(mn["tag"].unique())
    ohlc = mn.groupby("tag").agg(h=("h", "max"), l=("l", "min"), o=("o", "first"), sym=("sym", "last"),
                                 nsym=("sym", "nunique"))
    prof = {}
    for (tag, sym), g in vp.groupby(["tag", "sym"]):
        prof[(tag, sym)] = g.set_index("pst")["q"]
    woche = {t: (pd.Timestamp(t, unit="D") - pd.Timedelta(days=pd.Timestamp(t, unit="D").dayofweek)).value
             for t in tage}
    rows = []
    for i, t in enumerate(tage):
        r = {"tag": t, "gueltig": False}
        if i == 0: rows.append(r); continue
        v = tage[i - 1]; sym = ohlc.loc[t, "sym"]
        if ohlc.loc[v, "sym"] != sym or ohlc.loc[t, "nsym"] > 1 or ohlc.loc[v, "nsym"] > 1:
            rows.append(r); continue            # Kontraktwechsel: Levels nicht vergleichbar
        poc, vah, val = value_area(prof[(v, sym)])
        r.update(gueltig=True, pdh=ohlc.loc[v, "h"], pdl=ohlc.loc[v, "l"], poc=poc, vah=vah, val=val)
        # Vorwoche
        vw = [x for x in tage[:i] if woche[x] == woche[t] - 7 * 86_400_000_000_000]
        if vw and all(ohlc.loc[x, "sym"] == sym for x in vw):
            q = pd.concat([prof[(x, sym)] for x in vw]).groupby(level=0).sum()
            p2, h2, l2 = value_area(q)
            r.update(pwpoc=p2, pwvah=h2, pwval=l2, pwh=max(ohlc.loc[x, "h"] for x in vw),
                     pwl=min(ohlc.loc[x, "l"] for x in vw))
        dieWoche = [x for x in tage[:i + 1] if woche[x] == woche[t]]
        r["wopen"] = ohlc.loc[dieWoche[0], "o"] if ohlc.loc[dieWoche[0], "sym"] == sym else np.nan
        rows.append(r)
    return pd.DataFrame(rows).set_index("tag")

LEVELNAMEN = ["pdh", "pdl", "poc", "vah", "val", "pwpoc", "pwvah", "pwval", "pwh", "pwl", "wopen"]

def vwap_spalten(mn):
    tp = (mn["h"] + mn["l"] + mn["c"]) / 3
    pv = tp * mn["v"]
    mn["vwap"] = pv.groupby(mn["tag"]).cumsum() / mn["v"].groupby(mn["tag"]).cumsum()
    wk = pd.to_datetime(mn["tag"], unit="D").dt.to_period("W").astype(str)
    mn["wvwap"] = pv.groupby(wk).cumsum() / mn["v"].groupby(wk).cumsum()
    return mn

def kerzen(mn, n):
    """n-Minuten-Kerzen innerhalb eines Handelstags. t = Startzeit, tc = Schlusszeit."""
    b = mn["t"] // (n * 60) * (n * 60)
    g = mn.groupby([mn["tag"], b])
    k = pd.DataFrame({"o": g["o"].first(), "h": g["h"].max(), "l": g["l"].min(), "c": g["c"].last(),
                      "v": g["v"].sum(), "buy": g["buy"].sum(), "sell": g["sell"].sum()}).reset_index()
    k.columns = ["tag", "t"] + list(k.columns[2:])
    k["tc"] = k["t"] + n * 60
    ny = pd.to_datetime(k["t"], unit="s", utc=True).dt.tz_convert("America/New_York")
    k["nymin"] = ny.dt.hour * 60 + ny.dt.minute
    return k

def atr(k, n=14):
    pc = k["c"].shift()
    tr = np.maximum(k["h"] - k["l"], np.maximum((k["h"] - pc).abs(), (k["l"] - pc).abs()))
    return tr.rolling(n).mean()

def fvgs(k, minGr=0.0):
    """Fair Value Gaps. Rueckgabe: DataFrame mit richtung (+1 bullisch), unten, oben, t_ab (gueltig ab)."""
    h, l = k["h"].to_numpy(), k["l"].to_numpy()
    tag = k["tag"].to_numpy(); tc = k["tc"].to_numpy()
    out = []
    for i in range(2, len(k)):
        if tag[i] != tag[i - 2]: continue
        if l[i] > h[i - 2] and l[i] - h[i - 2] >= minGr:
            out.append((1, h[i - 2], l[i], tc[i], tag[i], i))
        if h[i] < l[i - 2] and l[i - 2] - h[i] >= minGr:
            out.append((-1, h[i], l[i - 2], tc[i], tag[i], i))
    return pd.DataFrame(out, columns=["richtung", "unten", "oben", "t_ab", "tag", "idx"])

# ------------------------------------------------------------------ Ausfuehrung
@njit(cache=True)
def simuliere(st, so, sh, sl, sc, snymin,
              o_t, o_dir, o_typ, o_px, o_stop, o_ziel, o_bis, flatmin, tick, pv, fee):
    """Arbeitet Auftraege der Reihe nach ab, immer nur eine Position.
    o_typ 0 = Market (erste Sekunde nach o_t), 1 = Limit bei o_px (gueltig bis o_bis).
    o_stop/o_ziel sind ABSTAENDE in Punkten ab Fuellpreis (Ziel <= 0: kein Ziel).
    Rueckgabe je Auftrag: Status (0 nicht gefuellt/uebersprungen, 1 gehandelt), Einstieg, Ausstieg,
    Zeiten, Grund (1 Stop, 2 Ziel, 3 Tagesschluss), $-Ergebnis je Kontrakt, Risiko $."""
    n = len(o_t); N = len(st)
    res = np.zeros((n, 8))
    frei_ab = -1
    for k in range(n):
        if o_t[k] < frei_ab: continue
        i = np.searchsorted(st, o_t[k], side="left")    # erste Kerze, die bei/nach dem Signal beginnt
        if i >= N: break
        d = o_dir[k]
        # ---- Einstieg
        fill = -1.0; j = i
        if o_typ[k] == 0:
            if snymin[i] >= flatmin[k] and snymin[i] < 18 * 60: continue
            if st[i] - o_t[k] > 300: continue            # Markt geschlossen / Luecke: verwerfen
            fill = so[i] + d * tick; j = i
        else:
            p = o_px[k]
            while j < N and st[j] <= o_bis[k]:
                if snymin[j] >= flatmin[k] and snymin[j] < 18 * 60: break
                if (d == 1 and sl[j] <= p - tick) or (d == -1 and sh[j] >= p + tick):
                    fill = p if (d == 1 and so[j] >= p) or (d == -1 and so[j] <= p) else so[j]
                    break
                j += 1
            if fill < 0: continue
        stop = fill - d * o_stop[k]
        ziel = fill + d * o_ziel[k] if o_ziel[k] > 0 else (1e12 if d == 1 else -1e12)
        # ---- Verwaltung ab der Einstiegssekunde (Limit: dieselbe Sekunde zaehlt fuer den Stop)
        grund = 0; aus = 0.0; m = j
        while m < N:
            if snymin[m] >= flatmin[k] and snymin[m] < 18 * 60:
                aus = so[m] - d * tick; grund = 3; break
            if m > j and st[m] - st[m - 1] > 3600:           # Tagesende ohne Flat-Kerze
                aus = sc[m - 1] - d * tick; grund = 3; m -= 1; break
            lo = sl[m]; hi = sh[m]
            if d == 1 and lo <= stop:
                aus = min(so[m], stop) - tick; grund = 1; break
            if d == -1 and hi >= stop:
                aus = max(so[m], stop) + tick; grund = 1; break
            if (d == 1 and hi >= ziel + tick) or (d == -1 and lo <= ziel - tick):
                aus = ziel; grund = 2; break
            m += 1
        if grund == 0: break
        res[k, 0] = 1; res[k, 1] = fill; res[k, 2] = aus
        res[k, 3] = st[j]; res[k, 4] = st[min(m, N - 1)]; res[k, 5] = grund
        res[k, 6] = (aus - fill) * d * pv - fee
        res[k, 7] = o_stop[k] * pv
        frei_ab = st[min(m, N - 1)]
    return res

def backtest(sekarr, auftraege, flat=16 * 60 + 10, tick=TICK, pv=PV, fee=FEE):
    """auftraege: DataFrame mit t, dir, typ, px, stop, ziel, bis. Gibt Trades als DataFrame."""
    a = auftraege.sort_values("t").reset_index(drop=True)
    if a.empty: return pd.DataFrame()
    st, so, sh, sl, sc, snm = sekarr
    r = simuliere(st, so, sh, sl, sc, snm,
                  a["t"].to_numpy(np.int64), a["dir"].to_numpy(np.int64), a["typ"].to_numpy(np.int64),
                  a["px"].to_numpy(float), a["stop"].to_numpy(float), a["ziel"].to_numpy(float),
                  a["bis"].to_numpy(np.int64), np.full(len(a), flat, np.int64), tick, pv, fee)
    tr = pd.DataFrame(r, columns=["ok", "ein", "aus", "t_ein", "t_aus", "grund", "usd", "risiko"])
    tr = pd.concat([a, tr], axis=1)
    tr = tr[tr["ok"] == 1].copy()
    tr["R"] = tr["usd"] / tr["risiko"]
    return tr

def auswertung(tr, halb=None):
    """Kennzahlen gesamt und je Haelfte (Grenze halb = Unix-Sekunden)."""
    def k(x):
        if len(x) == 0: return dict(n=0, pf=np.nan, wr=np.nan, sumR=0.0, usd=0.0)
        # PF in R: bei festem Dollar-Risiko pro Trade zaehlt jeder Trade gleich viel
        g = x.loc[x["R"] > 0, "R"].sum(); v = -x.loc[x["R"] < 0, "R"].sum()
        return dict(n=len(x), pf=g / v if v > 0 else np.inf, wr=(x["R"] > 0).mean(),
                    sumR=x["R"].sum(), usd=x["usd"].sum())
    if tr.empty or "t" not in tr:
        leer = k(pd.DataFrame({"R": [], "usd": []}))
        return {"ges": leer, "h1": leer, "h2": leer}
    out = {"ges": k(tr)}
    if halb is not None:
        out["h1"] = k(tr[tr["t"] < halb]); out["h2"] = k(tr[tr["t"] >= halb])
    return out
