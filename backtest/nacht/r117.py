# Runde 117: Nutzer-ORB "CE-Retest". Range = 09:15-09:30 NY (15m-Kerze). Trigger 1: eine 5m-Kerze SCHLIESST ueber Hoch (unter Tief).
# Trigger 2: Kurs kommt zurueck zum CE (50 % der Range). Danach Stop-Order in Richtung des ersten Bruchs:
#   Variante A: Buy-Stop am CE (+1 Tick), also Einstieg, sobald der Kurs das CE wieder zurueckerobert
#   Variante B: Buy-Stop am Range-Hoch (+1 Tick), Einstieg bei erneutem Ausbruch
# Stop = anderes Range-Ende (unter Tief bzw. ueber Hoch) - 1 Tick, Ziel fest k R (Nutzer: 1:4). Ungueltig, wenn vorher das andere Range-Ende
# gerissen wird oder bis zum Ende des Fensters kein Einstieg. Flat 16:10. Kosten 1 Tick Schlupf je Seite + 1,24 $ je Kontrakt und Seite.
#   Variante C: wie A, aber das CE muss per 1m-SCHLUSS gebrochen sein (Buy-Stop liegt dann ueber dem Markt, woertliche Nutzer-Regel)
# Kontrolle "gespiegelt": gleicher Ablauf, aber Einstieg GEGEN den ersten Bruch (Sell-Stop am CE, Stop ueber Hoch).
import sys, numpy as np, pandas as pd; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import markt, scalp, bib
def trades(m, var, k, spiegel=False, bis_min=720, tmin=0):
    tick, pv = markt.SPEC[m]; d, S0, ctx = bib.signale(m); R_, B_, r60, tt = bib.filter_minute(m, d, S0, ctx); minst = 3 * (2 * tick * pv + 1.24) / pv
    t = d.t.to_numpy(); o = d.o.to_numpy(); h = d.h.to_numpy(); l = d.l.to_numpy(); c = d.c.to_numpy(); nm = d.nymin.to_numpy(); tag = d.tag.to_numpy()
    grenzen = np.flatnonzero(np.r_[True, tag[1:] != tag[:-1], True]); out = []
    for a0, a1 in zip(grenzen[:-1], grenzen[1:]):
        x = slice(a0, a1); n_ = nm[x]; rg = (n_ >= 555) & (n_ < 570)
        if rg.sum() < 14: continue
        H = h[x][rg].max(); L = l[x][rg].min(); CE = (H + L) / 2; nach = (n_ >= 570) & (n_ < 1020); i0 = a0 + np.flatnonzero(nach)[0] if nach.any() else None
        if i0 is None: continue
        dr = 0; phase = 0; ein = None
        for i in range(i0, a1):
            if nm[i] >= bis_min and ein is None: break
            if nm[i] >= 970: break
            if phase == 0:  # 5m-Schluss: letzte Minute eines 5m-Blocks
                if nm[i] % 5 == 4 and (i + 1 >= a1 or nm[i + 1] != nm[i] + 1 or True):
                    if c[i] > H: dr = 1; phase = 1
                    elif c[i] < L: dr = -1; phase = 1
                continue
            if phase == 1:  # zurueck zum CE
                if (var != "C" and ((dr == 1 and l[i] <= CE) or (dr == -1 and h[i] >= CE))) or (var == "C" and ((dr == 1 and c[i] < CE) or (dr == -1 and c[i] > CE))):
                    phase = 2
                    if (dr == 1 and l[i] <= L) or (dr == -1 and h[i] >= H): break
                continue
            if phase == 2:
                d2 = -dr if spiegel else dr
                lvl = (CE if var in ("A", "C") else (H if dr == 1 else L)) + d2 * tick
                if spiegel: lvl = CE + d2 * tick
                sl = (L - tick) if d2 == 1 else (H + tick)
                if (dr == 1 and l[i] < L) or (dr == -1 and h[i] > H):
                    if not spiegel: break
                if (d2 == 1 and h[i] >= lvl) or (d2 == -1 and l[i] <= lvl):
                    fill = (max(lvl, o[i]) if d2 == 1 else min(lvl, o[i])) + d2 * tick; risk = abs(fill - sl)
                    if risk < minst: break
                    if tmin and dr * tt[i] < tmin: break
                    ziel = fill + d2 * k * risk if k else np.nan; ein = i; res = None
                    # Einstiegsminute: Stop zuerst (konservativ)
                    if (d2 == 1 and l[i] <= sl) or (d2 == -1 and h[i] >= sl): res = sl - d2 * tick
                    j = i + 1
                    while res is None and j < a1:
                        if nm[j] >= 970: res = c[j - 1]; break
                        if (d2 == 1 and l[j] <= sl) or (d2 == -1 and h[j] >= sl): res = sl - d2 * tick; break
                        if k and ((d2 == 1 and h[j] >= ziel) or (d2 == -1 and l[j] <= ziel)): res = ziel; break
                        j += 1
                    if res is None: res = c[a1 - 1]
                    out.append((t[i], tag[i], d2, ((res - fill) * d2 * pv - 2 * 1.24) / (risk * pv))); break
    return pd.DataFrame(out, columns=["t", "tag", "dir", "R"])
if __name__ == "__main__":
    for m0 in [sys.argv[1]]:
        for var in (sys.argv[2].split(",") if len(sys.argv) > 2 and "," in sys.argv[-1] else ("A", "B")):
            for tmin in (0, 3):
                for k in (4, 2, 3, 0):
                    z = []
                    for suf in ("D", ""):
                        e = trades(m0 + suf, var, k, tmin=tmin); c_ = trades(m0 + suf, var, k, spiegel=True, tmin=tmin); R = e.R.to_numpy(); y = pd.to_datetime(e.t, unit="s").dt.year.to_numpy()
                        z.append(f"n {len(e):4d} Treffer {np.mean(R > 0):.0%} PF {scalp.pf(R):.2f} ØR {R.mean():+.2f} (gespiegelt {scalp.pf(c_.R.to_numpy()):.2f}) Jahre>1 {np.mean([scalp.pf(R[y == yy]) > 1 for yy in set(y)]):.0%}")
                    import warnings; warnings.filterwarnings('ignore'); print(f"{m0:3s} Var {var} T>={tmin} Ziel {k if k else 'Schluss'}{'R' if k else ''} | 2016-21: {z[0]} | 2021-26: {z[1]}", flush=True)
