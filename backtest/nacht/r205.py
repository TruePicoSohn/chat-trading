# Runde 205: ORB-RASTER ueber den ganzen Tag (MNQ 1m-Kerzen 10/2021-09/2026), um neue, unabhaengige Bausteine fuer die Kombi zu finden.
# Box-Start 00:00..15:00 (15-Min-Schritte) x Laenge 5/15/30/60 x Signal-Kerze 1/5 min x Einstiegsfenster 60/180 min nach Boxende
#   x Stop (andere Boxseite+2T | fest 30 Pkt | 0,1 x ATR14) x Ziel (keins/1R/2R/3R) x Zeitausstieg (16:00 | Boxende+2h | Boxende+4h) x Trendfilter (aus/|T|>=3)
# Nur der ERSTE Ausbruch je Tag. Einstieg naechste Minute +1 Tick, Stop zuerst, Ziel nur wenn 1 Tick durchgehandelt. Kosten 2,48 $.
# Lernen 2021-10..2023 | Pruefen 2024-2025 | Test 2026. Kontrolle: identischer Ablauf mit Muenzwurf-Richtung.
import sys; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd, numba, markt, bib, itertools, time
T = 0.25
d = markt.lade("MNQ").reset_index(drop=True)
tt = bib.trend_minute("MNQ").reindex(d.t + 60).fillna(0).to_numpy()
ny = pd.to_datetime(d.t, unit="s", utc=True).dt.tz_convert("America/New_York")
d["dt"] = ny.dt.strftime("%Y-%m-%d").to_numpy(); d["mi"] = (ny.dt.hour * 60 + ny.dt.minute).to_numpy(); d["tt"] = tt
d = d[(d.dt >= "2021-10-01") & (d.mi < 975)].reset_index(drop=True)
rth = d[(d.mi >= 570) & (d.mi < 960)]; day = rth.groupby("dt").agg(H=("h", "max"), L=("l", "min"), n=("h", "size"))
ok_tage = day[day.n > 300].index; atr = (day.H - day.L).rolling(14).mean().shift()
d = d[d.dt.isin(ok_tage)].reset_index(drop=True)
TAGE = np.array(sorted(d.dt.unique())); ND = len(TAGE)
st = np.searchsorted(d.dt.to_numpy(), TAGE); en = np.r_[st[1:], len(d)]
O, H, L, C = (d[c].to_numpy(np.float64) for c in "ohlc"); MI = d.mi.to_numpy(np.int64); TT = d.tt.to_numpy(np.float64)
ATR = atr.reindex(TAGE).to_numpy(np.float64)
TGT = np.array([0.0, 1.0, 2.0, 3.0])

@numba.njit(cache=False)
def lauf(O, H, L, C, MI, TT, st, en, ATR, bs, bl, tf, win, TGT, zufall, seed):
    np.random.seed(seed)
    nd = len(st); out = np.full((nd, 3, 4, 3), np.nan, dtype=np.float32); tflag = np.zeros(nd, dtype=np.bool_)
    be = bs + bl; tex = np.array([960, min(be + 120, 960), min(be + 240, 960)])
    for di in range(nd):
        a = st[di]; b = en[di]; bh = -1e18; blo = 1e18; nb = 0
        for i in range(a, b):
            if MI[i] >= bs and MI[i] < be:
                bh = max(bh, H[i]); blo = min(blo, L[i]); nb += 1
        if nb < max(1, int(0.8 * bl)): continue
        k = -1; dr = 0
        for i in range(a, b):
            m = MI[i]
            if m < be: continue
            if m >= be + win or m >= 955: break
            if (m - be + 1) % tf != 0: continue
            if C[i] > bh: dr = 1
            elif C[i] < blo: dr = -1
            else: continue
            k = i; break
        if k < 0 or k + 1 >= b or MI[k + 1] >= 959: continue
        tflag[di] = abs(TT[k]) >= 3
        if zufall: dr = 1 if np.random.random() < 0.5 else -1
        e = O[k + 1] + dr * T
        for s in range(3):
            if s == 0: dist = (e - blo if dr == 1 else bh - e) + 2 * T
            elif s == 1: dist = 30.0
            else: dist = 0.1 * ATR[di]
            if not (dist >= 4 and dist <= 150): continue
            sl = e - dr * dist
            for g in range(4):
                tp = e + dr * TGT[g] * dist
                xi = -1; xp = 0.0
                for j in range(k + 1, b):
                    if MI[j] >= 960: break
                    if dr == 1 and L[j] <= sl: xi = j; xp = min(O[j], sl) - T; break
                    if dr == -1 and H[j] >= sl: xi = j; xp = max(O[j], sl) + T; break
                    if TGT[g] > 0 and j > k + 1 and ((dr == 1 and H[j] >= tp + T) or (dr == -1 and L[j] <= tp - T)): xi = j; xp = tp; break
                for x in range(3):
                    if x > 0 and tex[x] == tex[0] and False: pass
                    # Zeitausstieg: erste Minute >= tex[x]
                    ti = -1
                    for j in range(k + 1, b):
                        if MI[j] >= tex[x]: ti = j; break
                    if ti <= k + 1 and ti != -1: continue
                    if xi != -1 and (ti == -1 or xi < ti): px = xp
                    elif ti != -1: px = O[ti] - dr * T
                    else: px = C[b - 1] - dr * T
                    out[di, s, g, x] = (px - e) * dr * 2.0 - 2.48
    return out, tflag

if __name__ == "__main__":
    SETS = [(bs, bl, tf, win) for bs in range(0, 901, 15) for bl in (5, 15, 30, 60) for tf in (1, 5) for win in (60, 180) if bs + bl <= 930]
    print(f"{ND} Tage {TAGE[0]}..{TAGE[-1]} | {len(SETS)} Signal-Saetze x 36 Ausstiege x 2 Trendfilter = {len(SETS) * 72:,} Varianten")
    per = np.where(TAGE < "2024-01-01", 0, np.where(TAGE < "2026-01-01", 1, 2))
    t0 = time.time(); rows = []
    for zuf in (False, True):
        for si, (bs, bl, tf, win) in enumerate(SETS):
            out, tf_ = lauf(O, H, L, C, MI, TT, st, en, ATR, bs, bl, tf, win, TGT, zuf, si)
            for filt in (0, 1):
                m = tf_ if filt else np.ones(ND, bool)
                for s, g, x in itertools.product(range(3), range(4), range(3)):
                    if x > 0 and (bs + bl + [0, 120, 240][x] >= 960): continue      # Zeitausstieg == 16:00 -> doppelt
                    v = out[:, s, g, x]; ok = m & ~np.isnan(v)
                    r = dict(zufall=zuf, bs=bs, bl=bl, tf=tf, win=win, stop=["Box", "30Pkt", "0.1ATR"][s], ziel=["keins", "1R", "2R", "3R"][g],
                             aus=["16:00", "+2h", "+4h"][x], trend=filt)
                    for p_ in range(3):
                        u = v[ok & (per == p_)]
                        r[f"N{p_}"] = len(u); r[f"S{p_}"] = float(u.sum()); r[f"PF{p_}"] = float(u[u > 0].sum() / max(-u[u < 0].sum(), 1e-9)) if len(u) else np.nan
                    rows.append(r)
        print(f"  zufall={zuf} fertig nach {time.time() - t0:.0f}s", flush=True)
    R = pd.DataFrame(rows); R.to_parquet("nacht/r205_raster.parquet")
    for zuf in (False, True):
        X = R[R.zufall == zuf]
        a = (X.N0 >= 100) & (X.PF0 >= 1.2); b_ = a & (X.N1 >= 60) & (X.PF1 >= 1.15); c_ = b_ & (X.N2 >= 20) & (X.PF2 >= 1.1)
        print(f"{'MUENZWURF' if zuf else 'ECHT':9s}: {len(X):,} Varianten | Lernen PF>=1,2: {a.sum():,} ({a.mean():.2%}) | + Pruefen PF>=1,15: {b_.sum():,} | + Test 2026 PF>=1,1: {c_.sum():,}")
