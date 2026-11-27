# r675: Vorab nacht/r675_vorab.json (Commit 4669aa1). Wochen-/Monatsniveaus (Vorwoche, Vormonat, 20-Sitzungen) - Ausbruch (A) und Fehlausbruch (F)
# auf MNQ (2021-26), Gold (2009-26, 5-s), BTC und ETH (2018-26). Aufruf: python3 nacht/r675_htf_niveaus.py MNQ|GOLD|BTC|ETH  bzw.  ... auswertung
import sys, io, contextlib, itertools, warnings; warnings.filterwarnings("ignore"); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd, numba

T_EIN_ENDE = 72000      # 14:00 NY in Sekunden seit 18:00
T_AUS = 78900           # 15:55 NY
NIVEAUS = ("W", "M", "D20"); SETUPS = ("A", "F"); STOPS = (0.25, 0.5); ZIELE = (2.0, 0.0)
BL = {"MNQ": [("2021", 2021, 2021), ("2022", 2022, 2022), ("2023", 2023, 2023), ("2024", 2024, 2024), ("2025-26", 2025, 2026)],
      "GOLD": [("2009-12", 2009, 2012), ("2013-16", 2013, 2016), ("2017-20", 2017, 2020), ("2021-23", 2021, 2023), ("2024-26", 2024, 2026)],
      "BTC": [("2018-19", 2018, 2019), ("2020-21", 2020, 2021), ("2022", 2022, 2022), ("2023-24", 2023, 2024), ("2025-26", 2025, 2026)]}
BL["ETH"] = BL["BTC"]
START = {"MNQ": 2021, "GOLD": 2009, "BTC": 2018, "ETH": 2018}
pf_ = lambda x: x[x > 0].sum() / max(-x[x < 0].sum(), 1e-12) if len(x) else np.nan


def rma(x, n): return pd.Series(x).ewm(alpha=1.0 / n, adjust=False).mean().to_numpy()


def atr(h, l, c, n=20):
    pc = np.r_[c[0], c[:-1]]; return rma(np.maximum(h - l, np.maximum(abs(h - pc), abs(l - pc))), n)


def lade(markt):
    """Liefert Kerzen (MO, MH, ML, MC, TSR), Sitzungsgrenzen ds/de, Sitzungsdatum, Kerzenlaenge, Kosten, Tick-Regel."""
    if markt == "MNQ":
        d = pd.read_parquet("daten/mnq_1m_db.parquet", columns=["t", "o_adj", "h_adj", "l_adj", "c_adj"])
        d = d[d.t >= pd.Timestamp("2020-10-01", tz="UTC").timestamp()].sort_values("t").drop_duplicates("t")
        t = d.t.to_numpy(np.int64); MO, MH, ML, MC = (d[k].to_numpy(np.float64) for k in ("o_adj", "h_adj", "l_adj", "c_adj"))
        ny = pd.to_datetime(t, unit="s", utc=True).tz_convert("America/New_York"); sod = (ny.hour * 3600 + ny.minute * 60 + ny.second).to_numpy()
        TSR = ((sod - 64800) % 86400).astype(np.int64)
        DAYR = ((ny + pd.Timedelta(hours=6)).tz_localize(None).normalize() - pd.Timestamp("2000-01-01")).days.to_numpy().astype(np.int64)
        d0 = int(DAYR.min()); DAYR -= d0
        return dict(MO=MO, MH=MH, ML=ML, MC=MC, TSR=TSR, DAYR=DAYR, d0=d0, bar=60, kost=1.74, rel=False, tick=0.25)
    if markt == "GOLD":
        ns = {"__name__": "modul"}
        with contextlib.redirect_stdout(io.StringIO()): exec(open("nacht/gold_lader_korr.py").read(), ns)
        out = dict(MO=ns["MO"], MH=ns["MH"], ML=ns["ML"], MC=ns["MC"], TSR=ns["TSR"], DAYR=ns["DAYR"], d0=int(ns["d0"]), bar=5, kost=0.42, rel=False, tick=0.10)
        ns.clear(); return out
    sym = {"BTC": "BTCUSDT", "ETH": "ETHUSDT"}[markt]
    src = open("nacht/r671_btc_zeitstruktur.py").read().rsplit('if __name__ == "__main__":', 1)[0]
    src = src.replace("BTCUSDT_1m_klines/BTCUSDT-1m-", f"{sym}_1m_klines/{sym}-1m-"); ns = {"__name__": "modul"}; exec(src, ns)
    return dict(MO=ns["MO"], MH=ns["MH"], ML=ns["ML"], MC=ns["MC"], TSR=ns["TSR"].astype(np.int64), DAYR=ns["DAYR"], d0=int(ns["d0"]), bar=60, kost=0.0008, rel=True, tick=1e-4)


def sitzungen(D, markt):
    DAYR = D["DAYR"]; ds = np.r_[0, np.flatnonzero(np.diff(DAYR)) + 1]; de = np.r_[ds[1:], len(DAYR)]
    S = pd.DataFrame({"a": ds, "b": de}); S["datum"] = pd.to_datetime(DAYR[ds] + D["d0"], unit="D", origin="2000-01-01")
    S["H"] = np.maximum.reduceat(D["MH"], ds); S["L"] = np.minimum.reduceat(D["ML"], ds); S["C"] = D["MC"][de - 1]
    S["ATR"] = pd.Series(atr(S.H.values, S.L.values, S.C.values, 20)).shift(1).to_numpy()
    S["wt"] = S.datum.dt.weekday; S["jahr"] = S.datum.dt.year
    S["woche"] = S.datum - pd.to_timedelta(S.wt, unit="D"); S["monat"] = S.datum.dt.year * 12 + S.datum.dt.month - 1
    TSR = D["TSR"]
    S["kE"] = [a + np.searchsorted(TSR[a:b], T_EIN_ENDE) for a, b in zip(S.a, S.b)]
    S["kX"] = [a + np.searchsorted(TSR[a:b], T_AUS) for a, b in zip(S.a, S.b)]
    lev = {}
    for nv, key, schritt in (("W", "woche", pd.Timedelta(days=7)), ("M", "monat", 1)):
        G = S.groupby(key).agg(H=("H", "max"), L=("L", "min")); vor = G.shift(1); ok = (G.index.to_series().diff() == schritt).to_numpy()
        vor.loc[~ok] = np.nan; up = S[key].map(vor.H).to_numpy(); dn = S[key].map(vor.L).to_numpy()
        runH = S.groupby(key).H.transform(lambda x: x.cummax().shift(1)).fillna(-np.inf).to_numpy()
        runL = S.groupby(key).L.transform(lambda x: x.cummin().shift(1)).fillna(np.inf).to_numpy()
        lev[nv] = (up, dn, runH, runL)
    up = S.H.rolling(20).max().shift(1).to_numpy(); dn = S.L.rolling(20).min().shift(1).to_numpy()
    lev["D20"] = (up, dn, np.full(len(S), -np.inf), np.full(len(S), np.inf))
    return S, lev


@numba.njit
def handel(j0, p, d, sd, R, x, istA, MO, MH, ML):
    st = p - d * sd; tg = p + d * R * sd
    for r in range(j0, x):
        if d > 0:
            if ML[r] <= st: return (st if r == j0 else min(st, MO[r])) - p
            if R > 0 and (r > j0 or not istA) and MH[r] >= tg: return (tg if r == j0 else max(tg, MO[r])) - p
        else:
            if MH[r] >= st: return p - (st if r == j0 else max(st, MO[r]))
            if R > 0 and (r > j0 or not istA) and ML[r] <= tg: return p - (tg if r == j0 else min(tg, MO[r]))
    return d * (MO[x] - p)


@numba.njit
def ereignisse(MO, MH, ML, MC, TSR, sess, A_, kE, kX, B_, up, dn, upok, dnok, tU, tD, sd, setupA, R, bar):
    n = len(sess); o_s = np.empty(2 * n, np.int64); o_side = np.empty(2 * n, np.int64); o_d = np.empty(2 * n, np.int64)
    o_j = np.empty(2 * n, np.int64); o_p = np.empty(2 * n); o_L = np.empty(2 * n); o_S = np.empty(2 * n); m = 0
    for q in range(n):
        a = A_[q]; e = kE[q]; x = kX[q]; b = B_[q]
        hiDone = not upok[q]; loDone = not dnok[q]; cH = -1; cL = -1
        for i in range(a, e):
            hc = (not hiDone) and MH[i] >= up[q] + tU[q]
            lc = (not loDone) and ML[i] <= dn[q] - tD[q]
            if hc and lc:
                hiDone = True; loDone = True; break
            if hc:
                hiDone = True; cH = i
            if lc:
                loDone = True; cL = i
            if hiDone and loDone: break
        for side in (1, -1):
            ci = cH if side == 1 else cL
            if ci < 0: continue
            lvl = up[q] if side == 1 else dn[q]
            if setupA:
                j0 = ci; d = side
                p = max(lvl + tU[q], MO[ci]) if side == 1 else min(lvl - tD[q], MO[ci])
            else:
                j0 = -1; j = ci
                while j < b - 1 and TSR[j] - TSR[ci] <= 3600:
                    if (TSR[j] + bar) % 900 == 0 and ((side == 1 and MC[j] < lvl) or (side == -1 and MC[j] > lvl)):
                        j0 = j + 1; break
                    j += 1
                if j0 < 0 or j0 >= x: continue
                d = -side; p = MO[j0]
            if j0 >= x: continue
            o_s[m] = sess[q]; o_side[m] = side; o_d[m] = d; o_j[m] = j0; o_p[m] = p
            o_L[m] = handel(j0, p, 1, sd[q], R, x, setupA, MO, MH, ML); o_S[m] = handel(j0, p, -1, sd[q], R, x, setupA, MO, MH, ML); m += 1
    return o_s[:m], o_side[:m], o_d[:m], o_j[:m], o_p[:m], o_L[:m], o_S[:m]


def markt_lauf(markt):
    D = lade(markt); S, lev = sitzungen(D, markt); print(f"{markt}: {len(D['MO']):,} Kerzen, {len(S)} Sitzungen {S.datum.min().date()}..{S.datum.max().date()}", flush=True)
    basis = (S.wt < 5) & (S.jahr >= START[markt]) & np.isfinite(S.ATR) & (S.kX < S.b) & (S.kE > S.a) & (S.kX > S.kE)
    Z = []
    for nv in NIVEAUS:
        up, dn, runH, runL = lev[nv]
        tU = up * D["tick"] if D["rel"] else np.full(len(S), D["tick"]); tD = dn * D["tick"] if D["rel"] else np.full(len(S), D["tick"])
        upok = basis.to_numpy() & np.isfinite(up) & (runH < up + tU); dnok = basis.to_numpy() & np.isfinite(dn) & (runL > dn - tD)
        sel = np.flatnonzero(upok | dnok)
        for setup, st, R in itertools.product(SETUPS, STOPS, ZIELE):
            r = ereignisse(D["MO"], D["MH"], D["ML"], D["MC"], D["TSR"], sel.astype(np.int64), S.a.values[sel].astype(np.int64), S.kE.values[sel].astype(np.int64),
                           S.kX.values[sel].astype(np.int64), S.b.values[sel].astype(np.int64), np.nan_to_num(up[sel]), np.nan_to_num(dn[sel]), upok[sel], dnok[sel],
                           np.nan_to_num(tU[sel]), np.nan_to_num(tD[sel]), S.ATR.values[sel] * st, setup == "A", R, D["bar"])
            s_, side, d, j0, p, gL, gS = r
            if D["rel"]: nL, nS = gL / p - D["kost"], gS / p - D["kost"]
            else: nL, nS = gL - D["kost"], gS - D["kost"]
            Z.append(pd.DataFrame(dict(markt=markt, niveau=nv, setup=setup, stop=st, ziel=R, datum=S.datum.values[s_], jahr=S.jahr.values[s_], seite=side, d=d,
                                       zeit=D["TSR"][j0], preis=p, L=nL, S=nS)))
            print(f"  {nv} {setup} Stop {st} Ziel {R}: {len(s_)} Trades", flush=True)
    E = pd.concat(Z, ignore_index=True); E.to_parquet(f"nacht/r675_ev_{markt}.parquet", index=False)


def auswertung():
    pd.set_option("display.width", 260); pd.set_option("display.max_columns", 30); pd.set_option("display.max_rows", 200)
    rng = np.random.default_rng(675); rows = []
    for markt in ("MNQ", "GOLD", "BTC", "ETH"):
        E = pd.read_parquet(f"nacht/r675_ev_{markt}.parquet")
        for (nv, setup, st, R), g in E.groupby(["niveau", "setup", "stop", "ziel"], sort=False):
            L, S_, d, j = g.L.values, g.S.values, g.d.values, g.jahr.values; net = np.where(d > 0, L, S_)
            bl = [float(net[(j >= j0) & (j <= j1)].sum()) for _, j0, j1 in BL[markt]]; p = pf_(net)
            plc = np.array([pf_(np.where(rng.random(len(net)) < 0.5, L, S_)) for _ in range(200)]); p95 = float(np.quantile(plc, 0.95))
            jahre = (g.datum.max() - g.datum.min()).days / 365.25
            rows.append(dict(Markt=markt, Niveau=nv, Setup=setup, Stop=st, Ziel=("2R" if R else "Zeit"), N=len(net), je_Jahr=round(len(net) / max(jahre, 0.1), 1),
                             PF=round(p, 3), Bl_pos=sum(b > 0 for b in bl), P95=round(p95, 3), Long_PF=round(pf_(net[d > 0]), 2), Short_PF=round(pf_(net[d < 0]), 2),
                             robust=bool(len(net) >= 60 and p >= 1.15 and sum(b > 0 for b in bl) >= 4 and p > p95),
                             Bl=[round(b, 3 if markt in ("BTC", "ETH") else 0) for b in bl]))
    R = pd.DataFrame(rows); R.to_csv("nacht/r675_varianten.csv", index=False)
    print(R.drop(columns=["Bl"]).to_string(index=False))
    print("\nFamilie (Info): Median-PF je Setup x Niveau und Markt")
    print(R.pivot_table(index=["Setup", "Niveau"], columns="Markt", values="PF", aggfunc="median").round(3).to_string())
    print("\nrobuste Varianten je Markt:", R.groupby("Markt").robust.sum().to_dict())
    K = R.assign(pf1=R.PF > 1).groupby(["Niveau", "Setup", "Stop", "Ziel"]).agg(rob=("robust", "sum"), pf1=("pf1", "sum"), minPF=("PF", "min")).reset_index()
    kand = K[(K.rob >= 3) & (K.pf1 == 4)]
    print("\nVarianten robust auf >= 3 Maerkten (Top 10 nach Anzahl):"); print(K.sort_values(["rob", "minPF"], ascending=False).head(10).to_string(index=False))
    print("\nURTEIL:", "KANDIDAT(EN): " + "; ".join(f"{r.Niveau} {r.Setup} Stop {r.Stop} {r.Ziel}" for r in kand.itertuples()) if len(kand) else "KEIN FUND (keine Variante robust auf >= 3 von 4 Maerkten mit PF > 1 auf dem vierten)")
    print("\nKalender-Frage (Info): Median-PF W/M vs. D20 je Markt")
    print(R.assign(kal=np.where(R.Niveau == "D20", "D20", "W/M")).pivot_table(index="kal", columns="Markt", values="PF", aggfunc="median").round(3).to_string())


if __name__ == "__main__":
    if sys.argv[1] == "auswertung": auswertung()
    else: markt_lauf(sys.argv[1])
