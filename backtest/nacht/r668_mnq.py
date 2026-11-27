# r668 MNQ: Vorab nacht/r668_vorab.json (Commit c0f49bc). B Fenster->Fenster ueber die ganze Globex-Sitzung (2.640 Varianten), MNQ-Ticks 2024-11..2026-11. NUR TICKS.
# Kandidaten sind in-sample (2 Jahre) -> Aussertest auf NQ-Minutendaten nur nach Nutzer-Okay.
import sys, io, contextlib, itertools, warnings; warnings.filterwarnings("ignore"); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd, numba
SP = "/tmp/claude-0/-home-user-chat-trading/753563d0-4c33-5f8a-8539-feba54a2882c/scratchpad/"
s50 = open("nacht/r650_nacht_ny_pruefung.py").read(); exec(s50[s50.index("@numba.njit"):s50.rindex('if __name__ == "__main__":')])   # handel, tagestabelle
pf_ = lambda x: x[x > 0].sum() / max(-x[x < 0].sum(), 1e-9) if len(x) else np.nan
tsr_ = lambda sek: (sek - 18 * 3600) % 86400
def rma(x, n): return pd.Series(x).ewm(alpha=1.0 / n, adjust=False).mean().to_numpy()
def atr(h, l, c, n=14):
    pc = np.r_[c[0], c[:-1]]; return rma(np.maximum(h - l, np.maximum(abs(h - pc), abs(l - pc))), n)
KOST = 1.74; NPL = 50
z = np.load(SP + "mnq5s.npz"); t = z["t"]; MO, MH, ML, MC = z["O"], z["H"], z["L"], z["C"]
ny = pd.to_datetime(t, unit="s", utc=True).tz_convert("America/New_York"); sod = (ny.hour * 3600 + ny.minute * 60 + ny.second).to_numpy()
TSR = (sod - 64800) % 86400
DAYR = ((ny + pd.Timedelta(hours=6)).tz_localize(None).normalize() - pd.Timestamp("2000-01-01")).days.to_numpy().astype(np.int64)
d0 = DAYR.min(); DAYR -= d0; nd = int(DAYR.max()) + 1; TAG_DAT = pd.to_datetime(np.arange(nd) + d0, unit="D", origin="2000-01-01"); WT_TAG = TAG_DAT.weekday.to_numpy()
ds = np.r_[0, np.flatnonzero(np.diff(DAYR)) + 1]; de = np.r_[ds[1:], len(DAYR)]
GRENZEN = [pd.Timestamp(x) for x in ("2025-05-25", "2025-11-25", "2026-05-25")]
TB = [None, 72000, 0, 10800, 21600, 30600, 34200, 36000, 39600, 46800, 52200, 57300]
nm_ = lambda s: "18:00" if s is None else f"{s // 3600:02d}:{s % 3600 // 60:02d}"
tsr = lambda s: 0 if s is None else (s - 64800) % 86400

if __name__ == "__main__":
    pd.set_option("display.width", 260); pd.set_option("display.max_columns", 30); pd.set_option("display.max_rows", 200)
    zeiten = sorted({s for s in TB if s is not None}, key=lambda s: (s - 64800) % 86400) + [60000]
    T = tagestabelle(ds, de, DAYR, TSR, MO, MH, ML, MC, zeiten); T = T[WT_TAG[T.d.values] < 5].reset_index(drop=True)
    dat = TAG_DAT[T.d.values]; blk_id = np.searchsorted(np.array(GRENZEN, dtype="datetime64[ns]"), dat.values, side="right")
    atrv = T.ATRv.values; a = T.a.values; nT = len(T); rng = np.random.default_rng(6680); kcol = lambda s: a if s is None else T[f"k{s}"].values
    print(f"Handelstage {nT} ({dat.min().date()} .. {dat.max().date()}), je Block {np.bincount(blk_id).tolist()}", flush=True)
    blk4 = lambda b, x: [float(x[b == i].sum()) for i in range(4)]
    def bewertung(net, b, Lsel, Ssel):
        bl = blk4(b, net); p = pf_(net)
        plc = np.array([pf_(np.where(rng.random(len(net)) < 0.5, Lsel, Ssel)) for _ in range(NPL)]); p95 = float(np.quantile(plc, 0.95))
        cn = np.where(rng.random(len(net)) < 0.5, Lsel, Ssel); cbl = blk4(b, cn)
        return dict(N=len(net), PF=round(p, 3), Bl_pos=sum(x > 0 for x in bl), Bl=[round(x) for x in bl], P95=round(p95, 3),
                    robust=bool(len(net) >= 60 and p >= 1.15 and sum(x > 0 for x in bl) >= 3 and p > p95),
                    muenze=bool(len(net) >= 60 and pf_(cn) >= 1.15 and sum(x > 0 for x in cbl) >= 3 and pf_(cn) > p95),
                    min_bl_pf=round(min(pf_(net[b == i]) for i in range(4)), 3))
    # F5-Tagesreihe (3 MNQ, Pine-Nachbau aus Ticks) fuer die Korrelation
    m6 = {"__name__": "modul"}
    with contextlib.redirect_stdout(io.StringIO()): exec(open("nacht/r666_f5_neue_erkenntnisse.py").read().rsplit('if __name__ == "__main__":', 1)[0], m6)
    f5 = m6["regeln"](m6["kandidaten2"](m6["P5"]), m6["P5"]).groupby("tag").usd.sum()
    F5 = pd.Series(f5.reindex(T.d.values + d0).fillna(0).values)
    print(f"F5-Tagesreihe: {int((F5 != 0).sum())} Tage mit Trades, Summe {F5.sum():+.0f} $", flush=True)
    LS = {}
    def ls(e_s, x_s, st):
        key = (e_s, x_s, st)
        if key not in LS:
            e = kcol(e_s).astype(np.int64); x = kcol(x_s).astype(np.int64); ok = (e > a) & (x > e) & np.isfinite(atrv); i = np.flatnonzero(ok)
            sa = np.nan_to_num(atrv) * st; L = np.full(nT, np.nan); S = np.full(nT, np.nan)
            L[i] = handel(e[i], x[i], np.ones(len(i), np.int64), sa[i], MO, MH, ML) - KOST; S[i] = handel(e[i], x[i], -np.ones(len(i), np.int64), sa[i], MO, MH, ML) - KOST
            LS[key] = (L, S, ok)
        return LS[key]
    zB = []
    for i_, j_, l_ in itertools.combinations(range(len(TB)), 3):
        s0, s1, x = TB[i_], TB[j_], TB[l_]; lang = (tsr(s1) - tsr(s0)) / 82800.0; k0, k1 = kcol(s0), kcol(s1)
        r = np.where((k0 >= a) & (k1 > k0), MC[np.maximum(k1 - 1, 0)] - MO[np.maximum(k0, 0)], np.nan)
        for st in (0.0, 0.5):
            L, S, ok = ls(s1, x, st)
            for k in (0.5, 1.0, 1.5):
                sel = ok & np.isfinite(r) & (np.abs(r) > k * atrv * np.sqrt(lang))
                if sel.sum() < 20: continue
                for rich, sg in (("mit", 1), ("gegen", -1)):
                    net = np.where(sg * r[sel] > 0, L[sel], S[sel]); B_ = bewertung(net, blk_id[sel], L[sel], S[sel])
                    tr = np.zeros(nT); tr[np.flatnonzero(sel)] = net * 2 * 3
                    zB.append(dict(Signal=f"{nm_(s0)}-{nm_(s1)}", Handel=f"{nm_(s1)}-{nm_(x)}", Richtung=rich, k=k, Stop=st, **B_, je_Jahr=round(len(net) / 2.0, 1),
                                   usd_3mnq=round(net.sum() * 6), korr_F5=round(np.corrcoef(tr, F5.values)[0, 1], 2),
                                   sharpe=round(tr.mean() / tr.std() * np.sqrt(252), 2) if tr.std() > 0 else np.nan))
    B = pd.DataFrame(zB); B.to_csv("nacht/r668_mnq_B.csv", index=False)
    print(f"\nMNQ B Fenster->Fenster: {len(B)} Varianten, robust {B.robust.sum()} ({100 * B.robust.mean():.1f} %), Muenze {100 * B.muenze.mean():.1f} %")
    for dim in ("Richtung", "k", "Stop"):
        G = B.groupby(dim).agg(rob=("robust", "mean"), pf=("PF", "median")); print(f"  je {dim}: " + " | ".join(f"{i}: {100 * r.rob:.1f} % (PF {r.pf:.2f})" for i, r in G.iterrows()))
    print("  Robust-Anteil je Handelsfenster (%):", (100 * B.groupby("Handel").robust.mean()).round(0).sort_values(ascending=False).head(15).to_dict())
    print("  Robust-Anteil je Signalfenster (%):", (100 * B.groupby("Signal").robust.mean()).round(0).sort_values(ascending=False).head(15).to_dict())
    r_, c_ = B.robust.mean(), B.muenze.mean(); print(f"\nFAMILIE MNQ B: robust {100 * r_:.1f} % vs. Muenze {100 * c_:.1f} % -> {'TRAEGT' if r_ >= max(2 * c_, 0.05) else 'traegt nicht'}")
    kand = B[B.robust & (B.korr_F5.abs() < 0.3) & (B.je_Jahr >= 10)].sort_values("min_bl_pf", ascending=False)
    kand.to_csv("nacht/r668_mnq_kandidaten.csv", index=False); print(f"\nNEUE-BAUSTEIN-Kandidaten MNQ (vor Familienurteil): {len(kand)}"); print(kand.head(25).to_string(index=False))
    print("\nZum Vergleich die staerksten robusten insgesamt (auch korreliert mit F5):"); print(B[B.robust].sort_values("sharpe", ascending=False).head(15).to_string(index=False))
