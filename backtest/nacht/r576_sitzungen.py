# r576: NUR zu Sitzungs-Eroeffnungen handeln (Nutzer 25.11.: "ny open, asia open, london open etc ... und co", "wo am meisten volumen ist").
# Teil A (beschreibend): Volumenprofil ueber den CME-Tag (18:00-17:00 NY) je 5-Min-Fenster, Anteil am Tagesvolumen, getrennt NQ 2010-18 / MNQ 2019-22 / MNQ 2023-26.
# Teil B (VORAB FESTGELEGT, 16-Jahre-Protokoll wie r571-r574, gepruefte Maschine ict_lib.sim, Tagesgrenze = CME-Handelstag ab 18:00 NY statt Mitternacht):
#   Eroeffnungen (in ihrer eigenen Ortszeit, Sommerzeit korrekt): CME-Start 18:00 NY | Tokio 09:00 JST | Hongkong 09:30 HKT | Frankfurt (Eurex) 08:00 MEZ |
#   London 08:00 | US-Daten 08:30 NY | NY-Kassa 09:30 | NY 10:00 | London-Schluss 16:00 London | NY 14:00.
#   sATR = Mittel der Spanne der ersten 60 Min nach dieser Eroeffnung ueber die 14 Vortage (nur Vergangenheit).
#   F1 ORB-N folgen (N 5/15/30 Min): erster 1-Min-Schluss ausserhalb der Spanne in den 120 Min danach, Stop Gegenseite bzw. Mitte, Ausstieg nach 60 / 240 Min ab Eroeffnung
#      oder 2R (max 240 Min).                                                                                               -> 3 x 2 x 3 = 18
#   F2 ORB-N Fehlausbruch: Schluss ausserhalb, danach erster Schluss zurueck in der Spanne -> Gegenrichtung, Stop am Extrem seit dem Ausbruch, 3 Ausstiege -> 9
#   F3 Eroeffnungsimpuls: um Eroeffnung + N Bewegung > 0,2 sATR -> folgen, Stop 0,5 sATR, 3 Ausstiege                            -> 9
#   F4 Vorlauf faden: Bewegung der 240 Min vor der Eroeffnung > 0,5 sATR -> zur Eroeffnung dagegen, Stop 0,5 sATR, 3 Ausstiege    -> 3
#   F5 Vorspanne-Ausbruch: Spanne der 240 Min davor, erster Schluss ausserhalb in den 120 Min ab Eroeffnung -> folgen,
#      Stop 0,5 x Vorspanne (0,25..1 sATR), 3 Ausstiege                                                                         -> 3
#   = 42 Varianten je Eroeffnung, 420 gesamt. Einstieg Markt zur naechsten Minute nach dem Signal; Ausstieg spaetestens 15:55 NY.
#   Kosten: 1,74 Pkt (MNQ: 2,48 $ + 2 Ticks); ausserhalb 09:30-16:00 NY ein Tick mehr (1,99 Pkt). NQ 2010-18 Kosten/R-Grenzen kursproportional (Rohkurs / 20.000).
#   bestanden = PF >= 1,10 in allen drei Zeitraeumen (NQ 2010-18, MNQ 2019-22, MNQ 2023-26) und N >= 100 je Zeitraum. "gegen" = Zufallskontrolle.
# Teil C: Wenn etwas besteht -> Buendel der Bestandenen (je Eroeffnung die beste nach schwaechstem Zeitraum) durch den MFFU-Builder-Simulator (r575).
import sys, time, warnings, itertools; sys.path.insert(0, "nacht"); warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
import ict_lib as I
pf = lambda v: v[v > 0].sum() / max(-v[v < 0].sum(), 1e-9)
SITZ = [("CME-Start 18:00 NY", "MI", 1080, True), ("Tokio 09:00 JST", "MIU", 0, True), ("Hongkong 09:30 HKT", "MIU", 90, True),
        ("Frankfurt 08:00 MEZ", "MIL", 420, True), ("London 08:00", "MIL", 480, True), ("US-Daten 08:30 NY", "MI", 510, True),
        ("NY-Kassa 09:30", "MI", 570, False), ("NY 10:00", "MI", 600, False), ("London-Schluss 16:00 London", "MIL", 960, False), ("NY 14:00", "MI", 840, False)]
ENDE_MAX = (955 - 1080) % 1440          # 15:55 NY in Minuten seit 18:00

def laden(pfad):
    D = I.lade_daten(pfad); R = pd.read_parquet(pfad, columns=["t", "v", "c"]); D["V"] = R.v.to_numpy(np.float64); D["CROH"] = R.c.to_numpy(np.float64)
    D["U"] = (R.t.to_numpy(np.int64) // 60); D["MIU"] = D["U"] % 1440
    D["MS"] = (D["MI"] - 1080) % 1440; D["TS"] = D["TAG"] + (D["MI"] >= 1080).astype(np.int64)
    return D

def volumenprofil(D, jahre):
    m = (D["JAHR"] >= jahre[0]) & (D["JAHR"] <= jahre[1]) & (D["MS"] < 1380)
    df = pd.DataFrame({"ts": D["TS"][m], "slot": D["MS"][m] // 5 * 5, "v": D["V"][m], "r": (D["H"] - D["L"])[m]})
    tot = df.groupby("ts").v.transform("sum"); df = df[tot > 0]; df["anteil"] = df.v / tot[tot > 0]
    g = df.groupby(["ts", "slot"]).agg(anteil=("anteil", "sum"), r=("r", "sum")).groupby("slot").mean()
    g["NY-Zeit"] = [f"{((s + 1080) % 1440) // 60:02d}:{((s + 1080) % 1440) % 60:02d}" for s in g.index]
    return g

def oeffnungen(D, clock, minute):
    """je CME-Tag: (Index der Eroeffnungs-Minute, absolute UTC-Minute der Eroeffnung)."""
    C_ = D[clock]; U = D["U"]; TS = D["TS"]; res = {}
    kand = np.flatnonzero((C_ >= minute) & (C_ <= minute + 3))          # inkl. Sonntagabend (gehoert zum Montag)
    for i in kand:
        t = int(TS[i])
        if t in res: continue
        res[t] = (int(i), int(U[i] - (C_[i] - minute)))
    return res

def setups_sitzung(D, op):
    O, H, L, C, U, MS = D["O"], D["H"], D["L"], D["C"], D["U"], D["MS"]
    tage = sorted(op); rng60 = []
    for t in tage:
        i, u0 = op[t]; a, b = np.searchsorted(U, [u0, u0 + 60]); rng60.append(H[a:b].max() - L[a:b].min() if b > a else np.nan)
    satr = pd.Series(rng60).rolling(14, min_periods=10).mean().shift(1).to_numpy()
    S = {}
    def add(name, P, d, stop, ende, rr):
        if P >= len(O) or MS[P] >= ende: return
        S.setdefault(name, []).append((P, d, stop, ende, rr))
    for k, t in enumerate(tage):
        i, u0 = op[t]; sa = satr[k]
        if not np.isfinite(sa) or sa <= 0: continue
        ms0 = MS[i] - (U[i] - u0)
        exits = (("60m", min(ms0 + 60, ENDE_MAX), 0.0), ("240m", min(ms0 + 240, ENDE_MAX), 0.0), ("2R", min(ms0 + 240, ENDE_MAX), 2.0))
        for N in (5, 15, 30):
            a, b = np.searchsorted(U, [u0, u0 + N]); c1 = np.searchsorted(U, u0 + N + 120)
            if b - a < max(2, N // 3): continue
            rh, rl = H[a:b].max(), L[a:b].min()
            # F1 / F2
            raus = 0; ext = np.nan
            for j in range(b, c1):
                if raus == 0:
                    if C[j] > rh or C[j] < rl:
                        raus = 1 if C[j] > rh else -1; ext = H[j] if raus == 1 else L[j]
                        for sm, sp in (("Gegenseite", rl if raus == 1 else rh), ("Mitte", (rh + rl) / 2)):
                            for en, ende, rr in exits: add(f"F1 ORB{N} folgen Stop {sm} {en}", j + 1, raus, sp, ende, rr)
                else:
                    ext = max(ext, H[j]) if raus == 1 else min(ext, L[j])
                    if rl < C[j] < rh:
                        for en, ende, rr in exits: add(f"F2 ORB{N} Fehlausbruch {en}", j + 1, -raus, ext, ende, rr)
                        break
            # F3
            mv = C[b - 1] - O[a]
            if abs(mv) > 0.2 * sa:
                d = int(np.sign(mv))
                for en, ende, rr in exits: add(f"F3 Impuls {N}m {en}", b, d, C[b - 1] - d * 0.5 * sa, ende, rr)
        # F4 / F5 (240 Min davor)
        p0, p1 = np.searchsorted(U, [u0 - 240, u0])
        if p1 - p0 >= 60:
            mv = C[p1 - 1] - C[p0]
            if abs(mv) > 0.5 * sa:
                d = -int(np.sign(mv))
                for en, ende, rr in exits: add(f"F4 Vorlauf faden {en}", i, d, C[i - 1] - d * 0.5 * sa, ende, rr)
            vh, vl = H[p0:p1].max(), L[p0:p1].min(); sd = np.clip(0.5 * (vh - vl), 0.25 * sa, 1.0 * sa); c1 = np.searchsorted(U, u0 + 120)
            for j in range(i, c1):
                if C[j] > vh or C[j] < vl:
                    d = 1 if C[j] > vh else -1
                    for en, ende, rr in exits: add(f"F5 Vorspanne-Ausbruch {en}", j + 1, d, C[j] - d * sd, ende, rr)
                    break
    return {k: np.array(v, dtype=float) for k, v in S.items()}

def lauf(D, X, jahre, skal, nacht, mit_trades=False):
    """X: Array (P, d, stop, ende, rr). Rueckgabe {0: mit, 1: gegen} Ergebnisse in Punkten (auf 20.000 normiert bei skal) + optional Trades (TS, R, Req)."""
    J = D["JAHR"]; kurs = pd.Series(D["CROH"]).groupby(J).median(); res = {0: [], 1: []}; tr = []
    X = X[np.argsort(X[:, 0], kind="stable")]; P = X[:, 0].astype(np.int64); kb = 1.74 + (0.25 if nacht else 0.0)
    for y in range(jahre[0], jahre[1] + 1):
        my = J[P] == y
        if my.sum() == 0: continue
        f = kurs[y] / 20000.0 if skal else 1.0
        for ende in np.unique(X[my, 3]):
            m = my & (X[:, 3] == ende); Pm = P[m]; d = X[m, 1].astype(np.int64); st = X[m, 2]; rr = X[m, 4]
            out, fi, ex = I.sim(Pm, d, np.ones(m.sum(), np.int64), np.zeros(m.sum()), st, rr, Pm + 1, D["O"], D["H"], D["L"], D["C"], D["MS"], D["TS"],
                                kb * f, int(ende), 4.0 * f, 150.0 * f)
            for v in (0, 1):
                ok = (fi >= 0) & ~np.isnan(out[:, v]); res[v].append(out[ok, v] / f)
                if mit_trades and v == 0:
                    Rp = np.abs(D["O"][fi[ok]] - st[ok]); tr.append(pd.DataFrame({"tag": D["TS"][fi[ok]], "mi": D["MS"][fi[ok]], "R": out[ok, 0] / Rp, "Req": Rp / f}))
    r = {v: np.concatenate(res[v]) if res[v] else np.array([]) for v in (0, 1)}
    if mit_trades: r["trades"] = pd.concat(tr) if tr else pd.DataFrame(columns=["tag", "mi", "R", "Req"])
    return r

ZR = (("NQ 2010-18", "nq", (2010, 2018), True), ("MNQ 2019-22", "mnq", (2019, 2022), False), ("MNQ 2023-26", "mnq", (2023, 2026), False))
if __name__ == "__main__":
    t0 = time.time(); DS = {"nq": laden("daten/nq_1m_db.parquet"), "mnq": laden("daten/mnq_1m_db.parquet")}
    pd.set_option("display.width", 250); pd.set_option("display.max_rows", 500)
    # ---- Teil A
    VP = {}
    for zr, key, jahre, _ in ZR: VP[zr] = volumenprofil(DS[key], jahre)
    A = pd.DataFrame({"NY-Zeit": VP["MNQ 2023-26"]["NY-Zeit"]})
    for zr in VP: A[f"Vol-Anteil % {zr}"] = (100 * VP[zr].anteil).round(2)
    A["Bewegung MNQ 23-26 (Summe 1-Min-Spannen, Pkt)"] = VP["MNQ 2023-26"].r.round(1); A.to_csv("nacht/r576_volumenprofil.csv")
    print("TEIL A - Volumenprofil (Anteil am Tagesvolumen je 5-Min-Fenster), Top 15 nach MNQ 2023-26:")
    print(A.sort_values("Vol-Anteil % MNQ 2023-26", ascending=False).head(15).to_string(index=False))
    print("\nAnteil am Tagesvolumen in den ersten 30 Min nach jeder Eroeffnung (MNQ 2023-26 / NQ 2010-18):")
    TOT = {key: pd.Series(DS[key]["V"]).groupby(DS[key]["TS"]).sum() for key in DS}
    for nm, clock, minute, nacht in SITZ:
        zz = []
        for zr, key, jahre, _ in (ZR[2], ZR[0]):
            D = DS[key]; op = oeffnungen(D, clock, minute); vs = []; tot = TOT[key]
            for t, (i, u0) in op.items():
                if not (jahre[0] <= D["JAHR"][i] <= jahre[1]) or tot.get(t, 0) <= 0: continue
                a, b = np.searchsorted(D["U"], [u0, u0 + 30]); vs.append(D["V"][a:b].sum() / tot[t])
            zz.append(f"{100 * np.mean(vs):5.1f} %")
        print(f"  {nm:30s} {zz[0]} / {zz[1]}")
    print(f"({time.time() - t0:.0f}s)", flush=True)
    # ---- Teil B
    SU = {}
    for key in ("nq", "mnq"):
        for nm, clock, minute, nacht in SITZ: SU[(key, nm)] = setups_sitzung(DS[key], oeffnungen(DS[key], clock, minute))
    print(f"Setups fertig ({time.time() - t0:.0f}s)", flush=True)
    zeilen = []
    for nm, clock, minute, nacht in SITZ:
        varianten = sorted(set(SU[("nq", nm)]) | set(SU[("mnq", nm)]))
        for va in varianten:
            z = {"Eroeffnung": nm, "Variante": va}
            for zr, key, jahre, skal in ZR:
                X = SU[(key, nm)].get(va)
                r = lauf(DS[key], X, jahre, skal, nacht) if X is not None and len(X) else {0: np.array([]), 1: np.array([])}
                for v, vn in ((0, "mit"), (1, "gegen")): z[f"{vn} PF {zr}"] = round(pf(r[v]), 2) if len(r[v]) else np.nan; z[f"{vn} N {zr}"] = len(r[v])
            zeilen.append(z)
    R = pd.DataFrame(zeilen); R.to_csv("nacht/r576_sitzungen.csv", index=False)
    print(f"\nTEIL B - {len(R)} Varianten ({time.time() - t0:.0f}s)")
    for vn in ("mit", "gegen"):
        pfc = [f"{vn} PF {zr}" for zr, *_ in ZR]; nc = [f"{vn} N {zr}" for zr, *_ in ZR]
        ok = (R[pfc] >= 1.10).all(axis=1) & (R[nc] >= 100).all(axis=1); R[f"{vn} bestanden"] = ok
        print(f"\n{vn}: BESTANDEN {ok.sum()} von {len(R)}")
        if ok.sum(): print(R.loc[ok, ["Eroeffnung", "Variante"] + pfc + nc].to_string(index=False))
        X = R[(R[nc] >= 100).all(axis=1)].assign(minPF=lambda d: d[pfc].min(axis=1)).sort_values("minPF", ascending=False)
        print(f"  beste 15 ({vn}):"); print(X[["Eroeffnung", "Variante"] + pfc + ["minPF"]].head(15).to_string(index=False))
        M = R.groupby("Eroeffnung", sort=False)[pfc].median().round(2); print(f"  Median-PF je Eroeffnung ({vn}):"); print(M.to_string())
    R.to_csv("nacht/r576_sitzungen.csv", index=False)
