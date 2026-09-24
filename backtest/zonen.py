# Patrick-Zonen (P/b) auf 15m, mechanisch:
#  Zone = N Kerzen in einem Band, davor ein Impuls >= imp x Bandbreite, mind. 3 Beruehrungen (oben+unten, je >= 1)
#  A) Fehlausbruch zurueckgeholt: Kerze sticht aus der Zone und schliesst wieder drin -> Gegenrichtung
#  B) Ausbruch mit Bestaetigung: Schluss ausserhalb, Ruecksetzer, neuer Extrempunkt -> mit dem Ausbruch
#  Ziele: anderer Zonenrand / Start des Impulses / 3R ; Stop hinter dem Extrem ; nur wenn Ziel/Stop >= minRR
from alle import *
K = lib.kerzen(d, 15).reset_index(drop=True)
K["atr"] = lib.atr(K, 14)
K["tr5"] = trend_t.reindex(K.tc.to_numpy()).to_numpy()
h, l, c, o = (K[x].to_numpy() for x in ("h", "l", "c", "o"))
tc = K.tc.to_numpy(); nym = K.nymin.to_numpy(); tr5 = np.nan_to_num(K.tr5.to_numpy())

def zonen(N, imp, maxAlter=96):
    """Liefert Liste von Zonen: (t_fertig, H, L, impStart, impDir)"""
    out = []; t = N + 13; n = len(K)
    while t < n:
        s = t - N + 1
        H = h[s:t+1].max(); L = l[s:t+1].min(); w = H - L
        if w <= 0: t += 1; continue
        # Impuls: 12 Kerzen vor der Zone
        a = c[s - 13]; b = c[s - 1]; mv = b - a
        if abs(mv) >= imp * w and (np.sign(mv) > 0 and b >= H - 0.3*w or np.sign(mv) < 0 and b <= L + 0.3*w):
            top = h[s:t+1] >= H - 0.15 * w; bot = l[s:t+1] <= L + 0.15 * w
            lauf = lambda x: int(np.sum(x[1:] & ~x[:-1]) + x[0])
            nt, nb = lauf(top), lauf(bot)
            if nt >= 1 and nb >= 1 and nt + nb >= 3:
                out.append((t, H, L, a, int(np.sign(mv))))
                t += N; continue                               # naechste Zone erst nach dieser
        t += 1
    return out

def signale(Z, art, ziel, richtung, minRR, trendab, maxAlter=96):
    rows = []
    for (t0, H, L, S, idir) in Z:
        w = H - L; brk = 0; ext = np.nan; pull = False
        for i in range(t0 + 1, min(t0 + 1 + maxAlter, len(K))):
            if not (3*60 <= nym[i] < 15*60): 
                if brk == 0: continue
            if art == "reclaim":
                d_ = 0
                if l[i] < L - tick and c[i] > L: d_, stp = 1, c[i] - l[i] + 2*tick
                elif h[i] > H + tick and c[i] < H: d_, stp = -1, h[i] - c[i] + 2*tick
                if d_ == 0:
                    if c[i] > H + w or c[i] < L - w: break      # Zone verlassen
                    continue
            else:  # Ausbruch mit Bestaetigung
                if brk == 0:
                    if c[i] > H: brk, ext = 1, h[i]
                    elif c[i] < L: brk, ext = -1, l[i]
                    continue
                if brk == 1:
                    if not pull:
                        if c[i] < c[i-1]: pull = True; pmin = l[i]
                        ext = max(ext, h[i]); continue
                    pmin = min(pmin, l[i])
                    if c[i] > ext: d_, stp = 1, c[i] - pmin + 2*tick
                    else:
                        if c[i] < L: break
                        continue
                else:
                    if not pull:
                        if c[i] > c[i-1]: pull = True; pmax = h[i]
                        ext = min(ext, l[i]); continue
                    pmax = max(pmax, h[i])
                    if c[i] < ext: d_, stp = -1, pmax - c[i] + 2*tick
                    else:
                        if c[i] > H: break
                        continue
            if not (3*60 <= nym[i] < 15*60): break
            if richtung == "gegen" and d_ == idir: break
            if richtung == "mit" and d_ != idir: break
            if trendab and d_ * tr5[i] < trendab: break
            if ziel == "rand": zi = (H - c[i]) if d_ == 1 else (c[i] - L)
            elif ziel == "start": zi = (S - c[i]) * d_
            elif ziel == "kopie": zi = abs(S - (H if idir > 0 else L))
            else: zi = 3 * stp
            if zi <= 0 or zi < minRR * stp: break
            rows.append((tc[i], d_, stp, zi)); break
    return ms(pd.DataFrame(rows, columns=["t", "dir", "stop", "ziel"]).assign(typ=0, px=0.0, bis=0)) if rows else pd.DataFrame()

if __name__ == "__main__":
    ZC = {(N, imp): zonen(N, imp) for N in (12, 24) for imp in (1.5, 2.5)}
    print({k: len(v) for k, v in ZC.items()}, flush=True)
    rows = []; alleTr = {}
    for (N, imp), art, ziel, ri, mrr, ta in itertools.product(ZC, ("reclaim", "ausbruch"), ("rand", "start", "3R"), ("alle", "gegen", "mit"), (1.5, 3), (0, 3)):
        if art == "ausbruch" and ziel == "rand": ziel = "kopie"
        a = signale(ZC[(N, imp)], art, ziel, ri, mrr, ta)
        if len(a) < 40: continue
        tr = lib.backtest(SA, a, tick=tick, pv=pv, fee=1.24)
        if len(tr) < 40: continue
        y = tr.t_ein < GRENZE; r = tr.R
        key = f"{art} N{N} imp{imp} Ziel {ziel} {ri} RR{mrr} T{ta}"
        rows.append(dict(name=key, n=len(tr), proMon=len(tr)/60, wr=np.mean(r > 0), pf=scalp.pf(r), IS=scalp.pf(r[y]), OOS=scalp.pf(r[~y]), sumR=r.sum()))
        alleTr[key] = tr
    e = pd.DataFrame(rows).drop_duplicates("name")
    pd.set_option("display.width", 220); pd.set_option("display.max_rows", 300)
    print("Varianten:", len(e), "Anteil PF>1:", round((e.pf > 1).mean(), 2), "| Median-PF reclaim/ausbruch:",
          e.groupby(e.name.str.split().str[0]).pf.median().round(3).to_dict())
    print(e.sort_values("IS", ascending=False).head(25).to_string(index=False, float_format=lambda v: f"{v:.2f}"))
    e.to_pickle("zonen.pkl"); pd.to_pickle(alleTr, "zonen_tr.pkl")
