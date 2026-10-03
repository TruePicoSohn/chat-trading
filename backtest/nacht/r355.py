# Runde 355: KEY-LEVEL-FILTER (Nutzer): nur Trades an VAH/VAL/POC (Vortag), PDH/PDL, pwVAH/pwVAL/pwPOC (Vorwoche), Sitzungs-VWAP, Wochen-VWAP.
# Regeln: Absorption (volles Setup / jede Kerze) x Einstieg E2/E3 x Stop 3/8/16 x CRV 1-4 und 19 Indikator-Scalps x 5 Klammern, auf Min 1/2/5, Tick 500/1000/2000, Range 8, Renko 8/16.
# Alle Sitzungen, echte MNQ-Ticks 01-09/2026, MNQ-Kosten. Kontrolle: Absorption "jede Kerze", Indikatoren Muenze. Je Trade: naechstes Level und Abstand (<=1,5 Pkt / <=4 Pkt / weiter). Tick-Preise werden je Tag
# per Minuten-Abgleich auf die 1m-Reihe (Level-Basis) umgerechnet (Kontrakt-Versatz).
import sys, glob, os, time; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
src = open("nacht/r349.py").read(); exec(src.split("from footprint import kerzen_ci")[0])
from footprint import kerzen_ci, kerzen_t, kerzen
T, KOM = 0.25, 1.24
s353 = open("nacht/r353.py").read(); exec("def signale(" + s353.split("def signale(")[1].split("SITZ = {")[0])
exec("@numba.njit\ndef tick_tag(" + open("nacht/r344b.py").read().split("@numba.njit\ndef tick_tag(")[1].split("tsec = d.t.to_numpy()")[0])
LV = pd.read_parquet("nacht/levels_mnq.parquet").set_index("t"); LVN = ["VAH", "VAL", "POC", "PDH", "PDL", "pwVAH", "pwVAL", "pwPOC", "VWAP Sitzung", "VWAP Woche"]
SITZ = {"asien": ("trades_asien", 18 * 60, 24 * 60), "london": ("trades_london", 0, 9 * 60 + 14), "nyam": ("trades", 9 * 60 + 30, 12 * 60), "nypm": ("trades_nachmittag", 12 * 60, 16 * 60)}
CH = [("Min", 1), ("Min", 2), ("Min", 5), ("Tick", 500), ("Tick", 1000), ("Tick", 2000), ("Range", 8), ("Renko", 8), ("Renko", 16)]
KL = ((8, 8), (12, 12), (20, 20), (12, 20), (20, 12)); SETS2 = [(), ("Farbe", "Delta-Divergenz", "POC", "Docht-Delta", "Bestaetigung")]
REG = [("Absorption " + ("voll" if not o else "jede Kerze"), a, st, rr) for o in SETS2 for a in (1, 2) for st in (3, 8, 16) for rr in (1.0, 2.0, 3.0, 4.0)]
sn = sys.argv[1]; ordner, m0, m1 = SITZ[sn]
FILES = sorted(glob.glob(f"daten/ticks_MNQ/{ordner}/*.parquet")); TG = [os.path.basename(f)[:10] for f in FILES]
sel = [i for i, t in enumerate(TG) if t >= "2026-01-01"]; FILES = [FILES[i] for i in sel]; TG = [TG[i] for i in sel]
if os.environ.get("TEST"): FILES, TG = FILES[40:42], TG[40:42]
NL = int(len(TG) * 2 / 3); NH = int(np.ceil((m1 - m0) / 60)); NI = None; ACC = None; rng = np.random.default_rng(355); t0 = time.time(); ntage = 0
def lvlcat(tsig, preis_1m):
    mm = (tsig // 60000) * 60; L_ = LV.reindex(mm)[LVN].to_numpy(); dist = np.abs(L_ - preis_1m[:, None]); dist = np.where(np.isnan(dist), 1e9, dist)
    j = dist.argmin(1); dm = dist[np.arange(len(j)), j]; return np.where(dm <= 1.5, j * 2, np.where(dm <= 4.0, j * 2 + 1, 20))
for ti, (tg, f) in enumerate(zip(TG, FILES)):
    ts0 = int(pd.Timestamp(f"{tg} 00:00", tz="America/New_York").tz_convert("UTC").value // 1_000_000) + m0 * 60000; ts1 = ts0 + (m1 - m0) * 60000
    x = pd.read_parquet(f, columns=["price", "size", "side", "t"]); x = x[(x.t >= ts0) & (x.t < ts1)].reset_index(drop=True)
    if len(x) < 2000: continue
    tsx, pxx = x.t.to_numpy(np.int64), x.price.to_numpy(float)
    mc = pd.Series(pxx).groupby(tsx // 60000 * 60).last(); c1 = LV.c.reindex(mc.index.to_numpy() - 0)   # 1m-Kerze t: letzter Tick der Minute vs. Schluss der Kerze t
    off = np.nanmedian(mc.to_numpy() - c1.to_numpy())
    if not np.isfinite(off): continue
    ntage += 1
    for ci_i, (typ, n) in enumerate(CH):
        if typ == "Min": K_, ts, px = kerzen(x, n, ts0)
        elif typ == "Tick": K_, ts, px = kerzen_t(x, n)
        else: K_, ts, px = kerzen_ci(x, ci_range(pxx, n) if typ == "Range" else ci_renko(pxx, n))
        if typ != "Min" and "start" not in K_: K_["start"] = K_["ende"]
        IND = signale(K_)
        if NI is None: NI = list(IND); NAM = [f"{r[0]} | {'E2' if r[1] == 1 else 'E3'} Stop {r[2]} CRV {r[3]:.0f}" for r in REG] + [f"{k} | Z{a}/S{b}" for k in NI for a, b in KL]; ACC = np.zeros((len(CH), len(NAM), 2, 2, NH, 21, 2, 5))
        ri = 0
        for o in SETS2:
            sigs = [(k, d) for k, d in sig_set(K_, o) if k + 1 < len(K_["O"])]
            for art in (1, 2):
                for st in (3, 8, 16):
                    a_ = auftr(K_, sigs, art, st) if sigs else None
                    for rr in (1.0, 2.0, 3.0, 4.0):
                        for c_ in (0,):                          # Kontrolle fuer Absorption = "jede Kerze" (Muenze nur bei Indikatoren)
                            if a_ is None: continue
                            dr = a_[1]
                            r_, tsig, rix = handel2(ts, px, a_[0], dr, art, a_[2], a_[3], rr, a_[4], ts1 - 10 * 60000)
                            if not len(r_): continue
                            j = np.maximum(np.searchsorted(tsx, tsig) - 1, 0); lc = lvlcat(tsig, pxx[j] - off); dd = dr[rix]
                            hi = np.minimum((tsig - ts0) // 3600000, NH - 1); di = (dd == -1).astype(np.int64); vm = r_ - 1.24
                            for col, val in enumerate((np.ones_like(vm), vm, np.maximum(vm, 0), np.maximum(-vm, 0), (vm > 0).astype(float))):
                                np.add.at(ACC[ci_i, ri, c_, :, :, :, 0 if ti < NL else 1, col], (di, hi, lc), val)
                        ri += 1
        okk = K_["ok"] & (K_["ende"] < ts1 - 10 * 60000); te = K_["ende"]
        for k in NI:
            w = np.flatnonzero((IND[k] != 0) & okk)
            for b, (tp, sl) in enumerate(KL):
                for c_ in (0, 1):
                    if not len(w): continue
                    dr = (IND[k][w] if c_ == 0 else rng.choice(np.array([-1, 1]), len(w))).astype(np.int64)
                    tt_, p = tick_tag(tsx, pxx, te[w], dr, float(tp), float(sl), 31 * 60000, T, KOM)
                    if not len(p): continue
                    j = np.maximum(np.searchsorted(tsx, tt_) - 1, 0); lc = lvlcat(tt_, pxx[j] - off)          # Richtung hier nicht aufgeteilt (Index 0)
                    hi = np.minimum((tt_ - ts0) // 3600000, NH - 1)
                    for col, val in enumerate((np.ones_like(p), p, np.maximum(p, 0), np.maximum(-p, 0), (p > 0).astype(float))):
                        np.add.at(ACC[ci_i, ri, c_, :, :, :, 0 if ti < NL else 1, col], (np.zeros(len(p), np.int64), hi, lc), val)
                ri += 1
    if ti % 10 == 0: print(sn, tg, f"{time.time() - t0:.0f}s", flush=True)
np.savez_compressed(f"nacht/r355_acc_{sn}.npz" if not os.environ.get("TEST") else f"/tmp/claude-0/r355_test_{sn}.npz", ACC=ACC, namen=np.array(NAM), charts=np.array([f"{a} {b}" for a, b in CH]),
                    lv=np.array(LVN), ntage=ntage, NL=NL, m0=m0, NH=NH, tage=np.array(TG))
print("fertig", sn, ntage, "Tage", int(ACC[..., 0].sum()), "Trades", flush=True)
