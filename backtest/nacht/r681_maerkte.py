# r681: Vorab nacht/r681_vorab.json (Commit 1162e4b). Andere Maerkte (Silber, Euro, Rohoel = HistData-Minuten; BTC = Binance): T1 Gold-Nacht-Regel,
# T2 Eroeffnungsimpuls, T3 Vorwochen-Ausbruch (unveraendert uebertragen), T4 Zeitstruktur-Landschaft (Info). Aufruf: ... MARKT | auswertung
import sys, io, contextlib, itertools, warnings; warnings.filterwarnings("ignore"); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd, numba
s50 = open("nacht/r650_nacht_ny_pruefung.py").read(); exec(s50[s50.index("@numba.njit"):s50.rindex('if __name__ == "__main__":')])   # handel, tagestabelle
pf_ = lambda x: x[x > 0].sum() / max(-x[x < 0].sum(), 1e-12) if len(x) else np.nan
tsr_ = lambda sek: (sek - 18 * 3600) % 86400
def rma(x, n): return pd.Series(x).ewm(alpha=1.0 / n, adjust=False).mean().to_numpy()
def atr(h, l, c, n=14):
    pc = np.r_[c[0], c[:-1]]; return rma(np.maximum(h - l, np.maximum(abs(h - pc), abs(l - pc))), n)
B13 = [("2013-15", 2013, 2015), ("2016-18", 2016, 2018), ("2019-21", 2019, 2021), ("2022-23", 2022, 2023), ("2024-26", 2024, 2026)]
MK = {"SILBER": dict(datei="daten/hd_xagusd_1m.parquet", kost=0.0005, bl=B13, mult=1000, kontrakt="SIL (1.000 oz)", offen=30000, start=2013),
      "EURO": dict(datei="daten/hd_eurusd_1m.parquet", kost=0.0002, bl=B13, mult=12500, kontrakt="M6E (12.500 EUR)", offen=30000, start=2013),
      "ROHOEL": dict(datei="daten/hd_wtiusd_1m.parquet", kost=0.0004, bl=[("2017-18", 2017, 2018), ("2019", 2019, 2019), ("2020", 2020, 2020), ("2021", 2021, 2021), ("2022-23", 2022, 2023)],
                     mult=100, kontrakt="MCL (100 bbl)", offen=32400, start=2017),
      "BTC": dict(datei=None, kost=0.0008, bl=[("2018-19", 2018, 2019), ("2020-21", 2020, 2021), ("2022", 2022, 2022), ("2023-24", 2023, 2024), ("2025-26", 2025, 2026)],
                  mult=0.1, kontrakt="MBT (0,1 BTC)", offen=34200, start=2018)}
TB = [None, 72000, 0, 10800, 21600, 30600, 34200, 39600, 48600, 57600, 61200]


@numba.njit
def handel_ziel(e, x, d, sd, R, MO_, MH_, ML_):
    """Einstieg MO[e], Stop sd, Ziel R x sd (ab Kerze e, Stop zuerst), sonst MO[x]."""
    out = np.empty(len(e))
    for i in range(len(e)):
        ein = MO_[e[i]]; st = ein - d[i] * sd[i]; tg = ein + d[i] * R * sd[i]; aus = MO_[x[i]]
        for r in range(e[i], x[i]):
            if d[i] > 0:
                if ML_[r] <= st: aus = st if r == e[i] else min(st, MO_[r]); break
                if MH_[r] >= tg: aus = tg if r == e[i] else max(tg, MO_[r]); break
            else:
                if MH_[r] >= st: aus = st if r == e[i] else max(st, MO_[r]); break
                if ML_[r] <= tg: aus = tg if r == e[i] else min(tg, MO_[r]); break
        out[i] = d[i] * (aus - ein)
    return out


def lade(m):
    if m == "BTC":
        ns = {"__name__": "modul"}; exec(open("nacht/r671_btc_zeitstruktur.py").read().rsplit('if __name__ == "__main__":', 1)[0], ns)
        t, MO_, MH_, ML_, MC_ = ns["t"], ns["MO"], ns["MH"], ns["ML"], ns["MC"]
    else:
        import glob
        K = pd.concat([pd.read_parquet(f) for f in sorted(glob.glob(MK[m]["datei"].replace("_1m.parquet", "*_1m.parquet")))]).sort_values("t").drop_duplicates("t")
        v = pd.to_datetime(K.t, unit="s").dt.strftime("%Y%m").value_counts(); print(f"  Monate mit Daten {int((v > 10000).sum())}, duenn (< 10.000 Min): {sorted(v[v <= 10000].index)[:12]}", flush=True)
        t = K.t.to_numpy(np.int64); MO_, MH_, ML_, MC_ = (K[c].to_numpy(np.float64) for c in "ohlc")
    ny = pd.to_datetime(t, unit="s", utc=True).tz_convert("America/New_York"); sod = (ny.hour * 3600 + ny.minute * 60 + ny.second).to_numpy()
    TSR_ = ((sod - 64800) % 86400).astype(np.int64)
    DAYR_ = ((ny + pd.Timedelta(hours=6)).tz_localize(None).normalize() - pd.Timestamp("2000-01-01")).days.to_numpy().astype(np.int64); d0_ = int(DAYR_.min()); DAYR_ -= d0_
    nd = int(DAYR_.max()) + 1; TAGD = pd.to_datetime(np.arange(nd) + d0_, unit="D", origin="2000-01-01")
    ds_ = np.r_[0, np.flatnonzero(np.diff(DAYR_)) + 1]; de_ = np.r_[ds_[1:], len(DAYR_)]
    # Zeitkontrolle: Minuten je NY-Stunde im Sommer und Winter (17-18 Uhr muss leer sein, ausser BTC)
    for mon in (1, 7):
        sel = (ny.month == mon) & (ny.year == ny.year.max() - 1); h = pd.Series(ny.hour[sel]).value_counts().reindex(range(24), fill_value=0)
        print(f"  Zeitkontrolle Monat {mon}: Minuten 16 Uhr {h[16]}, 17 Uhr {h[17]}, 18 Uhr {h[18]}", flush=True)
    return dict(t=t, MO=MO_, MH=MH_, ML=ML_, MC=MC_, TSR=TSR_, DAYR=DAYR_, d0=d0_, ds=ds_, de=de_, WT=TAGD.weekday.to_numpy(), JAHR=TAGD.year.to_numpy())


def bewerte(net, jahr, L, S, bl, rng, mult, jahre):
    b = [float(net[(jahr >= a) & (jahr <= e)].sum()) for _, a, e in bl]; p = pf_(net)
    p95 = float(np.quantile([pf_(np.where(rng.random(len(net)) < 0.5, L, S)) for _ in range(200)], 0.95)) if len(net) >= 10 else np.nan
    js = pd.Series(net).groupby(jahr).sum()
    return dict(N=len(net), je_Jahr=round(len(net) / jahre, 1), PF=round(p, 3), Bl_pos=sum(x > 0 for x in b), P95=round(p95, 3),
                robust=bool(len(net) >= 60 and p >= 1.15 and sum(x > 0 for x in b) >= 4 and p > p95), Jahre_plus=f"{(js > 0).sum()}/{len(js)}",
                usd_Kontrakt_Jahr=round(net.sum() * mult / jahre), Treffer=f"{100 * (net > 0).mean():.0f} %")


def lauf_markt(m):
    cfg = MK[m]; D = lade(m); rng = np.random.default_rng(681); MO_, MH_, ML_, MC_ = D["MO"], D["MH"], D["ML"], D["MC"]
    ende = 61200 if m == "BTC" else 60900                     # Fix: CME-/CFD-Maerkte pausieren 17-18 Uhr -> Tagesende 16:55 (wie Gold r668), sonst fielen fast alle Tage weg
    TBm = [ende if s == 61200 else s for s in TB]
    zeiten = sorted({72000, 30000, 30900, 32400, 33300, 34200, 35100, 59100, 51900} | {s for s in TBm if s is not None and s != ende},
                    key=lambda s: (s - 64800) % 86400) + [ende]
    T = tagestabelle(D["ds"], D["de"], D["DAYR"], D["TSR"], MO_, MH_, ML_, MC_, zeiten); T["jahr"] = D["JAHR"][T.d.values]; T["wt"] = D["WT"][T.d.values]
    T = T[(T.wt < 5) & (T.jahr >= cfg["start"])].reset_index(drop=True); a = T.a.values; atrv = T.ATRv.values; jahr = T.jahr.values
    jahre = (T.d.max() - T.d.min()) / 365.25; kc = lambda s: a if s is None else T[f"k{s}"].values; rows = []
    print(f"{m}: {len(T)} Werktags-Sitzungen {jahr.min()}-{jahr.max()}", flush=True)
    def zwei(e, x, sd, R=None):
        i1 = np.ones(len(e), np.int64)
        if R is None: return handel(e, x, i1, sd, MO_, MH_, ML_), handel(e, x, -i1, sd, MO_, MH_, ML_)
        return handel_ziel(e, x, i1, sd, R, MO_, MH_, ML_), handel_ziel(e, x, -i1, sd, R, MO_, MH_, ML_)
    # ---- T1 Gold-Nacht-Regel
    for nm, s0, s1, sx in (("T1 GNF 20:00->08:20, raus 16:25", 72000, 30000, 59100), ("T1-Info Rohoel 20:00->09:00, raus 14:25", 72000, 32400, 51900)):
        if nm.startswith("T1-Info") and m != "ROHOEL": continue
        k0, k1, kx = kc(s0), kc(s1), kc(sx); r = np.where((k0 > a) & (k1 > k0), MC_[np.maximum(k1 - 1, 0)] - MO_[np.maximum(k0, 0)], np.nan)
        for k in (0.75, 0.5):
            sel = np.flatnonzero((k1 > a) & (kx > k1) & np.isfinite(atrv) & np.isfinite(r) & (np.abs(r) > k * atrv))
            L, S = zwei(k1[sel].astype(np.int64), kx[sel].astype(np.int64), atrv[sel] * 0.5); kost = cfg["kost"] * MO_[k1[sel]]; L, S = L - kost, S - kost
            net = np.where(r[sel] > 0, L, S); rows.append(dict(Markt=m, Test=f"{nm}, k {k}", **bewerte(net, jahr[sel], L, S, cfg["bl"], rng, cfg["mult"], jahre)))
    # ---- T2 Eroeffnungsimpuls
    o = cfg["offen"]; ko, k15, kx = kc(o), kc(o + 900), kc(59100); mv = np.where((ko > a) & (k15 > ko), MC_[np.maximum(k15 - 1, 0)] - MO_[np.maximum(ko, 0)], np.nan)
    sel = np.flatnonzero((k15 > a) & (kx > k15) & np.isfinite(atrv) & np.isfinite(mv) & (np.abs(mv) > 0.15 * atrv))
    L, S = zwei(k15[sel].astype(np.int64), kx[sel].astype(np.int64), atrv[sel] * 0.25, 2.0); kost = cfg["kost"] * MO_[k15[sel]]; L, S = L - kost, S - kost
    net = np.where(mv[sel] > 0, L, S); rows.append(dict(Markt=m, Test=f"T2 Eroeffnungsimpuls ab {o // 3600:02d}:{o % 3600 // 60:02d}", **bewerte(net, jahr[sel], L, S, cfg["bl"], rng, cfg["mult"], jahre)))
    # ---- T3 Vorwochen-Ausbruch (r675-Code), nicht fuer BTC
    if m != "BTC":
        m75 = {"__name__": "modul"}; exec(open("nacht/r675_htf_niveaus.py").read().rsplit('if __name__ == "__main__":', 1)[0], m75)
        Dw = dict(MO=MO_, MH=MH_, ML=ML_, MC=MC_, TSR=D["TSR"], DAYR=D["DAYR"], d0=D["d0"], bar=60, kost=cfg["kost"], rel=True, tick=1e-4)
        Sw, lev = m75["sitzungen"](Dw, m); up, dn, runH, runL = lev["W"]
        basis = ((Sw.wt < 5) & (Sw.jahr >= cfg["start"]) & np.isfinite(Sw.ATR) & (Sw.kX < Sw.b) & (Sw.kE > Sw.a) & (Sw.kX > Sw.kE)).to_numpy()
        tU, tD = up * 1e-4, dn * 1e-4; upok = basis & np.isfinite(up) & (runH < up + tU); dnok = basis & np.isfinite(dn) & (runL > dn - tD); sw = np.flatnonzero(upok | dnok)
        for st, R in ((0.5, 2.0), (0.5, 0.0), (0.25, 2.0), (0.25, 0.0)):
            s_, side, d, j0, p, gL, gS = m75["ereignisse"](MO_, MH_, ML_, MC_, D["TSR"], sw.astype(np.int64), Sw.a.values[sw].astype(np.int64), Sw.kE.values[sw].astype(np.int64),
                                                         Sw.kX.values[sw].astype(np.int64), Sw.b.values[sw].astype(np.int64), np.nan_to_num(up[sw]), np.nan_to_num(dn[sw]),
                                                         upok[sw], dnok[sw], np.nan_to_num(tU[sw]), np.nan_to_num(tD[sw]), Sw.ATR.values[sw] * st, True, R, 60)
            L, S = gL - cfg["kost"] * p, gS - cfg["kost"] * p; net = np.where(d > 0, L, S)
            rows.append(dict(Markt=m, Test=f"T3 Vorwochen-Ausbruch Stop {st} {'2R' if R else 'Zeit'}", **bewerte(net, Sw.jahr.values[s_], L, S, cfg["bl"], rng, cfg["mult"], jahre)))
    print("  T1-T3 fertig", flush=True)
    # ---- T4 Zeitstruktur-Landschaft (wie r673, 100 Zufalls-Landschaften)
    bid = np.zeros(len(T), np.int64)
    for q, (_, a0, a1) in enumerate(cfg["bl"]): bid[(jahr >= a0) & (jahr <= a1)] = q
    LS = {}; V = []
    def ls(e_s, x_s, st):
        if (e_s, x_s, st) not in LS:
            e = kc(e_s).astype(np.int64); x = kc(x_s).astype(np.int64); ok = (e > a) & (x > e) & np.isfinite(atrv); i = np.flatnonzero(ok)
            Lx = np.full(len(T), np.nan); Sx = np.full(len(T), np.nan); l_, s_ = zwei(e[i], x[i], np.nan_to_num(atrv[i]) * st); kk = cfg["kost"] * MO_[e[i]]
            Lx[i] = l_ - kk; Sx[i] = s_ - kk; LS[(e_s, x_s, st)] = (Lx, Sx, ok)
        return LS[(e_s, x_s, st)]
    for i_, j_, l_ in itertools.combinations(range(len(TBm)), 3):
        s0, s1, x = TBm[i_], TBm[j_], TBm[l_]; k0, k1 = kc(s0), kc(s1); lang = ((0 if s1 is None else (s1 - 64800) % 86400) - (0 if s0 is None else (s0 - 64800) % 86400)) / 82800.0
        r = np.where((k0 >= a) & (k1 > k0), MC_[np.maximum(k1 - 1, 0)] - MO_[np.maximum(k0, 0)], np.nan)
        for st in (0.0, 0.5):
            Lx, Sx, ok = ls(s1, x, st)
            for k in (0.5, 1.0, 1.5):
                sel = ok & np.isfinite(r) & (np.abs(r) > k * atrv * np.sqrt(lang))
                if sel.sum() < 20: continue
                for sg in (1, -1): V.append((Lx[sel], Sx[sel], bid[sel], sg * np.sign(r[sel]) > 0))
    def land(richt):
        n = 0
        for (Lx, Sx, b, _), rr in zip(V, richt):
            net = np.where(rr, Lx, Sx)
            if len(net) < 100: continue
            gp = np.bincount(b, weights=np.where(net > 0, net, 0), minlength=5); gl = -np.bincount(b, weights=np.where(net < 0, net, 0), minlength=5)
            if gp.sum() / max(gl.sum(), 1e-12) >= 1.15 and ((gp - gl) > 0).sum() >= 4: n += 1
        return n
    echt = land([v[3] for v in V]); Z = np.array([land([rng.random(len(v[0])) < 0.5 for v in V]) for _ in range(100)])
    rows.append(dict(Markt=m, Test=f"T4 Zeitstruktur (Info): robuste Varianten von {len(V)}", N=echt, PF=np.nan, P95=float(np.quantile(Z, 0.95)), robust=bool(echt > Z.max()),
                     Jahre_plus=f"Zufall Median {int(np.median(Z))}, Max {Z.max()}"))
    R = pd.DataFrame(rows); R.to_csv(f"nacht/r681_{m}.csv", index=False); print(R.to_string(index=False), flush=True)


if __name__ == "__main__":
    pd.set_option("display.width", 250); pd.set_option("display.max_columns", 30)
    if sys.argv[1] == "auswertung":
        R = pd.concat([pd.read_csv(f"nacht/r681_{m}.csv") for m in MK]); R.to_csv("nacht/r681_alle.csv", index=False); print(R.to_string(index=False))
        print("\nROBUST (Kandidaten):"); print(R[(R.robust == True) & ~R.Test.str.startswith("T4")][["Markt", "Test", "N", "PF", "Bl_pos", "P95", "usd_Kontrakt_Jahr"]].to_string(index=False))
    else: lauf_markt(sys.argv[1])
