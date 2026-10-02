# Runde 292: Nutzer-Strategie "ORB 30 Min 09:30 deutscher Zeit". Box = 30-Min-Kerze 09:30-10:00 Europe/Berlin (= 03:30 NY meist).
# Signal: erste Kerze (1/5/15/30m) schliesst ueber Box-Hoch / unter Box-Tief. Einstieg GENAU am Level:
#   "Limit am Level" = Limit-Order an Box-Hoch (Long) / -Tief (Short), Fuellung nur bei Durchhandeln (1 Tick) | "sofort" = naechste Minute (Vergleich).
# Stop = Level -/+ Puffer (5/10/20 Pkt MNQ; Gold 0,5/1/2 $). Ziel 1:4 (Nutzer), Vergleich 1:2 und kein Ziel. Flat 16:00 NY (= 22:00 DE).
# Zusaetzlich gleiche Regel mit Box 15:30-16:00 DE (= NY-Eroeffnung 09:30). Kontrollen gegen / Muenze. Kosten 2,48 $ + 1 Tick bei Stop/Schluss.
# MNQ + MGC 1m 10/2021-09/2026. Lernen 21-23 | Pruefen 24-25 | Test 2026.
import sys, itertools; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd, numba, markt
@numba.njit
def sim(S_i, S_d, S_lv, S_per, lim, puf, R, flips, O, H, L, C, NMNY, TAG, tick, pv):
    out = np.zeros((3, 3)); n = len(C)
    for z in range(len(S_i)):
        i = S_i[z]; d = S_d[z]; lv = S_lv[z]; t0 = TAG[i]; f = -1; px = 0.0
        if lim:
            for k in range(i, n):
                if TAG[k] != t0 or NMNY[k] >= 960: break
                if (d == 1 and L[k] <= lv - tick) or (d == -1 and H[k] >= lv + tick): f = k; px = min(O[k], lv) if d == 1 else max(O[k], lv); break
        else:
            f = i; px = O[i] + d * tick
        if f < 0: continue
        st = lv - d * puf; risk = (px - st) * d
        if risk < 4 * tick: continue
        dd = d * flips[z]
        if flips[z] == 1: sp = st; tp = px + d * R * risk if R > 0 else np.nan
        else: sp = px + d * R * risk if R > 0 else np.nan; tp = st      # gegen: gespiegelt (Stop wo Ziel war, Ziel wo Stop war)
        if flips[z] == -1 and R == 0: sp = px + d * 4 * risk
        k = f
        while True:
            if (dd == 1 and L[k] <= sp) or (dd == -1 and H[k] >= sp): aus = (sp if k == f else (min(O[k], sp) if dd == 1 else max(O[k], sp))) - dd * tick; break
            if tp == tp and k > f and ((dd == 1 and H[k] >= tp + tick) or (dd == -1 and L[k] <= tp - tick)): aus = tp; break
            if k + 1 >= n or TAG[k + 1] != t0 or NMNY[k + 1] >= 960: aus = C[k] - dd * tick; break
            k += 1
        r = dd * (aus - px) * pv - 2.48; p = S_per[z]
        if r > 0: out[p, 0] += r
        else: out[p, 1] -= r
        out[p, 2] += 1
    return out
PUF = {"MNQ": (5.0, 10.0, 20.0), "MGC": (0.5, 1.0, 2.0)}
rows = []; rng = np.random.default_rng(4)
for mk in ("MNQ", "MGC"):
    tick, pv = markt.SPEC[mk]
    d = markt.lade(mk).reset_index(drop=True); ts = pd.to_datetime(d.t, unit="s", utc=True)
    de = ts.dt.tz_convert("Europe/Berlin"); ny = ts.dt.tz_convert("America/New_York")
    NMDE = (de.dt.hour * 60 + de.dt.minute).to_numpy(); NMNY = (ny.dt.hour * 60 + ny.dt.minute).to_numpy().astype(np.int64)
    TAG = d.tag.to_numpy().astype(np.int64); O, H, L, C = (d[x].to_numpy(np.float64) for x in "ohlc"); J = ny.dt.year.to_numpy()
    PER = np.where(J <= 2023, 0, np.where(J <= 2025, 1, 2)).astype(np.int64)
    st_idx = np.flatnonzero(np.r_[True, TAG[1:] != TAG[:-1]]); en_idx = np.r_[st_idx[1:], len(TAG)]
    for box0, tf in itertools.product((570, 930), (1, 5, 15, 30)):
        Si, Sd, Sl = [], [], []
        for a, b in zip(st_idx, en_idx):
            nm = NMDE[a:b]; bx = np.flatnonzero((nm >= box0) & (nm < box0 + 30))
            if len(bx) < 25: continue
            bh, bl = H[a + bx].max(), L[a + bx].min()
            for j in range(a + bx[-1] + 1, b):
                if NMNY[j] >= 955: break
                if (NMDE[j] + 1) % tf != 0 or NMDE[j] + 1 < box0 + 30 + tf: continue      # Schluss einer tf-Kerze (DE-Raster)
                if C[j] > bh: Si.append(j + 1); Sd.append(1); Sl.append(bh); break
                if C[j] < bl: Si.append(j + 1); Sd.append(-1); Sl.append(bl); break
        Si = np.array(Si, np.int64); Sd = np.array(Sd, np.int64); Sl = np.array(Sl); Sp = PER[np.minimum(Si, len(PER) - 1)]
        for lim, puf, R in itertools.product((True, False), PUF[mk], (4.0, 2.0, 0.0)):
            for mod, fl in (("mit", np.ones(len(Si), np.int64)), ("gegen", -np.ones(len(Si), np.int64)), ("Muenze", rng.choice(np.array([-1, 1]), len(Si)))):
                a = sim(Si, Sd, Sl, Sp, lim, puf, R, fl, O, H, L, C, NMNY, TAG, tick, pv)
                z = dict(Markt=mk, Box=f"{box0 // 60:02d}:{box0 % 60:02d} DE", TF=tf, Einstieg="Limit am Level" if lim else "sofort", Puffer=puf, Ziel=f"1:{R:.0f}" if R else "16:00", Modus=mod, N=int(a[:, 2].sum()))
                for p_, lab in enumerate("LPT"): z[f"PF_{lab}"] = round(a[p_, 0] / max(a[p_, 1], 1e-9), 2); z[f"${lab}"] = round(a[p_, 0] - a[p_, 1])
                rows.append(z)
    print(mk, "fertig", flush=True)
R_ = pd.DataFrame(rows); R_["besteht"] = (R_.PF_L > 1) & (R_.PF_P > 1) & (R_.PF_T > 1); R_["Summe"] = R_["$L"] + R_["$P"] + R_["$T"]
R_.to_csv("nacht/r292_orb30_de.csv", index=False); pd.set_option("display.width", 250); pd.set_option("display.max_rows", 200)
print(R_.groupby(["Markt", "Box", "Modus"]).agg(Var=("N", "size"), bestanden=("besteht", "mean"), PF_L=("PF_L", "median"), PF_P=("PF_P", "median"), PF_T=("PF_T", "median"), Summe=("Summe", "median")).round(2).to_string())
print("\nNutzer-Regel (Box 09:30 DE, Limit am Level, Ziel 1:4), alle TF/Puffer:")
print(R_[(R_.Box == "09:30 DE") & (R_.Einstieg == "Limit am Level") & (R_.Ziel == "1:4") & (R_.Modus == "mit")].drop(columns=["Box", "Einstieg", "Ziel", "Modus"]).to_string(index=False))
for mk in ("MNQ", "MGC"):
    for bx in ("09:30 DE", "15:30 DE"):
        for mod in ("mit", "gegen", "Muenze"):
            y = R_[(R_.Markt == mk) & (R_.Box == bx) & (R_.Modus == mod)].copy(); y["s"] = np.minimum(y.PF_L, y.PF_P); y = y.sort_values("s", ascending=False).head(10)
            print(f"Auswahl-Test {mk} {bx} {mod}: Top-10 -> PF 2026 Median {y.PF_T.median():.2f}")
print("\nBeste 'mit' (nach min PF_L, PF_P):"); y = R_[R_.Modus == "mit"].copy(); y["s"] = np.minimum(y.PF_L, y.PF_P); print(y.sort_values("s", ascending=False).head(12).drop(columns=["s"]).to_string(index=False))
