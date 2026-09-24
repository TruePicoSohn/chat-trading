"""Signal-Erzeugung. Jede Funktion liefert Auftraege (DataFrame) fuer lib.backtest."""
import numpy as np, pandas as pd
import lib

FENSTER = {  # New-York-Minuten, Einstieg nur wenn Signal darin
    "alle":   [(18 * 60, 24 * 60), (0, 16 * 60)],
    "asien":  [(18 * 60, 24 * 60), (0, 2 * 60)],
    "london": [(2 * 60, 8 * 60)],
    "ny":     [(8 * 60, 12 * 60)],
    "nypm":   [(12 * 60, 16 * 60)],
    "lon+ny": [(2 * 60, 12 * 60)],
}
def im_fenster(nymin, name):
    ok = np.zeros(len(nymin), bool)
    for a, b in FENSTER[name]: ok |= (nymin >= a) & (nymin < b)
    return ok

def levels_je_tag(L, mit_vwap=None):
    """dict tag -> sortiertes Array aller Key Levels dieses Tages."""
    out = {}
    for tag, r in L.iterrows():
        if not r["gueltig"]: continue
        v = [r[n] for n in lib.LEVELNAMEN if n in r and pd.notna(r[n])]
        out[tag] = np.sort(np.array(v, float))
    return out

def ziel_naechstes_level(lv, ein, d, stopP, minR, maxR):
    """Abstand zum naechsten Level in Handelsrichtung, mindestens minR, hoechstens maxR (in R)."""
    if lv is None or len(lv) == 0: return maxR * stopP
    if d == 1: kand = lv[lv >= ein + minR * stopP] - ein
    else:      kand = ein - lv[lv <= ein - minR * stopP]
    if len(kand) == 0: return maxR * stopP
    return float(min(kand.min(), maxR * stopP))

# ------------------------------------------------------------------ Familie 1
def level_fvg(k, L, LV, tf_bars_atr, tol, puffer, zielmodus, minGap, fenster, gueltig_bars=48):
    """k: n-Minuten-Kerzen. Bullisches FVG, dessen Unterkante hoechstens tol ueber einem Key Level liegt
    oder das ein Key Level enthaelt -> Limit-Kauf an der Oberkante, Stop unter Gap/Level - puffer."""
    fv = lib.fvgs(k, minGr=minGap)
    tc = k["tc"].to_numpy(); nym = k["nymin"].to_numpy()
    rows = []
    for r in fv.itertuples():
        lv = LV.get(r.tag)
        if lv is None: continue
        if not im_fenster(np.array([nym[r.idx]]), fenster)[0]: continue
        if r.richtung == 1:
            nah = lv[(lv <= r.oben) & (lv >= r.unten - tol)]
            if len(nah) == 0: continue
            ein = r.oben; stopPx = min(r.unten, nah.min()) - puffer
        else:
            nah = lv[(lv >= r.unten) & (lv <= r.oben + tol)]
            if len(nah) == 0: continue
            ein = r.unten; stopPx = max(r.oben, nah.max()) + puffer
        stopP = abs(ein - stopPx)
        if stopP < 0.5: continue
        zielP = ziel_aus_modus(zielmodus, lv, ein, r.richtung, stopP)
        bis = tc[min(r.idx + gueltig_bars, len(tc) - 1)]
        rows.append((tc[r.idx], r.richtung, 1, ein, stopP, zielP, bis))
    return pd.DataFrame(rows, columns=["t", "dir", "typ", "px", "stop", "ziel", "bis"])

def ziel_aus_modus(modus, lv, ein, d, stopP):
    if modus == "level": return ziel_naechstes_level(lv, ein, d, stopP, 1.0, 4.0)
    return float(modus) * stopP

# ------------------------------------------------------------------ IFVG-Ereignisse
def ifvg_ereignisse(k, max_alter=30, minGap=0.0):
    """Ein FVG wird invertiert, wenn eine spaetere Kerze auf der anderen Seite schliesst.
    Bullische Inversion (dir +1): bearisches FVG, Schluss ueber seiner Oberkante.
    Rueckgabe: Zeit (Kerzenschluss), dir, Extrem seit FVG-Entstehung (fuer den Stop), Zone."""
    o, h, l, c = (k[x].to_numpy() for x in "ohlc")
    tag = k["tag"].to_numpy(); tc = k["tc"].to_numpy(); nym = k["nymin"].to_numpy()
    aktiv = []  # (richtung, unten, oben, idx_entstehung)
    ev = []
    for i in range(len(k)):
        if i >= 1 and tag[i] != tag[i - 1]: aktiv = []
        neu = []
        for (r, u, ob, i0) in aktiv:
            if i - i0 > max_alter: continue
            if r == -1 and c[i] > ob:          # bearisches FVG nach oben durchbrochen -> Long
                ev.append((tc[i], 1, l[i0 - 2:i + 1].min(), u, ob, i, nym[i], tag[i], c[i]))
                continue
            if r == 1 and c[i] < u:            # bullisches FVG nach unten durchbrochen -> Short
                ev.append((tc[i], -1, h[i0 - 2:i + 1].max(), u, ob, i, nym[i], tag[i], c[i]))
                continue
            neu.append((r, u, ob, i0))
        aktiv = neu
        if i >= 2 and tag[i] == tag[i - 2]:
            if l[i] > h[i - 2] and l[i] - h[i - 2] >= minGap: aktiv.append((1, h[i - 2], l[i], i))
            if h[i] < l[i - 2] and l[i - 2] - h[i] >= minGap: aktiv.append((-1, h[i], l[i - 2], i))
    return pd.DataFrame(ev, columns=["t", "dir", "extrem", "unten", "oben", "idx", "nymin", "tag", "c"])

# ------------------------------------------------------------------ Familie 2
def htf_fvg_ifvg(ev, htf, LV, puffer, zielmodus, fenster, nur_level=False, tol=1.0, gueltig_bars=24):
    """IFVG in Richtung eines hoeheren FVG, waehrend der Kurs (Extrem) im hoeheren FVG war."""
    fv = lib.fvgs(htf)
    fv["t_bis"] = fv["t_ab"] + gueltig_bars * (htf["tc"].iloc[0] - htf["t"].iloc[0])
    ev = ev[im_fenster(ev["nymin"].to_numpy(), fenster)]
    rows = []
    for tag, e in ev.groupby("tag"):
        z = fv[fv["tag"] == tag]
        if z.empty: continue
        lv = LV.get(tag)
        for r in e.itertuples():
            m = z[(z["richtung"] == r.dir) & (z["t_ab"] <= r.t) & (z["t_bis"] >= r.t)
                  & (r.extrem <= z["oben"]) & (r.extrem >= z["unten"])] if r.dir == 1 else \
                z[(z["richtung"] == r.dir) & (z["t_ab"] <= r.t) & (z["t_bis"] >= r.t)
                  & (r.extrem >= z["unten"]) & (r.extrem <= z["oben"])]
            if m.empty: continue
            if nur_level:
                if lv is None: continue
                if not any(((lv >= zz.unten - tol) & (lv <= zz.oben + tol)).any() for zz in m.itertuples()): continue
            rows.append(signal_zeile(r, lv, puffer, zielmodus))
    return pd.DataFrame([x for x in rows if x], columns=["t", "dir", "typ", "px", "stop", "ziel", "bis"])

def signal_zeile(r, lv, puffer, zielmodus, ein_schaetz=None):
    ein = r.c                                        # Einstieg ~ Schluss der Inversionskerze
    stopPx = r.extrem - r.dir * puffer
    stopP = abs(ein - stopPx)
    if stopP < 0.5 or stopP > 40: return None
    return (r.t, r.dir, 0, 0.0, stopP, ziel_aus_modus(zielmodus, lv, ein, r.dir, stopP), 0)

# ------------------------------------------------------------------ Familie 3
def sweep_ifvg(ev, m1, LV, puffer, zielmodus, fenster, rueck=30):
    """IFVG-Long, wenn in den letzten `rueck` Minuten ein Key Level nach unten durchstochen wurde
    und der Kurs wieder darueber ist (Short spiegelbildlich)."""
    ev = ev[im_fenster(ev["nymin"].to_numpy(), fenster)]
    t1 = m1["t"].to_numpy(); lo = m1["l"].to_numpy(); hi = m1["h"].to_numpy()
    rows = []
    for r in ev.itertuples():
        lv = LV.get(r.tag)
        if lv is None: continue
        a = np.searchsorted(t1, r.t - rueck * 60); b = np.searchsorted(t1, r.t)
        if b <= a: continue
        if r.dir == 1:
            tief = lo[a:b].min(); ok = lv[(lv > tief) & (lv < r.oben)]
        else:
            hoch = hi[a:b].max(); ok = lv[(lv < hoch) & (lv > r.unten)]
        if len(ok) == 0: continue
        z = signal_zeile(r, lv, puffer, zielmodus)
        if z: rows.append(z)
    return pd.DataFrame(rows, columns=["t", "dir", "typ", "px", "stop", "ziel", "bis"])

def htf_treffer(ev, htf, LV, tol=1.0, gueltig_bars=24):
    """Vektorisierte Version: pro Handelstag Ereignisse x HTF-FVGs als Matrix."""
    fv = lib.fvgs(htf)
    dauer = int(htf["tc"].iloc[0] - htf["t"].iloc[0])
    fv["t_bis"] = fv["t_ab"] + gueltig_bars * dauer
    inH = np.zeros(len(ev), bool); inL = np.zeros(len(ev), bool)
    evi = ev.reset_index(drop=True)
    fvg_by_tag = {t: g for t, g in fv.groupby("tag")}
    for tag, e in evi.groupby("tag"):
        z = fvg_by_tag.get(tag)
        if z is None: continue
        et = e["t"].to_numpy()[:, None]; ed = e["dir"].to_numpy()[:, None]; ex = e["extrem"].to_numpy()[:, None]
        m = ((z["richtung"].to_numpy()[None, :] == ed) & (z["t_ab"].to_numpy()[None, :] <= et)
             & (z["t_bis"].to_numpy()[None, :] >= et)
             & (ex <= z["oben"].to_numpy()[None, :]) & (ex >= z["unten"].to_numpy()[None, :]))
        idx = e.index.to_numpy()
        inH[idx] = m.any(axis=1)
        lv = LV.get(tag)
        if lv is not None and len(lv):
            nahL = ((lv[None, :] >= z["unten"].to_numpy()[:, None] - tol)
                    & (lv[None, :] <= z["oben"].to_numpy()[:, None] + tol)).any(axis=1)
            inL[idx] = (m & nahL[None, :]).any(axis=1)
    out = evi.copy(); out["inHTF"] = inH; out["htfLevel"] = inL
    return out

def auftraege_aus(ev, LV, puffer, zielmodus, fenster):
    """Market-Auftraege aus IFVG-Ereignissen im Zeitfenster."""
    ev = ev[im_fenster(ev["nymin"].to_numpy(), fenster)]
    rows = [signal_zeile(r, LV.get(r.tag), puffer, zielmodus) for r in ev.itertuples()]
    return pd.DataFrame([x for x in rows if x], columns=["t", "dir", "typ", "px", "stop", "ziel", "bis"])
