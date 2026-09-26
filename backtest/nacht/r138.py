# Runde 138: Nutzer-Strategie "Wochen-Volumenprofil" (Fixed Range VP der kompletten Vorwoche, 1000 Zeilen): POC, VAH, VAL (70 %).
# Einstieg auf dem 15m-Chart NUR an VAH / VAL (optional POC): im selben Leg zuerst ein SWEEP des Levels (Docht durch, Schluss zurueck)
# und danach ein MARKET STRUCTURE SHIFT (15m-Schluss ueber dem letzten Swing-Hoch vor dem Sweep bei Long, unter dem letzten Swing-Tief bei Short),
# bevor der Sweep-Extrempunkt unterboten wird (max. 8 Kerzen). Einstieg Market nach dem MSS-Schluss, Stop 1 Tick hinter dem Sweep-Extrem,
# Ziel = andere Seite der Value Area (Long an VAL/POC -> VAH, Short an VAH/POC -> VAL). Ausstieg auf 1m-Kerzen (Stop zuerst), flat 16:10 NY.
# Maerkte: MNQ, MGC, MES (2021-2026 Futures) und BTC (Binance 1m, 2021-2026). Lernzeit bis 2023, Pruefzeit ab 2024.
import sys, numpy as np, pandas as pd; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import markt, scalp
src = open("nacht/r63.py").read(); exec(src[src.index("@numba.njit\ndef sim2"):src.index("rows = []; SPEICHER")].replace("@numba.njit", "@__import__('numba').njit"))

def wochenprofil(d, zeilen=1000):
    ny = pd.to_datetime(d.t, unit="s", utc=True).dt.tz_convert("America/New_York")
    wk = (ny + pd.Timedelta(hours=6)).dt.to_period("W-SUN").astype(str).to_numpy()      # Woche beginnt So 18:00 NY
    tp = ((d.h + d.l + d.c) / 3).to_numpy(); v = d.v.to_numpy(float); lv = {}
    for w, idx in pd.Series(np.arange(len(d))).groupby(wk):
        i = idx.to_numpy(); lo, hi = d.l.to_numpy()[i].min(), d.h.to_numpy()[i].max()
        if hi <= lo or v[i].sum() <= 0: continue
        hist, kanten = np.histogram(tp[i], bins=zeilen, range=(lo, hi), weights=v[i]); mitte = (kanten[:-1] + kanten[1:]) / 2
        p = int(np.argmax(hist)); a = b = p; s = hist[p]; ges = hist.sum()
        while s < 0.7 * ges and (a > 0 or b < zeilen - 1):
            x = hist[a - 1] if a > 0 else -1; y = hist[b + 1] if b < zeilen - 1 else -1
            if x >= y: a -= 1; s += x
            else: b += 1; s += y
        lv[w] = (mitte[p], mitte[b], mitte[a])                                              # POC, VAH, VAL
    wochen = sorted(lv); vor = {wochen[k]: lv[wochen[k - 1]] for k in range(1, len(wochen))}
    return wk, vor

def signale(d, tick, mit_poc, max_k=8, piv=2):
    wk, vor = wochenprofil(d)
    g = d.t // 900; k = d.groupby(g).agg(t=("t", "first"), o=("o", "first"), h=("h", "max"), l=("l", "min"), c=("c", "last"))
    k["j"] = d.groupby(g).apply(lambda x: x.index[-1]).to_numpy(); k["wk"] = pd.Series(wk).groupby(g.to_numpy()).first().to_numpy()
    O, H, L, C, J, W = (k[x].to_numpy() for x in ("o", "h", "l", "c", "j", "wk")); n = len(k); out = []
    ph = np.full(n, np.nan); pl = np.full(n, np.nan); lph = np.nan; lpl = np.nan
    for i in range(n):                                        # letztes bestaetigtes Swing-Hoch/-Tief (Pivot mit piv Kerzen je Seite) bis Kerze i
        if i >= 2 * piv:
            m = i - piv
            if H[m] == H[m - piv:i + 1].max(): lph = H[m]
            if L[m] == L[m - piv:i + 1].min(): lpl = L[m]
        ph[i] = lph; pl[i] = lpl
    for i in range(1, n - 1):
        if W[i] not in vor: continue
        poc, vah, val = vor[W[i]]
        for lvl, art in ((val, "VAL"), (vah, "VAH"), (poc, "POC")):
            if art == "POC" and not mit_poc: continue
            for dr in ((1,) if art == "VAL" else (-1,) if art == "VAH" else (1, -1)):
                sweep = (L[i] < lvl and C[i] > lvl) if dr == 1 else (H[i] > lvl and C[i] < lvl)
                if not sweep: continue
                ext = L[i] if dr == 1 else H[i]; ref = ph[i - 1] if dr == 1 else pl[i - 1]
                if np.isnan(ref): continue
                ziel = vah if dr == 1 else val
                for q in range(i, min(i + max_k + 1, n)):
                    if q > i and ((dr == 1 and L[q] < ext) or (dr == -1 and H[q] > ext)): break
                    if (dr == 1 and C[q] > ref) or (dr == -1 and C[q] < ref):
                        stop = abs(C[q] - ext) + tick; zd = (ziel - C[q]) * dr
                        if zd > tick: out.append((int(J[q]), dr, stop, zd, art, lvl))
                        break
    S = pd.DataFrame(out, columns=["j", "dr", "stop", "zd", "art", "lvl"]).drop_duplicates("j").sort_values("j"); return S

if __name__ == "__main__":
    pd.set_option("display.width", 220)
    for m in ("MNQ", "MGC", "ES", "BTC"):
        tick, pv = markt.SPEC[m]; d = markt.lade(m).reset_index(drop=True)
        if "v" not in d.columns or d.v.sum() == 0: print(m, "kein Volumen"); continue
        arr = (d.t.to_numpy(np.int64), d.o.to_numpy(), d.h.to_numpy(), d.l.to_numpy(), d.c.to_numpy(), d.nymin.to_numpy(np.int64)); minst = 3 * (2 * tick * pv + 1.24) / pv
        for mit_poc in (False, True):
            S = signale(d, tick, mit_poc); S = S[S.stop >= minst]
            for be in (0.0, 1.0):
                out = sim2(*arr, S.j.to_numpy(np.int64), S.dr.to_numpy(np.int64), S.stop.to_numpy(float), S.zd.to_numpy(float), be, tick, pv, 1.24)
                ok = ~np.isnan(out[:, 0]); R = out[ok, 0]; te = out[ok, 1]; art = S.art.to_numpy()[ok]; crv = (S.zd / S.stop).to_numpy()[ok]
                j = np.array([pd.Timestamp(x, unit="s").year for x in te]); pf = lambda r: scalp.pf(r) if len(r) else np.nan
                txt = " | ".join(f"{a}: {np.sum(art == a)} Tr PF {pf(R[art == a]):.2f}" for a in ("VAL", "VAH", "POC") if np.sum(art == a))
                print(f"{m:3s} {'VAH/VAL+POC' if mit_poc else 'nur VAH/VAL'} {'BE ab 1R' if be else 'ohne BE  '}: {len(R)} Trades ({len(R) / max(1, len(set(j))):.0f}/Jahr) Treffer {np.mean(R > 0):.0%} Ø CRV {np.median(crv):.1f} "
                      f"PF {pf(R):.2f} Ø R {R.mean():+.3f} | bis 2023 PF {pf(R[j <= 2023]):.2f} | ab 2024 PF {pf(R[j >= 2024]):.2f} | {txt}", flush=True)
                print("      Jahre:", " ".join(f"{y}:{pf(R[j == y]):.2f}({np.sum(j == y)})" for y in sorted(set(j))), flush=True)
