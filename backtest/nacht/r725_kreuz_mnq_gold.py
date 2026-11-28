# r725 (Vorab nacht/r725_vorab.json, Commit fa33877): Kreuz-Signale MNQ <-> Gold (1.728 Varianten) + 24 Filter fuer V2/GNF. Nur intraday, nur MNQ- und Gold-Daten.
import sys, io, contextlib, warnings; warnings.filterwarnings("ignore"); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd
with contextlib.redirect_stdout(io.StringIO()): exec(open("nacht/gold_lader_korr.py").read())
s50 = open("nacht/r650_nacht_ny_pruefung.py").read(); exec(s50[s50.index("pf_ = lambda"):s50.rindex('if __name__ == "__main__":')])
GOLD = dict(MO=MO, MH=MH, ML=ML, MC=MC, TSR=TSR, ds=ds, de=de, dabs=(DAYR + d0).astype(np.int64))
K = pd.read_parquet("daten/mnq_1m_db.parquet", columns=["t", "o_adj", "h_adj", "l_adj", "c_adj"]).sort_values("t")
ny = pd.to_datetime(K.t, unit="s", utc=True).dt.tz_convert("America/New_York"); sod = (ny.dt.hour * 3600 + ny.dt.minute * 60).to_numpy()
dab = ((ny + pd.Timedelta(hours=6)).dt.tz_localize(None).dt.normalize() - pd.Timestamp("2000-01-01")).dt.days.to_numpy().astype(np.int64)
dsm = np.r_[0, np.flatnonzero(np.diff(dab)) + 1]; dem = np.r_[dsm[1:], len(dab)]
MNQ = dict(MO=K.o_adj.to_numpy(), MH=K.h_adj.to_numpy(), ML=K.l_adj.to_numpy(), MC=K.c_adj.to_numpy(), TSR=((sod - 64800) % 86400).astype(np.int64), ds=dsm, de=dem, dabs=dab)
TP = {"0720": 26400, "0820": 30000, "0830": 30600, "0900": 32400, "0930": 34200, "1000": 36000, "1100": 39600, "1200": 43200, "1400": 50400,
      "1555": 57300, "1600": 57600, "1625": 59100, "2000": 72000}

def tabelle(M):
    rows = []
    for a, b in zip(M["ds"], M["de"]):
        r = {"d": int(M["dabs"][a]), "a": int(a)}
        for nm, s in TP.items():
            ts = (s - 64800) % 86400; k = a + np.searchsorted(M["TSR"][a:b], ts); r[nm] = int(k) if (k < b and M["TSR"][k] - ts <= 180) else -1
        r["H"] = M["MH"][a:b].max(); r["L"] = M["ML"][a:b].min(); r["C"] = M["MC"][b - 1]; rows.append(r)
    T = pd.DataFrame(rows); pc = T.C.shift(1).fillna(T.C.iloc[0])
    tr = np.maximum(T.H - T.L, np.maximum((T.H - pc).abs(), (T.L - pc).abs())); T["ATR"] = tr.ewm(alpha=1 / 20, adjust=False).mean().shift(1)
    return T.set_index("d")
TG, TM = tabelle(GOLD), tabelle(MNQ)
tage = sorted(set(TG.index) & set(TM.index)); tage = [d for d in tage if d >= (pd.Timestamp("2021-01-04") - pd.Timestamp("2000-01-01")).days]
tage = [d for d in tage if pd.Timestamp("2000-01-01") + pd.Timedelta(days=d) <= pd.Timestamp("2026-12-31") and (pd.Timestamp("2000-01-01") + pd.Timedelta(days=d)).weekday() < 5]
TG, TM = TG.loc[tage], TM.loc[tage]; JAHR = np.array([(pd.Timestamp("2000-01-01") + pd.Timedelta(days=d)).year for d in tage]); ENTW = JAHR <= 2023
print(f"Gemeinsame Handelstage {len(tage)} ({pd.Timestamp('2000-01-01') + pd.Timedelta(days=tage[0]):%Y-%m-%d} .. {pd.Timestamp('2000-01-01') + pd.Timedelta(days=tage[-1]):%Y-%m-%d}), Entwicklung {ENTW.sum()}, Test {(~ENTW).sum()}")

def bewegung(T, M, k0col, k1col, vortag=False):
    """Bewegung MO[k0] -> MC[k1-1] / ATR; vortag: 09:30 -> 16:00 des vorigen Tages."""
    k0 = T[k0col].values if k0col != "a" else T["a"].values; k1 = T[k1col].values
    ok = (k0 >= 0) & (k1 > 0) & (k1 > k0)
    mv = np.where(ok, M["MC"][np.maximum(k1 - 1, 0)] - M["MO"][np.maximum(k0, 0)], np.nan) / T.ATR.values
    if vortag: mv = np.r_[np.nan, mv[:-1]]
    return mv

PAARE = {"MNQ": [("0930", "1200"), ("0930", "1400"), ("0930", "1555"), ("1000", "1200"), ("1000", "1400"), ("1000", "1555"), ("1200", "1400"), ("1200", "1555")],
         "GOLD": [("0820", "1200"), ("0820", "1400"), ("0820", "1625"), ("0930", "1200"), ("0930", "1400"), ("0930", "1625"), ("1200", "1400"), ("1200", "1625")]}
VOR = {"0820": "0720", "0930": "0830", "1000": "0900", "1200": "1100"}
QS = [0.25, 0.5, 0.75]; STOPS = [0.0, 0.25, 0.5]; KOST = {"MNQ": 1.74, "GOLD": 0.42}
pfv = lambda v: v[v > 0].sum() / max(-v[v < 0].sum(), 1e-12)
def robust(p, m):
    out = []
    for sel in (m & ENTW, m & ~ENTW):
        v = p[sel]; out.append(len(v) >= 30 and v.sum() > 0 and pfv(v) >= 1.15)
    return out[0] and out[1]

ERG = []; rng = np.random.default_rng(725)
for ziel, sig in (("MNQ", "GOLD"), ("GOLD", "MNQ")):
    TZ, MZ = (TM, MNQ) if ziel == "MNQ" else (TG, GOLD); TS, MS = (TG, GOLD) if ziel == "MNQ" else (TM, MNQ)
    atrz = TZ.ATR.values
    for ein, aus in PAARE[ziel]:
        e = TZ[ein].values; x = TZ[aus].values; okz = (e > 0) & (x > e) & np.isfinite(atrz) & (atrz > 0)
        idx = np.flatnonzero(okz)
        R = {}
        for st in STOPS:
            for sd in (1, -1):
                r = np.full(len(e), np.nan)
                r[idx] = handel(e[idx].astype(np.int64), x[idx].astype(np.int64), np.full(len(idx), sd, np.int64), st * atrz[idx], MZ["MO"], MZ["MH"], MZ["ML"])
                R[(st, sd)] = r
        for w in ("W1", "W2", "W3"):
            if w == "W1": ms = bewegung(TS, MS, "a", ein); mz = bewegung(TZ, MZ, "a", ein)
            elif w == "W2": ms = bewegung(TS, MS, VOR[ein], ein); mz = bewegung(TZ, MZ, VOR[ein], ein)
            else: ms = bewegung(TS, MS, "0930", "1600", True); mz = bewegung(TZ, MZ, "0930", "1600", True)
            for typ in ("T1", "T2", "T3", "T4"):
                s = ms if typ in ("T1", "T2") else ms - mz
                vz = 1 if typ in ("T1", "T3") else -1
                for qi, q in enumerate(QS):
                    for si, st in enumerate(STOPS):
                        def pnl(sig_arr):
                            m = okz & np.isfinite(sig_arr) & (np.abs(sig_arr) > q); dr = vz * np.sign(sig_arr)
                            p = np.where(dr > 0, R[(st, 1)], R[(st, -1)]) - KOST[ziel]; return p, m
                        p, m = pnl(s)
                        ps, mp = pnl(np.r_[np.nan, s[:-1]])                                # Placebo: Vortages-Signal
                        dz = rng.choice([-1, 1], size=len(s)); pm = np.where(dz > 0, R[(st, 1)], R[(st, -1)]) - KOST[ziel]   # Muenze, gleiche Tage
                        ERG.append(dict(ziel=ziel, ein=ein, aus=aus, w=w, typ=typ, qi=qi, si=si, n_e=int((m & ENTW).sum()), n_t=int((m & ~ENTW).sum()),
                                        pf_e=pfv(p[m & ENTW]), pf_t=pfv(p[m & ~ENTW]), sum_e=p[m & ENTW].sum(), sum_t=p[m & ~ENTW].sum(),
                                        rob=robust(p, m), rob_m=robust(pm, m), rob_p=robust(ps, mp)))
E = pd.DataFrame(ERG); E.to_csv("nacht/r725_raster.csv", index=False)
print(f"\nVarianten gesamt {len(E)}")
for ziel in ("MNQ", "GOLD"):
    X = E[E.ziel == ziel]; a, b, c = X.rob.mean(), X.rob_m.mean(), X.rob_p.mean(); ok = a >= 2 * max(b, c) and a >= 0.015
    print(f"\nZIEL {ziel} ({len(X)} Varianten): robust {X.rob.sum()} ({100*a:.1f} %) | Muenze {X.rob_m.sum()} ({100*b:.1f} %) | Placebo {X.rob_p.sum()} ({100*c:.1f} %) -> FAMILIE {'BESTEHT' if ok else 'besteht NICHT'}")
    for col in ("typ", "w"):
        print(f"  nach {col}: " + ", ".join(f"{k}: {100*v:.1f} %" for k, v in X.groupby(col).rob.mean().items()))
    # Kandidaten mit Nachbarschaft
    key = X.set_index(["ein", "aus", "w", "typ", "qi", "si"]).rob.to_dict(); kand = []
    for r in X[X.rob].itertuples():
        nb = [key.get((r.ein, r.aus, r.w, r.typ, r.qi + dq, r.si + ds_)) for dq, ds_ in ((-1, 0), (1, 0), (0, -1), (0, 1))]; nb = [v for v in nb if v is not None]
        if nb and np.mean(nb) >= 0.5: kand.append(r)
    print(f"  Kandidaten mit robuster Nachbarschaft: {len(kand)}")
    for r in sorted(kand, key=lambda r: -r.pf_e)[:12]:
        print(f"    {r.ein}->{r.aus} {r.w} {r.typ} q {QS[r.qi]} Stop {STOPS[r.si]}: Entw. {r.n_e} Tr. PF {r.pf_e:.2f} ({r.sum_e:+.0f}) | Test {r.n_t} Tr. PF {r.pf_t:.2f} ({r.sum_t:+.0f})")
