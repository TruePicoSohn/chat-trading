# r682: Vorab nacht/r682_vorab.json (Commit be5a194). Kreuzbestaetigung der Zeitstruktur-Landschaft zwischen Schwester-Maerkten (nur kostenlose Daten).
# Aufruf: python3 nacht/r682_kreuz.py MARKT  (GOLD|SILBER|ROHOEL|BRENT|BTC|ETH) -> nacht/r682_var_<MARKT>.parquet ;  ... auswertung
import sys, io, contextlib, glob, itertools, warnings; warnings.filterwarnings("ignore"); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd
m81 = {"__name__": "modul"}; exec(open("nacht/r681_maerkte.py").read().rsplit('if __name__ == "__main__":', 1)[0], m81)
tagestabelle, handel = m81["tagestabelle"], m81["handel"]
TB = m81["TB"]
BL = {"GOLD": [("2009-12", 2009, 2012), ("2013-16", 2013, 2016), ("2017-20", 2017, 2020), ("2021-23", 2021, 2023), ("2024-26", 2024, 2026)],
      "SILBER": m81["B13"], "ROHOEL": m81["MK"]["ROHOEL"]["bl"],
      "BRENT": [("2017-18", 2017, 2018), ("2019-20", 2019, 2020), ("2021-22", 2021, 2022), ("2023-24", 2023, 2024), ("2025-26", 2025, 2026)],
      "BTC": m81["MK"]["BTC"]["bl"], "ETH": m81["MK"]["BTC"]["bl"]}
KOST = {"GOLD": 0.0002, "SILBER": 0.0005, "ROHOEL": 0.0004, "BRENT": 0.0004, "BTC": 0.0008, "ETH": 0.0008}
START = {"GOLD": 2009, "SILBER": 2013, "ROHOEL": 2017, "BRENT": 2017, "BTC": 2018, "ETH": 2018}
PAARE = [("SILBER", "GOLD"), ("GOLD", "SILBER"), ("ROHOEL", "BRENT"), ("BRENT", "ROHOEL"), ("BTC", "ETH"), ("ETH", "BTC")]


def daten(m):
    if m in ("SILBER", "ROHOEL", "BTC"): return m81["lade"](m)
    if m == "ETH":
        ns = {"__name__": "modul"}; src = open("nacht/r671_btc_zeitstruktur.py").read().rsplit('if __name__ == "__main__":', 1)[0]
        exec(src.replace("BTCUSDT_1m_klines/BTCUSDT-1m-", "ETHUSDT_1m_klines/ETHUSDT-1m-"), ns); t, MO, MH, ML, MC = ns["t"], ns["MO"], ns["MH"], ns["ML"], ns["MC"]
    elif m == "BRENT":
        K = pd.concat([pd.read_parquet(f) for f in glob.glob("daten/hd_bcousd*_1m.parquet")]).sort_values("t").drop_duplicates("t")
        t = K.t.to_numpy(np.int64); MO, MH, ML, MC = (K[c].to_numpy(np.float64) for c in "ohlc")
    else:                                                                                   # GOLD: 5-s-Raster (korrigierte Zeiten), wie r668
        ns = {"__name__": "modul"}
        with contextlib.redirect_stdout(io.StringIO()): exec(open("nacht/gold_lader_korr.py").read(), ns)
        TAGD = pd.to_datetime(np.arange(int(ns["DAYR"].max()) + 1) + int(ns["d0"]), unit="D", origin="2000-01-01")
        return dict(MO=ns["MO"].astype(np.float64), MH=ns["MH"].astype(np.float64), ML=ns["ML"].astype(np.float64), MC=ns["MC"].astype(np.float64),
                    TSR=ns["TSR"], DAYR=ns["DAYR"], d0=int(ns["d0"]), ds=ns["ds"], de=ns["de"], WT=TAGD.weekday.to_numpy(), JAHR=TAGD.year.to_numpy())
    ny = pd.to_datetime(t, unit="s", utc=True).tz_convert("America/New_York"); sod = (ny.hour * 3600 + ny.minute * 60 + ny.second).to_numpy()
    TSR = ((sod - 64800) % 86400).astype(np.int64)
    DAYR = ((ny + pd.Timedelta(hours=6)).tz_localize(None).normalize() - pd.Timestamp("2000-01-01")).days.to_numpy().astype(np.int64); d0 = int(DAYR.min()); DAYR -= d0
    TAGD = pd.to_datetime(np.arange(int(DAYR.max()) + 1) + d0, unit="D", origin="2000-01-01"); ds = np.r_[0, np.flatnonzero(np.diff(DAYR)) + 1]
    return dict(MO=MO, MH=MH, ML=ML, MC=MC, TSR=TSR, DAYR=DAYR, d0=d0, ds=ds, de=np.r_[ds[1:], len(DAYR)], WT=TAGD.weekday.to_numpy(), JAHR=TAGD.year.to_numpy())


def landschaft(m):
    D = daten(m); MO, MH, ML, MC = D["MO"], D["MH"], D["ML"], D["MC"]; ende = 61200 if m in ("BTC", "ETH") else 60900
    TBm = [ende if s == 61200 else s for s in TB]; zeiten = sorted({s for s in TBm if s is not None and s != ende}, key=lambda s: (s - 64800) % 86400) + [ende]
    T = tagestabelle(D["ds"], D["de"], D["DAYR"], D["TSR"], MO, MH, ML, MC, zeiten); T["jahr"] = D["JAHR"][T.d.values]; T["wt"] = D["WT"][T.d.values]
    T = T[(T.wt < 5) & (T.jahr >= START[m])].reset_index(drop=True); a = T.a.values; atrv = T.ATRv.values; jahr = T.jahr.values; nT = len(T)
    print(f"{m}: {nT} Werktags-Sitzungen {jahr.min()}-{jahr.max()}", flush=True)
    bid = np.zeros(nT, np.int64)
    for q, (_, a0, a1) in enumerate(BL[m]): bid[(jahr >= a0) & (jahr <= a1)] = q
    kc = lambda s: a if s is None else T[f"k{s}"].values; LS = {}; rows = []
    def ls(e_s, x_s, st):
        if (e_s, x_s, st) not in LS:
            e = kc(e_s).astype(np.int64); x = kc(x_s).astype(np.int64); ok = (e > a) & (x > e) & np.isfinite(atrv); i = np.flatnonzero(ok); one = np.ones(len(i), np.int64)
            sd = np.nan_to_num(atrv[i]) * st; kk = KOST[m] * MO[e[i]]; L = np.full(nT, np.nan); S = np.full(nT, np.nan)
            L[i] = handel(e[i], x[i], one, sd, MO, MH, ML) - kk; S[i] = handel(e[i], x[i], -one, sd, MO, MH, ML) - kk; LS[(e_s, x_s, st)] = (L, S, ok)
        return LS[(e_s, x_s, st)]
    nm = lambda s: "18:00" if s is None else ("Ende" if s == ende else f"{s // 3600:02d}:{s % 3600 // 60:02d}")
    for i_, j_, l_ in itertools.combinations(range(len(TBm)), 3):
        s0, s1, x = TBm[i_], TBm[j_], TBm[l_]; k0, k1 = kc(s0), kc(s1)
        lang = ((0 if s1 is None else (s1 - 64800) % 86400) - (0 if s0 is None else (s0 - 64800) % 86400)) / 82800.0
        r = np.where((k0 >= a) & (k1 > k0), MC[np.maximum(k1 - 1, 0)] - MO[np.maximum(k0, 0)], np.nan)
        for st in (0.0, 0.5):
            L, S, ok = ls(s1, x, st)
            for k in (0.5, 1.0, 1.5):
                sel = ok & np.isfinite(r) & (np.abs(r) > k * atrv * np.sqrt(lang))
                for rich, sg in (("mit", 1), ("gegen", -1)):
                    lg = sg * np.sign(r[sel]) > 0; net = np.where(lg, L[sel], S[sel]); b = bid[sel]
                    gp = np.bincount(b, weights=np.where(net > 0, net, 0), minlength=5); gl = -np.bincount(b, weights=np.where(net < 0, net, 0), minlength=5)
                    pf = gp.sum() / max(gl.sum(), 1e-12) if len(net) else np.nan; blp = int(((gp - gl) > 0).sum())
                    rows.append(dict(Signal=f"{nm(s0)}-{nm(s1)}", Handel=f"{nm(s1)}-{nm(x)}", k=k, Stop=st, Richtung=rich, N=len(net), je_Jahr=round(len(net) / (nT / 252), 1),
                                     PF=round(pf, 3), Bl_pos=blp, robust=bool(len(net) >= 100 and pf >= 1.15 and blp >= 4),
                                     Long_PF=round(pf_(net[lg]), 2) if lg.any() else np.nan, Short_PF=round(pf_(net[~lg]), 2) if (~lg).any() else np.nan))
    V = pd.DataFrame(rows); V.to_parquet(f"nacht/r682_var_{m}.parquet", index=False)
    print(f"  Varianten {len(V)}, robust {int(V.robust.sum())} ({100 * V.robust.mean():.1f} %)", flush=True)


pf_ = lambda x: x[x > 0].sum() / max(-x[x < 0].sum(), 1e-12) if len(x) else np.nan

if __name__ == "__main__":
    pd.set_option("display.width", 250); pd.set_option("display.max_columns", 30); pd.set_option("display.max_rows", 100)
    if sys.argv[1] != "auswertung": landschaft(sys.argv[1]); sys.exit()
    KEY = ["Signal", "Handel", "k", "Stop", "Richtung"]; rng = np.random.default_rng(682); zus = []; kand = []
    for A, B in PAARE:
        VA = pd.read_parquet(f"nacht/r682_var_{A}.parquet"); VB = pd.read_parquet(f"nacht/r682_var_{B}.parquet")
        M = VA.merge(VB, on=KEY, suffixes=("_A", "_B")); S = M[M.robust_A]; grund = M.robust_B.mean(); beob = S.robust_B.mean() if len(S) else np.nan
        zuf = np.array([M.robust_B.values[rng.choice(len(M), len(S), replace=False)].mean() for _ in range(10000)]) if len(S) else np.array([np.nan])
        p = float(np.mean(zuf >= beob)) if len(S) else np.nan; beide = S[S.robust_B]
        ok = bool(len(S) and p < 0.01 and len(beide) >= 3)
        zus.append(dict(Richtung=f"{A} -> {B}", Varianten=len(M), robust_A=len(S), davon_robust_B=len(beide), Anteil=f"{100 * beob:.1f} %" if len(S) else "-",
                        Grundanteil_B=f"{100 * grund:.1f} %", p=round(p, 4), bestaetigt=ok))
        if len(beide): kand.append(beide.assign(Paar=f"{A}/{B}", minPF=np.minimum(beide.PF_A, beide.PF_B)))
    Z = pd.DataFrame(zus); Z.to_csv("nacht/r682_kreuz.csv", index=False); print("KREUZBESTAETIGUNG:"); print(Z.to_string(index=False))
    if kand:
        K = pd.concat(kand).drop_duplicates(subset=KEY + ["Paar"]).sort_values("minPF", ascending=False); K.to_csv("nacht/r682_kandidaten.csv", index=False)
        print("\nVARIANTEN ROBUST AUF BEIDEN MAERKTEN (beste 25 nach kleinstem PF):")
        print(K[["Paar"] + KEY + ["N_A", "PF_A", "Bl_pos_A", "N_B", "PF_B", "Bl_pos_B", "je_Jahr_A", "minPF"]].head(25).to_string(index=False))
