# Runde 344b: SCALPING JE TAGESART (Nutzer: "an manchen Tagen ist Scalping krass, z. B. 21. September, an anderen eine andere Strategie").
# Tick-genaue Scalping-Maschine (09:30-11:30 Einstiege, Ticks 09/2025-09/2026, 1 Position je Regel, Kosten wie r343). 22 Signale x 3 Filter x 5 Klammern = 330 Regeln + Muenze je Regel.
# Tagesmerkmale VOR 09:30: Luecke/ATR, Nacht-Spanne/ATR, Vortags-Spanne/ATR, Vortags-Schluss im Bereich, ATR hoch/niedrig, 60m-Trend, Wochentag, Verfall-Woche/Montag danach, News-Tag.
# Lernen = erste 2/3 der Tick-Tage, Test = letztes 1/3. (a) Regel x Tagesart: Anteil bestanden vs Muenze  (b) Umschalten: je Tagesart beste Regel aus Lernen -> Test.
import sys; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
exec(open("nacht/r343.py").read().split("rows = []")[0].replace("@numba.njit(cache=True)", "@numba.njit"))
import glob, os, kalender
TAGE_T = {os.path.basename(f)[:10]: f for f in sorted(glob.glob("daten/ticks_MNQ/trades/*.parquet"))}
@numba.njit
def tick_tag(ts, px, t_ein, dr_ein, tp, sl, hold_ms, T, KOM):
    out_t = np.empty(len(t_ein), np.int64); out_p = np.empty(len(t_ein)); k = 0; frei = 0
    for q in range(len(t_ein)):
        t0 = t_ein[q]
        if t0 < frei: continue
        a = np.searchsorted(ts, t0)
        if a >= len(ts): break
        dr = dr_ein[q]; e = px[a] + dr * T; stp = e - dr * sl; zl = e + dr * tp; last = e; t_end = t0 + hold_ms; res = np.nan; m = a
        while m < len(ts):
            p = px[m]
            if ts[m] >= t_end: res = (last - dr * T - e) * dr - KOM; break
            last = p
            if (dr == 1 and p <= stp) or (dr == -1 and p >= stp): res = ((min(p, stp) if dr == 1 else max(p, stp)) - dr * T - e) * dr - KOM; break
            if (dr == 1 and p >= zl + T) or (dr == -1 and p <= zl - T): res = (zl - e) * dr - KOM; break
            m += 1
        if np.isnan(res): break
        out_t[k] = t0; out_p[k] = res; k += 1; frei = ts[min(m, len(ts) - 1)] + 1
    return out_t[:k], out_p[:k]
tsec = d.t.to_numpy() * 1000; win = FENSTER["Morgen 09:30-11:30"]; ok = ok_basis & win
KL = ((8, 8), (12, 12), (20, 20), (12, 20), (20, 12))
REG = []
for sn, s0 in SIG.items():
    for fn, fv in FILT.items():
        sg_ = s0 if fn == "ohne" else np.where(s0 == fv, s0, 0).astype(np.int8)
        m = (sg_ != 0) & ok
        REG.append((f"{sn} | {fn}", m, sg_))
tage = sorted(TAGE_T); TI = {t: i for i, t in enumerate(tage)}
nR = len(REG) * len(KL); PNL = np.zeros((2, nR, len(tage))); NTR = np.zeros((2, nR, len(tage)))
idx_tag = pd.Series(np.arange(len(C))).groupby(ses_dt).agg(["min", "max"])
coin_dir = rng_.choice(np.array([-1, 1], np.int8), len(C))
if os.path.exists("nacht/r344b_tagespnl.npz"):
    _z = np.load("nacht/r344b_tagespnl.npz"); PNL, NTR = _z["PNL"], _z["NTR"]
else:
    for t in tage:
        if t not in idx_tag.index: continue
        a0, a1 = idx_tag.loc[t]; x = pd.read_parquet(TAGE_T[t], columns=["price", "t"]); ts, px = x.t.to_numpy(np.int64), x.price.to_numpy(float)
        r = 0
        for nm, m, sg_ in REG:
            w = np.flatnonzero(m[a0:a1 + 1]) + a0
            for tp, sl in KL:
                for c_ in (0, 1):
                    dr = (sg_[w] if c_ == 0 else coin_dir[w]).astype(np.int64)
                    _, p = tick_tag(ts, px, tsec[w + 1], dr, float(tp), float(sl), 31 * 60000, T, KOM)
                    PNL[c_, r, TI[t]] = p.sum() * 2; NTR[c_, r, TI[t]] = len(p)
                r += 1
        print(t, flush=True) if TI[t] % 25 == 0 else None
NAMEN = [f"{nm} | Z{tp}/S{sl}" for nm, _, _ in REG for tp, sl in KL]
np.savez_compressed("nacht/r344b_tagespnl.npz", PNL=PNL, NTR=NTR, tage=np.array(tage), namen=np.array(NAMEN))
# ---------------- Tagesmerkmale (vor 09:30)
D = pd.DataFrame(dict(t=d.t, ses=ses_dt, mi=mi, o=O, h=H, l=L, c=C))
r_ = D[(D.mi >= 570) & (D.mi < 960)].groupby("ses").agg(ro=("o", "first"), rh=("h", "max"), rl=("l", "min"), rc=("c", "last"))
n_ = D[(D.mi >= 1080) | (D.mi < 570)].groupby("ses").agg(nh=("h", "max"), nl=("l", "min"))
F = r_.join(n_); F["atr"] = (F.rh - F.rl).rolling(14).mean().shift(1)
F["Luecke/ATR"] = ((F.ro - F.rc.shift(1)) / F.atr).abs(); F["Nacht-Spanne/ATR"] = (F.nh - F.nl) / F.atr; F["Vortags-Spanne/ATR"] = ((F.rh - F.rl) / F.atr).shift(1)
F["Vortag Schluss-Lage"] = ((F.rc - F.rl) / (F.rh - F.rl)).shift(1); F["ATR vs 120T-Median"] = F.atr / F.atr.rolling(120).median()
tt_s = pd.Series(tt, index=ses_dt)[mi == 569]; F["60m-Trend |w|"] = tt_s[~tt_s.index.duplicated()].abs().reindex(F.index)
dts = pd.to_datetime(F.index); F["Wochentag"] = dts.dayofweek
dritter_fr = lambda x: (x.day >= 15) & (x.day <= 21) & (x.dayofweek == 4)
F["Verfall-Woche"] = ((dts.day >= 15) & (dts.day <= 21)).astype(int); F["Montag nach Verfall"] = ((dts.dayofweek == 0) & (dts.day >= 18) & (dts.day <= 24)).astype(int)
F["News-Tag"] = F.index.isin(list(kalender.NEWS)).astype(int)
F = F.reindex(tage); n_l = int(len(tage) * 2 / 3); lern = np.arange(len(tage)) < n_l
MERK = {}
for k in ["Luecke/ATR", "Nacht-Spanne/ATR", "Vortags-Spanne/ATR", "Vortag Schluss-Lage", "ATR vs 120T-Median", "60m-Trend |w|"]:
    q1, q2 = np.nanpercentile(F[k].to_numpy()[lern], [33.3, 66.7]); v = F[k].to_numpy()
    MERK[k] = np.where(np.isnan(v), -1, np.where(v <= q1, 0, np.where(v <= q2, 1, 2)))
MERK["Wochentag"] = F["Wochentag"].to_numpy(); MERK["Verfall-Woche"] = F["Verfall-Woche"].to_numpy(); MERK["Montag nach Verfall"] = F["Montag nach Verfall"].to_numpy(); MERK["News-Tag"] = F["News-Tag"].to_numpy()
BEZ = {0: "niedrig", 1: "mittel", 2: "hoch"}
pfx = lambda v: v[v > 0].sum() / max(-v[v < 0].sum(), 1e-9)
print(f"\nTick-Tage {len(tage)} (Lernen {n_l}, Test {len(tage) - n_l}) | Regeln {nR}")
for c_, nm in ((0, "Regeln"), (1, "Muenze")):
    tot = PNL[c_].sum(1); print(f"{nm}: Summe je Regel Median {np.median(tot):+.0f} $, Anteil positiv {(tot > 0).mean():.0%}, bester {tot.max():+.0f} $")
# (a) Regel x Tagesart
res = []; resM = []
for k, b in MERK.items():
    for val in np.unique(b[b >= 0]):
        msk = b == val
        for c_ in (0, 1):
            L_ = PNL[c_][:, msk & lern]; T_ = PNL[c_][:, msk & ~lern]
            for r in range(nR):
                if NTR[c_, r, msk & lern].sum() < 40: continue
                z = (k, val, r, L_[r].sum(), pfx(L_[r]), T_[r].sum(), pfx(T_[r]) if T_.shape[1] else np.nan, int(msk.sum()))
                (res if c_ == 0 else resM).append(z)
A = pd.DataFrame(res, columns=["Merkmal", "Wert", "r", "Lern_$", "PF_Lern", "Test_$", "PF_Test", "Tage"]); AM = pd.DataFrame(resM, columns=A.columns)
for nm, X in (("Regeln", A), ("Muenze", AM)):
    best = X[X.PF_Lern > 1.5]
    print(f"(a) {nm}: Regel x Tagesart mit PF Lernen > 1,5: {len(best)} von {len(X)} ({len(best) / len(X):.1%}); davon Test PF > 1: {(best.PF_Test > 1).mean():.0%}, Test-Summe Median {best['Test_$'].median():+.0f} $")
# (b) Umschalten: je Merkmal & Wert beste Regel im Lernen (Summe), im Test anwenden
print("\n(b) UMSCHALTEN je Tagesart (beste Regel je Tagesart aus Lernen) vs. beste Einzelregel immer:")
r_best = int(np.argmax(PNL[0][:, lern].sum(1))); print(f"  beste Einzelregel Lernen: {NAMEN[r_best]}: Lernen {PNL[0][r_best, lern].sum():+.0f} $, Test {PNL[0][r_best, ~lern].sum():+.0f} $")
for k, b in MERK.items():
    tst = 0.0; tstM = 0.0; wahl = []
    for val in np.unique(b[b >= 0]):
        msk = b == val
        for c_ in (0, 1):
            r = int(np.argmax(PNL[c_][:, msk & lern].sum(1))); v = PNL[c_][r, msk & ~lern].sum()
            if c_ == 0: tst += v; wahl.append(f"{BEZ.get(val, val) if k not in ('Wochentag',) else 'MoDiMiDoFr'[2 * int(val):2 * int(val) + 2]}: {NAMEN[r].split(' | ')[0][:28]} {NAMEN[r].split(' | ')[-1]}")
            else: tstM += v
    print(f"  {k:22s} Test {tst:+7.0f} $ | Muenze-Umschalten {tstM:+7.0f} $ | " + "; ".join(wahl))
# 21.09.2026
for tg in ("2026-09-21",):
    if tg in TI:
        i = TI[tg]; print(f"\n{tg}: Merkmale " + ", ".join(f"{k}={MERK[k][i]}" for k in MERK) + f" | Luecke/ATR {F['Luecke/ATR'].iloc[i]:.2f}, Nacht/ATR {F['Nacht-Spanne/ATR'].iloc[i]:.2f}")
        p = PNL[0][:, i]; o = np.argsort(p)[::-1]
        print(f"  Regeln an diesem Tag: {np.mean(p > 0):.0%} positiv, Median {np.median(p):+.0f} $ (Muenze {np.mean(PNL[1][:, i] > 0):.0%} positiv, Median {np.median(PNL[1][:, i]):+.0f} $)")
        for r in o[:8]: print(f"   {NAMEN[r]}: {p[r]:+.0f} $ an diesem Tag, ganzes Jahr {PNL[0][r].sum():+.0f} $")
        rk = pd.Series(np.median(PNL[0], 0), index=tage).rank(pct=True); print(f"  Rang des Tages (Median aller Regeln) unter {len(tage)} Tagen: {rk[tg]:.0%} | Bewegung 09:30-11:30: siehe Log")
