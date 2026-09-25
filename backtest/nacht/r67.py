# Runde 67: (+ ICT-Tagesablauf-Strategien aus r68 und ICT-Filter fuer NY-Einstiege)
# Runde 67: Ausstiege so anpassen, dass Trades sich nicht gegenseitig blockieren, und daraus automatisch die beste Kombination bauen.
# Kandidaten: alle Varianten aus dem Pool (C, r48) + alle robusten "bis Schluss"-Kombis (r62), je in 5 Ausstiegs-Varianten:
#   original | Fensterende (Asien-Einstieg raus 03:00, London-Einstieg raus 08:00) | max. 90 min | max. 180 min | Fensterende + NY raus 12:00
# 1 Trade je Symbol (Broker-Netting). Gierige Auswahl NUR auf 2021-2024: nimm immer den Kandidaten, der die t-Statistik des taeglichen
# Paket-Ergebnisses (150 $ je Trade) am meisten erhoeht. Pruefung auf 2025-09/2026 und im Prop-Konto.
import sys, io, contextlib, pickle, numba, numpy as np, pandas as pd; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
src = open("nacht/r61.py").read(); src = src[:src.index("ROH = {}")]
with contextlib.redirect_stdout(io.StringIO()): exec(src)
import markt, scalp
T25 = pd.Timestamp("2025-01-01", tz="UTC").timestamp()
# ---------------- Kandidaten sammeln
K = []
for (m, nm), g in C.groupby(["m", "name"]):
    K.append((m, "Pool: " + nm, g[["t_ein", "t_aus", "R", "stop"]].reset_index(drop=True)))
for key, g in pickle.load(open("nacht/r62_tr.pkl", "rb")).items():
    K.append((key[0], "r62: " + " | ".join(key[1:]), g[["t_ein", "t_aus", "R", "stop"]].reset_index(drop=True)))
R68 = pickle.load(open("nacht/r68_tr.pkl", "rb")); TAGE = R68["TAGE"]
for key, g in R68["TR"].items(): K.append((key[0], "ICT: " + key[1], g))
print("Kandidaten (Basis):", len(K), flush=True)
TAGID = {}
def tag_von(m, ts):
    if m not in TAGID:
        d_ = markt.lade(m).reset_index(drop=True); TAGID[m] = (d_.t.to_numpy(np.int64), d_.tag.to_numpy())
    t_, g_ = TAGID[m]; return g_[np.clip(np.searchsorted(t_, ts), 0, len(t_) - 1)]
# Richtung + Einstiegspreis (vektorisiert): aus r38-Tabelle, sonst aus Kerzen geschaetzt
LK = pd.DataFrame({"m": B38.m, "t_ein": B38.t_ein.astype(np.int64), "dir_": B38.dir.astype(int), "ein_": B38.ein}).drop_duplicates(["m", "t_ein"])
def richtung(m, g):
    tick, pv = markt.SPEC[m]; t, o, h, l = preise(m)
    te = g.t_ein.to_numpy(np.int64); ta = g.t_aus.to_numpy(np.int64); R = g.R.to_numpy(); st = g.stop.to_numpy()
    i = np.clip(np.searchsorted(t, te), 0, len(t) - 1); j = np.clip(np.searchsorted(t, ta), 0, len(t) - 1)
    best_d = np.ones(len(g), int); best_f = np.full(len(g), np.inf); ein = np.zeros(len(g))
    for d in (1, -1):
        f = o[i] + d * tick; ex = f + d * (R * st + 1.24 / pv)
        fehl = np.maximum(0, np.maximum(l[j] - 2 * tick - ex, ex - h[j] - 2 * tick)); bes = fehl < best_f
        best_d = np.where(bes, d, best_d); best_f = np.where(bes, fehl, best_f); ein = np.where(bes, f, ein)
    x = pd.DataFrame({"t_ein": te}).merge(LK[LK.m == m], on="t_ein", how="left")
    hat = x.dir_.notna().to_numpy()
    return np.where(hat, x.dir_.fillna(0).to_numpy(), best_d).astype(int), np.where(hat, x.ein_.fillna(0).to_numpy(), ein)
def ny_min(ts):
    ny = pd.to_datetime(ts, unit="s", utc=True).tz_convert("America/New_York"); return (ny.hour * 60 + ny.minute).to_numpy()
def naechste(ts, minute):   # naechster Zeitpunkt (Unix) mit NY-Uhrzeit 'minute' nach ts
    ny = pd.to_datetime(ts, unit="s", utc=True).tz_convert("America/New_York")
    ziel = ny.normalize() + pd.to_timedelta(minute, unit="m"); ziel = ziel.where(ziel > ny, ziel + pd.Timedelta(days=1))
    return (ziel.tz_convert("UTC").astype("int64") // 10**9).to_numpy()
def varianten(m, g):
    tick, pv = markt.SPEC[m]; t, o, h, l = preise(m)
    d, ein = richtung(m, g); te = g.t_ein.to_numpy(np.int64); ta = g.t_aus.to_numpy(np.int64); R0 = g.R.to_numpy(); st = g.stop.to_numpy()
    mi = ny_min(te); asien = (mi >= 1080) | (mi < 120); london = (mi >= 120) & (mi < 480); ny_ = ~asien & ~london
    fe = np.where(asien, naechste(te, 180), np.where(london, naechste(te, 480), np.iinfo(np.int64).max))
    fe12 = np.where(ny_ & (mi < 720), naechste(te, 720), fe)
    out = {}
    for vn, cut in (("original", None), ("Fensterende", fe), ("max 90 min", te + 5400), ("max 180 min", te + 10800), ("Fensterende + NY bis 12:00", fe12)):
        if cut is None: out[vn] = (te, ta, R0); continue
        k = ta > cut; ix = np.clip(np.searchsorted(t, cut[k]), 0, len(t) - 1)
        aus = o[ix] - d[k] * tick; Rn = R0.copy(); Rn[k] = ((aus - ein[k]) * d[k] * pv - 1.24) / (st[k] * pv)
        out[vn] = (te, np.where(k, cut, ta), Rn)
    kl = pd.Series(tag_von(m, te)).map(TAGE[(m, 300)]).fillna("sonst").to_numpy()
    weg = ny_ & np.isin(kl, ["London-Expansion", "Search & Destroy"])
    if weg.any() and (~weg).sum() >= 30:
        for vn in ("original", "Fensterende"):
            te_, ta_, R_ = out[vn]; out[vn + " + ICT-Filter"] = (te_[~weg], ta_[~weg], R_[~weg], ~weg)
    return out
# ---------------- Kandidaten-Arrays (Tagesindex, $ bei 150 $)
alle_tage = pd.DatetimeIndex(tage_idx); TAGPOS = {d_: i for i, d_ in enumerate(alle_tage)}
NT = len(alle_tage); A_END = np.searchsorted(alle_tage, pd.Timestamp("2025-01-01"))
CAND = []
for m, nm, g in K:
    pv = PVx[m]; st = g.stop.to_numpy(); q = np.clip(np.floor(150 / (st * pv)), 1, 10)
    for vn, v_ in varianten(m, g).items():
        te, ta, R = v_[:3]; st = g.stop.to_numpy()[v_[3]] if len(v_) == 4 else g.stop.to_numpy(); q = np.clip(np.floor(150 / (st * pv)), 1, 10)
        tag = pd.Series(datum(ta)).map(TAGPOS).to_numpy(); ok = ~pd.isna(tag)
        usd = q * R * st * pv
        a = ta < T25
        pf_a = scalp.pf(R[a]); n_a = a.sum()
        if n_a < 30 or pf_a < 1.15: continue
        CAND.append(dict(m=m, basis=nm, aus=vn, te=te[ok], ta=ta[ok], R=R[ok], stop=st[ok], usd=usd[ok], tag=tag[ok].astype(np.int64), pf_a=pf_a, pf_b=scalp.pf(R[~a])))
print("Kandidaten mit Ausstiegs-Varianten (PF 2021-24 >= 1,15):", len(CAND), flush=True)
pickle.dump(CAND, open("nacht/r67_cand.pkl", "wb"))
@numba.njit
def _block(te, ta, o_):
    keep = np.zeros(len(te), np.bool_); frei = -1
    for k in o_:
        if te[k] >= frei: keep[k] = True; frei = ta[k]
    return keep
def blockiere(te, ta, prio): return _block(te, ta, np.lexsort((prio, te)))
def symbol_tag(sel_ids):
    if not sel_ids: return np.zeros(NT)
    te = np.concatenate([CAND[i]["te"] for i in sel_ids]); ta = np.concatenate([CAND[i]["ta"] for i in sel_ids])
    pr = np.concatenate([np.full(len(CAND[i]["te"]), p) for p, i in enumerate(sel_ids)])
    k = blockiere(te.astype(np.int64), ta.astype(np.int64), pr.astype(np.int64))
    usd = np.concatenate([CAND[i]["usd"] for i in sel_ids]); tag = np.concatenate([CAND[i]["tag"] for i in sel_ids])
    return np.bincount(tag[k], usd[k], minlength=NT)
def tstat(x):
    s = x.std(); return x.mean() / s * np.sqrt(len(x)) if s > 0 else 0.0
SEL = {m: [] for m in ("MGC", "ES", "MNQ", "MCL")}; DT = {m: np.zeros(NT) for m in SEL}; genutzt = set(); log = []
for schritt in range(40):
    gesamt = sum(DT.values()); basis_t = tstat(gesamt[:A_END]); best = (basis_t + 0.05, None, None)
    for ci, cd in enumerate(CAND):
        if (cd["m"], cd["basis"]) in genutzt: continue
        neu = symbol_tag(SEL[cd["m"]] + [ci]); tot = gesamt - DT[cd["m"]] + neu; ts_ = tstat(tot[:A_END])
        if ts_ > best[0]: best = (ts_, ci, neu)
    if best[1] is None: break
    ci = best[1]; cd = CAND[ci]; SEL[cd["m"]].append(ci); DT[cd["m"]] = best[2]; genutzt.add((cd["m"], cd["basis"]))
    tot = sum(DT.values())
    log.append(dict(schritt=schritt + 1, m=cd["m"], bot=cd["basis"][:70], ausstieg=cd["aus"], pf_21_24=cd["pf_a"], pf_25_26=cd["pf_b"],
                    t_21_24=best[0], usd_21_24=tot[:A_END].sum(), usd_25_26=tot[A_END:].sum(), t_25_26=tstat(tot[A_END:])))
    print(log[-1], flush=True)
L = pd.DataFrame(log); pd.set_option("display.width", 260); pd.set_option("display.max_colwidth", 70)
print(L.to_string(index=False, float_format=lambda v: f"{v:,.2f}"))
pickle.dump(dict(SEL=SEL, CAND=[{k: v for k, v in c.items()} for c in CAND if True], LOG=L), open("nacht/r67.pkl", "wb"))
