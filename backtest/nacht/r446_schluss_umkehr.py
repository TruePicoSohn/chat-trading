# Runde 446: PRUEFUNG "SCHLUSS-UMKEHR" (Fund r445: Gamma-Effekt umgekehrt - kurz vor Schluss GEGEN die Tagesbewegung, bis 15:59 halten).
#   Daten: echte MNQ 1 Min 2021-09..2026-09 (Databento, Kassa 09:30-16:00) + unabhaengig NAS100-Ersatzreihe 2016-2021 (MNQD, gleiche Kosten in Punkten).
#   Raster: Bezug (09:30-Eroeffnung | Vortagesschluss) x Einstieg (15:00/15:15/15:30/15:40/15:45/15:50) x Mindestbewegung (0/0,25/0,5/0,75/1 %%) x Richtung (gegen | mit = Kontrolle).
#   Einstieg Markt Eroeffnung der Einstiegsminute +1 Tick, Ausstieg Schluss 15:59-Kerze -1 Tick, 0,5 Pkt Gebuehr. 1 MNQ = 2 $/Pkt.
#   Nutzer-Standard: Lernen 2/3 / Test 1/3; IS-Permutation (1-Min-Renditen je Tag gemischt) p < 0,01 (bestes aus Raster); Walk-Forward 3 Monate Training, monatlich + WF-Permutation p < 0,05.
import numpy as np, pandas as pd, itertools, os, multiprocessing as mp
TK = 0.25; EIN = (900, 915, 930, 940, 945, 950); MIND = (0.0, 0.0025, 0.005, 0.0075, 0.01)
def pf(v): v = np.asarray(v); return v[v > 0].sum() / max(-v[v <= 0].sum(), 1e-9) if len(v) else 0.0
def lade(f):
    x = pd.read_parquet(f, columns=["t", "o", "c"]); ny = pd.to_datetime(x.t, unit="s", utc=True).dt.tz_convert("America/New_York")
    x["d"] = ny.dt.date.astype(str); x["m"] = ny.dt.hour * 60 + ny.dt.minute; x = x[(x.m >= 570) & (x.m < 960)]
    Op = x.pivot_table(index="d", columns="m", values="o", aggfunc="first").reindex(columns=range(570, 960)); Cp = x.pivot_table(index="d", columns="m", values="c", aggfunc="last").reindex(columns=range(570, 960))
    ok = Op.notna().sum(axis=1) >= 370; Op = Op[ok]; Cp = Cp[ok]
    Cp = Cp.ffill(axis=1); Op = Op.fillna(Cp.shift(1, axis=1)).bfill(axis=1); Cp = Cp.bfill(axis=1)
    return Op.index.to_numpy(), Op.to_numpy(), Cp.to_numpy()
def mischen(O, C, rng):
    # je Tag: Eroeffnungsluecken (O - C_vorher) und Kerzenkoerper (C - O) getrennt zufaellig umsortieren, Pfad ab Tageseroeffnung neu aufbauen
    O2 = O.copy(); C2 = C.copy()
    for i in range(len(O)):
        gap = O[i, 1:] - C[i, :-1]; body = C[i] - O[i]; p = rng.permutation(len(body)); q = rng.permutation(len(gap))
        body = body[p]; gap = gap[q]; o = O[i, 0]
        for j in range(len(body)):
            if j: o = C2[i, j - 1] + gap[j - 1]
            O2[i, j] = o; C2[i, j] = o + body[j]
    return O2, C2
def raster(D, O, C):
    vor = np.r_[np.nan, C[:-1, -1]]; out = {}
    for ref, ein, mind, mod in itertools.product(("09:30", "Vortag"), EIN, MIND, ("gegen", "mit")):
        j = ein - 570; r0 = O[:, 0] if ref == "09:30" else vor; ret = C[:, j - 1] / r0 - 1
        ok = np.isfinite(ret) & (np.abs(ret) > max(mind, 1e-12)); d = np.sign(ret) * (-1 if mod == "gegen" else 1)
        v = (((C[:, -1] - d * TK) - (O[:, j] + d * TK)) * d - 0.5) * 2.0; out[(ref, ein, mind, mod)] = np.where(ok, v, np.nan)
    return out
def best_lernen(R, sel, nur_gegen=True):
    b = None
    for k, v in R.items():
        if nur_gegen and k[3] != "gegen": continue
        x = v[sel]; x = x[np.isfinite(x)]
        if len(x) < 30: continue
        p = pf(x)
        if b is None or p > b[0]: b = (p, k)
    return b
def wf(D, R):
    mon = np.array([d[:7] for d in D]); um = sorted(set(mon)); vs = []; wahl = []
    for i in range(3, len(um)):
        tr = np.isin(mon, um[i - 3:i]); te = mon == um[i]; b = None
        for k, v in R.items():
            if k[3] != "gegen": continue
            x = v[tr]; x = x[np.isfinite(x)]
            if len(x) < 15: continue
            p = pf(x)
            if b is None or p > b[0]: b = (p, k)
        if b: x = R[b[1]][te]; vs.append(x[np.isfinite(x)]); wahl.append(b[1])
    return np.concatenate(vs), wahl
G = {}
def perm_job(s):
    rng = np.random.default_rng(5000 + s); O2, C2 = mischen(G["O"], G["C"], rng); R = raster(G["D"], O2, C2)
    b = best_lernen(R, G["lern"]); v, _ = wf(G["D"], R); return [b[0] if b else 0.0, pf(v)]
if __name__ == "__main__":
    pd.set_option("display.width", 250)
    for name, f in (("MNQ echt 2021-09..2026-09", "daten/hist/m1_MNQ.parquet"), ("NAS100-Ersatz 2016..2021 (unabhaengig)", "daten/hist/m1_MNQD.parquet")):
        D, O, C = lade(f); R = raster(D, O, C); n = len(D); lern = np.arange(n) < int(n * 2 / 3)
        print(f"\n##### {name}: {n} Tage {D[0]} .. {D[-1]} | Lernen bis {D[int(n * 2 / 3) - 1]} #####", flush=True)
        rows = []
        for k, v in R.items():
            a = v[lern]; a = a[np.isfinite(a)]; b = v[~lern]; b = b[np.isfinite(b)]; alle = v[np.isfinite(v)]
            rows.append((*k, len(alle), (alle > 0).mean(), pf(a), pf(b), pf(alle), alle.mean()))
        T = pd.DataFrame(rows, columns=["Bezug", "Einstieg", "Mindest", "Richt", "Trades", "WR", "PF_Lernen", "PF_Test", "PF_ges", "USD_je_Trade"])
        print(T.groupby(["Richt", "Bezug"])[["PF_Lernen", "PF_Test", "PF_ges"]].median().round(3).to_string())
        print("  'gegen', Bezug 09:30, je Einstieg (Median ueber Mindestbewegung): " + ", ".join(f"{e // 60}:{e % 60:02d} {g.PF_ges.median():.2f}" for e, g in T[(T.Richt == 'gegen') & (T.Bezug == '09:30')].groupby("Einstieg")), flush=True)
        T.to_csv(f"nacht/r446_{'mnq' if 'MNQ' in name else 'nas'}.csv", index=False)
        b = best_lernen(R, lern); x = R[b[1]][~lern]; x = x[np.isfinite(x)]
        print(f"  Bestes aus {sum(1 for k in R if k[3] == 'gegen')} 'gegen'-Varianten im Lernteil: PF {b[0]:.3f} {b[1]} -> Test PF {pf(x):.3f} ({len(x)} Trades, {x.mean():+.1f} $/Trade)", flush=True)
        vw, wahl = wf(D, R); print(f"  Walk-Forward (3 Monate Training, monatlich): {len(vw)} Trades, PF {pf(vw):.3f}, WR {(vw > 0).mean():.0%}, {vw.mean():+.1f} $/Trade, {vw.sum():+.0f} $ gesamt", flush=True)
        jahr = np.array([d[:4] for d in D]); print("  Kernregel (09:30, 15:45, Mindest 0,5 %, gegen) je Jahr: " + ", ".join(f"{j}: PF {pf(R[('09:30', 945, 0.005, 'gegen')][(jahr == j) & np.isfinite(R[('09:30', 945, 0.005, 'gegen')])]):.2f} ({np.sum((jahr == j) & np.isfinite(R[('09:30', 945, 0.005, 'gegen')]))})" for j in sorted(set(jahr))), flush=True)
        G.update(D=D, O=O, C=C, lern=lern); ordner = f"nacht/r446_perm_{'mnq' if 'MNQ' in name else 'nas'}"; os.makedirs(ordner, exist_ok=True)
        offen = [k for k in range(100) if not os.path.exists(f"{ordner}/{k}.npy")]
        with mp.Pool(3) as pool:
            for k, r in zip(offen, pool.imap(perm_job, offen)): np.save(f"{ordner}/{k}.npy", np.array(r))
        PP = np.array([np.load(f"{ordner}/{k}.npy") for k in range(100)])
        print(f"  IS-Permutation: echt {b[0]:.3f} vs Zufall Median {np.median(PP[:, 0]):.3f} / 95 % {np.quantile(PP[:, 0], 0.95):.3f} -> p = {(np.sum(PP[:, 0] >= b[0]) + 1) / 101:.3f}"
              f" | WF-Permutation: echt {pf(vw):.3f} vs Zufall Median {np.median(PP[:, 1]):.3f} / 95 % {np.quantile(PP[:, 1], 0.95):.3f} -> p = {(np.sum(PP[:, 1] >= pf(vw)) + 1) / 101:.3f}", flush=True)
