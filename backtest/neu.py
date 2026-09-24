"""Neue kombinierte Strategien aus den bisherigen Erkenntnissen. Pruefung wie buch.py:
Auswahl nur 2021-2023, Pruefung 2024-2026, pro Markt."""
import sys; sys.path.insert(0, "/tmp/claude-0/-home-user-chat-trading/753563d0-4c33-5f8a-8539-feba54a2882c/scratchpad/mgc")
import numpy as np, pandas as pd, itertools, lib, buch, guide, strat
from markt import SPEC
ema, sma = guide.ema, buch.sma

def htf_auf(k, khtf, werte):
    """Wert der hoeheren Zeitebene, der beim Schluss jeder k-Kerze bekannt ist."""
    j = np.searchsorted(khtf["tc"].to_numpy(), k["tc"].to_numpy(), side="right") - 1
    return np.where(j >= 0, np.asarray(werte)[np.clip(j, 0, None)], np.nan)

def einzel_trends(k):
    c = k["c"].to_numpy()
    s1 = np.sign(c - sma(c, 50))
    m = ema(c, 12) - ema(c, 26); s2 = np.sign(m - ema(m, 9))
    s3 = buch.s_kanal(k, 20, "ausbruch")
    s4 = buch.s_tsmom(k, 16)
    s5 = np.sign(ema(c, 5) - ema(c, 13))
    return np.nan_to_num(np.vstack([s1, s2, s3, s4, s5]))

def ensemble(k, schwelle):
    s = einzel_trends(k).sum(axis=0)
    return np.where(s >= schwelle, 1, np.where(s <= -schwelle, -1, 0))

def mit_adx(pos, k, khtf, schwelle):
    a, _, _ = guide.adx(khtf); a = htf_auf(k, khtf, a)
    return np.where(a > schwelle, pos, 0)

def mit_htf_trend(pos, k, khtf, T=50):
    c = khtf["c"].to_numpy(); t = htf_auf(k, khtf, np.sign(c - sma(c, T)))
    return np.where(np.sign(pos) == t, pos, 0)

def mit_vola(pos, k, faktor):
    a = k["atr"].to_numpy(); ref = pd.Series(a).rolling(200).median().to_numpy()
    return np.where(a > faktor * ref, pos, 0)

def mit_sitzung(pos, k, fenster):
    return np.where(strat.im_fenster(k["nymin"].to_numpy(), fenster), pos, 0) if fenster != "alle" else pos

def rsi(c, n=2):
    d = np.diff(c, prepend=c[0]); up = pd.Series(np.clip(d, 0, None)).ewm(alpha=1 / n, adjust=False).mean()
    dn = pd.Series(np.clip(-d, 0, None)).ewm(alpha=1 / n, adjust=False).mean()
    return (100 - 100 / (1 + up / dn.replace(0, np.nan))).fillna(50).to_numpy()

def ruecksetzer(k, khtf, unten, raus):
    """RSI(2) unter `unten` im Aufwaertstrend (hoehere Zeitebene ueber SMA50) -> Long, raus wenn RSI > raus.
    Short spiegelbildlich."""
    c = k["c"].to_numpy(); r = rsi(c)
    ch = khtf["c"].to_numpy(); tr = htf_auf(k, khtf, np.sign(ch - sma(ch, 50)))
    pos = np.zeros(len(c)); cur = 0; tag = k["tag"].to_numpy()
    for i in range(len(c)):
        if i and tag[i] != tag[i - 1]: cur = 0
        if cur == 1 and r[i] > raus: cur = 0
        elif cur == -1 and r[i] < 100 - raus: cur = 0
        if cur == 0:
            if tr[i] == 1 and r[i] < unten: cur = 1
            elif tr[i] == -1 and r[i] > 100 - unten: cur = -1
        pos[i] = cur
    return pos

if __name__ == "__main__":
    M = {m: buch.Markt(m) for m in SPEC}
    for mk in M.values():
        mk.K[240] = lib.kerzen(mk.d, 240); mk.K[240]["atr"] = lib.atr(mk.K[240], 14)
    print("geladen", flush=True)
    rows = []; monat = {}
    def rec(m, mk, name, n, pos):
        for ri in ("beide", "nurLong"):
            p2 = np.where(pos > 0, pos, 0) if ri == "nurLong" else pos
            tr = mk.handel(n, p2)
            if tr.empty: continue
            ist = tr[tr.t < buch.GRENZE]; oos = tr[tr.t >= buch.GRENZE]
            rows.append(dict(fam=name.split("|")[0], par=name, tf=n, markt=m, richtung=ri, n=len(tr), proMon=len(tr) / 60,
                             pf_is=buch.pf(ist.R.to_numpy()), pf_oos=buch.pf(oos.R.to_numpy()),
                             sumR_is=ist.R.sum(), sumR_oos=oos.R.sum(), wr=(tr.R > 0).mean()))
            mo = pd.to_datetime(tr["t"], unit="s").dt.to_period("M")
            monat[(m, f"{name} {n}m {ri}")] = (tr.groupby(mo)["R"].sum(), tr.groupby(mo)["R"].size())
    for m, mk in M.items():
        for n in (15, 30, 60):
            k = mk.K[n]; kh = mk.K[240]
            for sw, fe in itertools.product((3, 4, 5), ("alle", "ny", "lon+ny")):
                base = mit_sitzung(ensemble(k, sw), k, fe)
                rec(m, mk, f"N1 Ensemble|sw={sw} {fe}", n, base)
                for ad in (20, 25):
                    rec(m, mk, f"N2 Ensemble+ADX4h|sw={sw} adx={ad} {fe}", n, mit_adx(base, k, kh, ad))
                rec(m, mk, f"N2b Ensemble+4h-Trend|sw={sw} {fe}", n, mit_htf_trend(base, k, kh))
                for vf in (1.0, 1.2):
                    rec(m, mk, f"N3 Ensemble+Vola|sw={sw} vola>{vf} {fe}", n, mit_vola(base, k, vf))
            for un, ra, fe in itertools.product((5, 10, 20), (50, 70), ("alle", "ny", "lon+ny")):
                rec(m, mk, f"N4 Ruecksetzer RSI2|<{un} raus>{ra} {fe}", n, mit_sitzung(ruecksetzer(k, kh, un, ra), k, fe))
        print(m, len(rows), flush=True)
    pd.DataFrame(rows).to_pickle(lib.HIER + "neu_ergeb.pkl"); pd.to_pickle(monat, lib.HIER + "neu_monat.pkl"); print("FERTIG")
