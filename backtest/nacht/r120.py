# Runde 120: MNQ ORB 09:15-09:30 mit LIMIT am CE. Erster Bruch per Kerzenschluss (btf = 15 oder 1 Minuten) ueber Hoch / unter Tief,
# danach Limit-Order am CE in Richtung des Bruchs (Long: Buy-Limit am CE). Gefuellt, wenn der Kurs das CE um mind. 'durch' Ticks
# durchhandelt (0 = Beruehrung reicht). Stop 1 Tick hinter dem anderen Range-Ende, Ziel k x Risiko. Kein Abbruch. Einstieg bis 'bis', flat 16:10.
import sys; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd, bib, markt, scalp
def tage(m, k=4.0, bis=900, btf=15, durch=1):
    d, S, ctx = bib.signale(m); tick, pv = markt.SPEC[m]; minst = 3 * (2 * tick * pv + 1.24) / pv
    t = d.t.to_numpy(); o = d.o.to_numpy(); h = d.h.to_numpy(); l = d.l.to_numpy(); c = d.c.to_numpy(); nm = d.nymin.to_numpy(); tag = d.tag.to_numpy()
    g = np.flatnonzero(np.r_[True, tag[1:] != tag[:-1], True]); rows = []; zt = lambda i: f"{nm[i] // 60:02d}:{nm[i] % 60:02d}"
    for a0, a1 in zip(g[:-1], g[1:]):
        n_ = nm[a0:a1]; rg = (n_ >= 555) & (n_ < 570)
        if rg.sum() < 14: continue
        H = h[a0:a1][rg].max(); L = l[a0:a1][rg].min(); CE = (H + L) / 2; nach = np.flatnonzero((n_ >= 570) & (n_ < 1020))
        if not len(nach): continue
        datum = pd.Timestamp(t[a0 + nach[0]], unit="s", tz="UTC").tz_convert("America/New_York").strftime("%Y-%m-%d %a")
        r = dict(datum=datum, H=H, L=L, CE=CE, bruch="-", bruch_zeit="", ein_zeit="", ergebnis="kein Bruch", R=np.nan); dr = 0
        for i in a0 + nach:
            if nm[i] >= min(bis, 970):
                if dr: r["ergebnis"] = "Limit nicht gefuellt"
                break
            if dr == 0:
                if nm[i] % btf == btf - 1 and (c[i] > H or c[i] < L): dr = 1 if c[i] > H else -1; r.update(bruch="hoch" if dr == 1 else "runter", bruch_zeit=zt(i))
                continue
            lim = CE  # Long: Buy-Limit am CE; Fuellung, wenn Tief <= CE - durch Ticks (bzw. Eroeffnung schon darunter -> Eroeffnungskurs)
            if (dr == 1 and l[i] <= lim - durch * tick) or (dr == -1 and h[i] >= lim + durch * tick):
                fill = (min(lim, o[i]) if dr == 1 else max(lim, o[i])) - dr * 0  # Limit: kein Schlupf, bei Luecke besserer Kurs
                sl = L - tick if dr == 1 else H + tick; risk = abs(fill - sl)
                if risk < minst or (dr == 1 and fill <= sl) or (dr == -1 and fill >= sl): r["ergebnis"] = "Stop zu klein/uebersprungen"; break
                tp = fill + dr * k * risk; res = None
                if (dr == 1 and l[i] <= sl) or (dr == -1 and h[i] >= sl): res = ("SL", sl - dr * tick)   # gleiche Kerze: konservativ
                j = i + 1
                while res is None and j < a1:
                    if nm[j] >= 970: res = ("16:10", c[j - 1]); break
                    if (dr == 1 and l[j] <= sl) or (dr == -1 and h[j] >= sl): res = ("SL", sl - dr * tick); break
                    if (dr == 1 and h[j] >= tp + tick) or (dr == -1 and l[j] <= tp - tick): res = ("TP", tp); break
                    j += 1
                if res is None: res = ("Schluss", c[a1 - 1])
                r.update(ein_zeit=zt(i), ein=fill, sl=sl, tp=tp, ergebnis=res[0] + " " + zt(min(j, a1 - 1)), R=((res[1] - fill) * dr * pv - 2 * 1.24) / (risk * pv)); break
        rows.append(r)
    e = pd.DataFrame(rows); e["jahr"] = e.datum.str[:4]; return e
if __name__ == "__main__":
    pd.set_option("display.width", 250)
    for m in ("MNQ", "MNQD"):
        for btf in (15, 1):
            for durch in (1, 0):
                for k in (4, 3, 2):
                    e = tage(m, k, 900, btf, durch); R = e.R.dropna().to_numpy()
                    print(f"{m} Bruch {btf:2d}m, Limit {'Beruehrung' if durch == 0 else 'durch 1 Tick'}, 1:{k}: Trades {len(R)} ({len(R) / len(e):.0%} der Tage) Treffer {np.mean(R > 0):.0%} PF {scalp.pf(R):.2f} | "
                          + " ".join(f"{y}:{scalp.pf(gg.R.dropna().to_numpy()):.2f}" for y, gg in e.groupby("jahr")), flush=True)
                    if m == "MNQ" and btf == 15 and durch == 1 and k == 4:
                        print(e[e.datum >= "2026-08-19"][["datum", "H", "L", "CE", "bruch", "bruch_zeit", "ein_zeit", "sl", "tp", "ergebnis", "R"]].to_string(index=False, float_format=lambda v: f"{v:.2f}"))
