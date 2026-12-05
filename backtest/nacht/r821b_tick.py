# r821b: Tick-Bestaetigung aller Verbund-Bausteine auf 625 echten MNQ-Tick-Tagen (2024-11-25..2026-11-24). Vorab nacht/r821_vorab.json (Commit 269b0ad).
# Gleiche Signale wie im Minutenmodell; Fuellung (Markt / Limit 1 Tick durch / Stop-Einstieg) und Ausstieg (Stop, Ziel, 15:55) Tick fuer Tick. Kosten 1,74 Pkt.
# Aufruf: cd backtest && python3 nacht/r821b_tick.py
import sys, io, json, contextlib, warnings; sys.path.insert(0, "nacht"); warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
G = {"__name__": "modul"}; exec(open("nacht/r589_kombination.py").read().rsplit('if __name__ == "__main__":', 1)[0], G)
g5, g81 = G["g5"], G["g81"]; g78 = g81["g78"]; I = g5["I"]; lies, TICKS, tick_ausstieg = g5["lies"], g5["TICKS"], g5["tick_ausstieg"]
K = {"__name__": "modul"}
with contextlib.redirect_stdout(io.StringIO()):
    exec(open("nacht/r803_ict_kern.py").read().rsplit('if __name__ == "__main__":', 1)[0].replace("@numba.njit(cache=True)", "@numba.njit"), K)
LOG = []
def p(*a): s = " ".join(str(x) for x in a); print(s, flush=True); LOG.append(s)
PFAD = "daten/mnq_1m_db.parquet"; KOST = 1.74; T0, T1 = pd.Timestamp("2024-11-25"), pd.Timestamp("2026-11-25")
R_ = pd.read_parquet(PFAD, columns=["t", "inst", "c", "c_adj"]); TT = R_.t.to_numpy(np.int64); INST = R_.inst.to_numpy(np.int64); ADJ = (R_.c_adj - R_.c).to_numpy()
CACHE = {}
def ticks(j):
    dat = pd.Timestamp(int(TT[j]), unit="s").strftime("%Y-%m-%d"); f = TICKS.get(dat)
    if f is None: return None
    if dat not in CACHE:
        if len(CACHE) > 3: CACHE.clear()
        dd = lies(f); CACHE[dat] = (dd.t.to_numpy(np.int64), dd.price.to_numpy(np.float64), dd.inst.to_numpy(np.int64))
    return CACHE[dat]

def nachspielen(D, j, d, art, ent, sl_adj, rr):
    """Ein Trade auf Ticks. art: 'markt' (Eroeffnung Minute j), 'limit' (ent, erst 1 Tick durch, nur in Minute j..j+1), 'stop' (Einstieg ab ent in Minute j). Rueckgabe Pkt netto oder None."""
    tk = ticks(j)
    if tk is None: return None
    t, px, inst = tk; off = ADJ[j]; a0 = int(TT[j]) * 10**9; k = np.searchsorted(t, a0)
    if k >= len(t) or inst[k] != INST[j]: return None
    MI, TAG = D["MI"], D["TAG"]; e = None
    if art == "markt": e = px[k]
    else:
        lim = ent - off; bis = a0 + (120 if art == "limit" else 60) * 10**9; q = k
        while q < len(t) and t[q] < bis:
            if art == "limit" and ((d == 1 and px[q] <= lim - 0.25) or (d == -1 and px[q] >= lim + 0.25)): e = px[q] if q == k else lim; break
            if art == "stop" and ((d == 1 and px[q] >= lim) or (d == -1 and px[q] <= lim)): e = px[q]; break
            q += 1
        if e is None: return None
        k = q
    sl = sl_adj - off; R = (e - sl) * d
    if R <= 0: return -KOST
    tp = e + d * rr * R if rr > 0 else np.nan
    ende = j
    while ende < len(MI) - 1 and TAG[ende] == TAG[j] and MI[ende] < 955: ende += 1
    x, kk, a = tick_ausstieg(t, px, k, d, sl, tp, int(TT[ende]) * 10**9)
    return None if a == 0 else (x - e) * d - KOST

def isim_trades(D, P, dr, typ, ent, stp, rr, ab):
    """Minutenmodell (ict_lib.sim) -> je gefuelltem Trade (j, d, Limit, Stop absolut, rr, Pkt netto)."""
    o = np.argsort(P, kind="stable"); P, dr, typ, ent, stp, rr, ab = P[o], dr[o], typ[o], ent[o], stp[o], rr[o], ab[o]
    out, fi, ex = I.sim(P, dr, typ, ent, stp, rr, ab, D["O"], D["H"], D["L"], D["C"], D["MI"], D["TAG"], KOST, 955, 4.0, 150.0)
    ok = (fi >= 0) & ~np.isnan(out[:, 0]); return [(int(fi[i]), int(dr[i]), float(ent[i]), float(stp[i]), float(rr[i]), float(out[i, 0])) for i in np.flatnonzero(ok)]

def im_fenster(D, j): d_ = pd.Timestamp(int(TT[j]), unit="s"); return T0 <= d_ < T1
ERG = {}
def auswerten(nm, paare):
    m = np.array([a for a, b in paare]); t_ = np.array([b for a, b in paare]); pf = lambda x: x[x > 0].sum() / max(-x[x < 0].sum(), 1e-9)
    ERG[nm] = dict(n=len(paare), sum_min=m.sum(), sum_tick=t_.sum(), pf_min=pf(m), pf_tick=pf(t_), korr=float(np.corrcoef(m, t_)[0, 1]) if len(m) > 2 else np.nan)
    e = ERG[nm]; ok = e["pf_tick"] >= 1.0 and e["sum_tick"] >= 0.7 * e["sum_min"]; e["ok"] = ok
    p(f"  {nm:50s} n {e['n']:4d} | Minute: PF {e['pf_min']:.2f} Summe {e['sum_min']:+8,.0f} Pkt | Tick: PF {e['pf_tick']:.2f} Summe {e['sum_tick']:+8,.0f} Pkt | Korr {e['korr']:.2f} | {'BESTAETIGT' if ok else 'nicht bestaetigt'}")

auswahl = []                                                                         # r821a: Erweiterung NICHT besser (Pruef-Sharpe 1,81 -> 1,63) -> Endverbund = r819 (4 Bausteine)
p(f"r821b - Tick-Bestaetigung | Bausteine: Kern, V3, MSNR, FVG-10m-MSNR-4h + {auswahl}")
TAGES = {}                                                                          # Baustein -> {TAG: Tick-Pkt}
def merke(nm, D, liste):
    TAGES[nm] = pd.Series([b for (_, b, _) in liste], index=[D["TAG"][j] for (j, _, _) in liste]).groupby(level=0).sum()
# 1) FVG-Bibliothek (Basis + aufgenommene FVG-Namen)
D, LV = g78["laden"](PFAD); assert len(D["O"]) == len(TT); S = g78["setups_alle"](D, LV, 0.1, 12)
for nm in ["A1 FVG 10m Kante Ziel MSNR-4h"] + [a for a in auswahl if a in S]:
    X = S[nm]; tr = isim_trades(D, X[:, 0].astype(np.int64), X[:, 1].astype(np.int64), X[:, 2].astype(np.int64), X[:, 3], X[:, 4], X[:, 5], X[:, 6].astype(np.int64))
    liste = []
    for (j, d, ent, st, rr, pm) in tr:
        if not im_fenster(D, j): continue
        pt = nachspielen(D, j, d, "limit", ent, st, rr)
        if pt is not None: liste.append((j, pt, pm))
    auswerten(nm, [(pm, pt) for (_, pt, pm) in liste]); merke(nm, D, liste)
del S, LV
# 2) MSNR-Tagesdurchbruch (r575/r568, L4, 0,3 ATR, 2R)
_, ev = G["g75"]["ereignisse"](PFAD); E_ = np.array(ev["L4"], dtype=float); ei = E_[:, 0].astype(np.int64); lv = E_[:, 1]; ro = E_[:, 2].astype(np.int64); R = np.clip(0.3 * E_[:, 3], 4, 150)
tr = isim_trades(D, ei, ro, np.zeros(len(ei), np.int64), lv, lv - ro * R, np.full(len(ei), 2.0), ei + 1); liste = []
for (j, d, ent, st, rr, pm) in tr:
    if not im_fenster(D, j): continue
    pt = nachspielen(D, j, d, "limit", ent, st, rr)
    if pt is not None: liste.append((j, pt, pm))
auswerten("MSNR-Durchbruch", [(pm, pt) for (_, pt, pm) in liste]); merke("MSNR", D, liste)
# 3) Kern-Bot V2 (r803-Kandidaten; A Markt zur Eroeffnung, B Stop-Einstieg am Level; Stop absolut, Ziel 2R)
Dk = K["lade"](PFAD); Dk = K["vorbereiten"](Dk); assert len(Dk["O"]) == len(TT); T = K["kand"](Dk, K["BASIS"], False)
dt_ = pd.Timestamp("2000-01-01") + pd.to_timedelta(T.tag, unit="D"); T = T[(dt_ >= T0) & (dt_ < T1)]
liste = []
for r in T.itertuples():
    j = int(r.j_ein); d = int(r.d); O = Dk["O"][j]
    e_min = O if r.bot == "A" else (O if (d == 1 and O > r.kurs) or (d == -1 and O < r.kurs) else r.kurs)
    sl = e_min - d * r.R; pt = nachspielen(D, j, d, "markt" if r.bot == "A" else "stop", r.kurs, sl, 2.0)
    if pt is not None: liste.append((j, pt, r.pkt - KOST))
auswerten("Kern-Bot V2 (A+B, Einzeltrades)", [(pm, pt) for (_, pt, pm) in liste]); merke("Kern", D, liste)
# 4) Pine-Bausteine mit eigener Tick-Ausfuehrung (r585): V3 + ggf. VB 85 / V1 ORB
Dg = g5["laden"](PFAD); DBg = g5["tagesbalken"](Dg); fns = {"V3": lambda X: g5["v3_noise"](Dg, X, (2024, 2026))}
if "VB 85" in auswahl: fns["VB 85"] = lambda X: g5["vb85"](Dg, X, DBg, (2024, 2026))
if "V1 ORB" in auswahl: fns["V1 ORB"] = lambda X: g5["v1_orb"](Dg, X, (2024, 2026), 1.0)
for nm, fn in fns.items():
    Et = fn(g5["Ausfuehrung"](Dg, "tick")); tt = {e["tag"] for e in Et}; Em = [e for e in fn(g5["Ausfuehrung"](Dg, "min")) if e["tag"] in tt]
    a = pd.DataFrame(Em).groupby("tag").pnl_streng.sum(); b = pd.DataFrame(Et).groupby("tag").pnl_streng.sum(); ix = a.index.intersection(b.index)
    auswerten(nm + " (Tagessummen)", list(zip(a[ix].to_numpy(), b[ix].to_numpy()))); TAGES[nm] = b
V = pd.DataFrame(TAGES).fillna(0.0); vs = V.sum(1) * 2.0; pfv = vs[vs > 0].sum() / -vs[vs < 0].sum()
p(f"\nVerbund auf Ticks (je 1 MNQ, Einzeltrades, ohne Tagesregeln des Kern-Bots): {len(V)} Tage | PF (Tage) {pfv:.2f} | {vs.sum() / (len(V) / 21):+,.0f} $/Monat | "
  f"Sharpe {vs.mean() / vs.std() * np.sqrt(252):.2f}")
alle = all(e["ok"] for e in ERG.values())
p(f"\n=============== ERGEBNIS r821b: {sum(e['ok'] for e in ERG.values())} von {len(ERG)} Bausteinen auf Ticks bestaetigt | Verbund PF {pfv:.2f} -> " + ("VERBUND BESTAETIGT" if (alle and pfv >= 1.1) else "NICHT VOLL BESTAETIGT"))
open("nacht/r821b_log.txt", "w").write("\n".join(LOG) + "\n")
