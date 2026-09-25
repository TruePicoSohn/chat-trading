# Runde 54: IFVG (Inverse Fair Value Gap) nur aus 3 Kerzen + CISD, Stop unter/ueber dem Muster, Ziel 1:1 (Anfrage "Twotee")
# Long: baerische FVG (hoch[C] < tief[A], B baerisch), keine gestapelte Luecke (4 Kerzen); erste Kerze danach, die ueber tief[A] schliesst
# (innerhalb max. K Kerzen), muss auch ueber der Eroeffnung der ersten baerischen Kerze des Schubs schliessen (CISD). Short gespiegelt.
import sys, numpy as np, pandas as pd, numba; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import lib, markt, scalp
@numba.njit(cache=True)
def signale(o, h, l, c, K, cisd_hoch):
    n = len(c); out = []
    for i in range(3, n - 1):
        for d in (1, -1):
            A, B, C = i - 2, i - 1, i
            if d == 1:   # baerische FVG, spaeter nach oben invertiert
                if not (h[C] < l[A] and c[B] < o[B]): continue
                if h[i - 1] < l[i - 3]: continue                     # gestapelt (4 Kerzen)
                top = l[A]; s = B
                while s - 1 >= 0 and c[s - 1] < o[s - 1] and B - s < 20: s -= 1
                ref = h[s] if cisd_hoch else o[s]
            else:
                if not (l[C] > h[A] and c[B] > o[B]): continue
                if l[i - 1] > h[i - 3]: continue
                top = h[A]; s = B
                while s - 1 >= 0 and c[s - 1] > o[s - 1] and B - s < 20: s -= 1
                ref = l[s] if cisd_hoch else o[s]
            for j in range(i + 1, min(i + 1 + K, n)):
                if d == 1 and j == i + 1 and h[j] < l[i - 1]: break    # naechste Kerze verlaengert die Luecke -> 4 Kerzen
                if d == -1 and j == i + 1 and l[j] > h[i - 1]: break
                if (d == 1 and c[j] > top) or (d == -1 and c[j] < top):
                    ok = (d == 1 and c[j] > o[j] and c[j] > ref) or (d == -1 and c[j] < o[j] and c[j] < ref)
                    if ok:
                        ext = l[s] if d == 1 else h[s]
                        for q in range(s, j + 1):
                            ext = min(ext, l[q]) if d == 1 else max(ext, h[q])
                        out.append((j, d, ext))
                    break
    return out
rows = []
for m in ("MGC", "MNQ", "ES", "MCL"):
    tick, pv = markt.SPEC[m]; d = markt.lade(m).reset_index(drop=True)
    for tfm in (1, 5, 15):
        if tfm == 1: k = d
        else:
            k = d.groupby(d.t // (60 * tfm)).agg(t=("t", "first"), o=("o", "first"), h=("h", "max"), l=("l", "min"), c=("c", "last")).reset_index(drop=True)
            k["nymin"] = pd.to_datetime(k.t, unit="s", utc=True).dt.tz_convert("America/New_York").pipe(lambda x: x.dt.hour * 60 + x.dt.minute).to_numpy()
        o, h, l, c = (k[x].to_numpy() for x in "ohlc")
        tclose = k.t.to_numpy(np.int64) + 60 * tfm
        SA = (d.t.to_numpy(np.int64), d.o.to_numpy(), d.h.to_numpy(), d.l.to_numpy(), d.c.to_numpy(), d.nymin.to_numpy(np.int64))
        nym = k.nymin.to_numpy()
        for K, ch in ((3, False), (10, False), (10, True)):
            s = np.array(signale(o, h, l, c, K, ch))
            if len(s) == 0: continue
            j = s[:, 0].astype(np.int64); dr = s[:, 1].astype(np.int64); ext = s[:, 2]
            st = np.abs(c[j] - ext) + tick
            for zeit in ("alle", "NY 08-12"):
                mk = (st >= 3 * (2 * tick * pv + 1.24) / pv) & ((nym[j] >= 480) & (nym[j] < 720) if zeit != "alle" else True)
                a = pd.DataFrame({"t": tclose[j][mk], "dir": dr[mk], "typ": 0, "px": 0.0, "stop": st[mk], "ziel": st[mk], "bis": 0})
                tr = lib.backtest(SA, a, tick=tick, pv=pv, fee=1.24); tr = tr[tr.ok == 1]; R = tr.R.to_numpy()
                y = pd.to_datetime(tr.t_aus, unit="s").dt.year.to_numpy()
                rows.append(dict(m=m, tf=f"{tfm}m", max_kerzen=K, cisd="Hoch/Tief" if ch else "Eroeffnung", zeit=zeit, n=len(R), mon=len(R) / 60, wr=(R > 0).mean(),
                                 pf=scalp.pf(R), pf_21_23=scalp.pf(R[y <= 2023]), pf_24_26=scalp.pf(R[y >= 2024])))
        print(m, flush=True)
e = pd.DataFrame(rows); e.to_pickle("nacht/r54.pkl"); pd.set_option("display.width", 250); pd.set_option("display.max_rows", 200)
print(e.to_string(index=False, float_format=lambda v: f"{v:.2f}"))
