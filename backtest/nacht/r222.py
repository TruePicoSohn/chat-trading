# Runde 222: ALLES VERBINDEN - "Prop-Geschaeft" LucidFlex mit echten Regeln (Hilfecenter 09/2026):
#  Eval: Ziel 3.000 (50K) / 9.000 (150K), EOD-Trailing 2.000 / 4.500 (intraday geprueft), min. 2 Handelstage, Konsistenz: groesster Tag <= 50 % des Gewinns.
#  Funded: Auszahlung nach 5 (nicht zwingend aufeinanderfolgenden) Tagen >= 150 (50K) / 250 (150K) und positivem Zyklus-Gewinn;
#          Betrag 50 % des Gewinns, max. 2.000 / 3.000, min. 500; 90 % an den Trader; max. 5 Auszahlungen; Trailing bis Start+100 gesperrt; kein Puffer.
#  Ablauf je Konto-Platz: Eval -> (bestanden) Funded bis geplatzt oder 5 Auszahlungen -> neue Eval. Eval-Gebuehr je Versuch (Annahme 150 $ / 300 $).
#  Kennzahl: Netto (Auszahlungen - Gebuehren) in 12 Monaten, Start jeden Monat. Auswahl nur mit Starts bis 09/2024 (Ende <= 09/2025), Test: Starts 10/2025-12/2025.
#  Eval- und Funded-Aufstellung duerfen verschieden sein. Ein Konto, Netting (Gegensignal ausgelassen, gleiche Richtung aufstocken).
import sys; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd, itertools, time
exec(open("nacht/r216.py").read().split("cache = {}")[0])            # G, TAGE, sig_orb, pfad, trades (P, C), konto
SB = sig_orb((570, 585), 1, 60, 3)
atr = {}; rng_ = {t: (G[t][2][(G[t][0] >= 570) & (G[t][0] < 960)].max() - G[t][3][(G[t][0] >= 570) & (G[t][0] < 960)].min()) for t in TAGE}
for i, t in enumerate(TAGE): atr[t] = np.mean([rng_[x] for x in TAGE[max(0, i - 14):i]]) if i >= 5 else np.nan
def gen_B(q):
    out = []
    for dt, (i, dr, bH, bL, cl) in SB.items():
        mi = G[dt][0]; dist = (cl - bL if dr == 1 else bH - cl) + 2 * T
        if not (4 <= dist <= 150) or mi[i - 1] >= 945: continue
        u, w, ax = pfad(dt, i, dr, dist, q, 0, 0, ziel_R=3.0, ende=970); out.append(("B", dt, int(mi[i]), int(ax), dr, u, -w))
    return out
rt = pd.Series(TAGE); mon = rt.str[:7]; MT = set(rt[(rt.groupby(mon).cumcount(ascending=False) == 0) | (rt.groupby(mon).cumcount() < 2)])
def gen_M(q):
    out = []
    for dt in TAGE:
        if dt not in MT or not np.isfinite(atr[dt]): continue
        mi = G[dt][0]; w = np.flatnonzero(mi == 575)
        if not len(w): continue
        u, ww, ax = pfad(dt, int(w[0]), 1, 0.5 * atr[dt], q, 0, 0, ende=959); out.append(("M", dt, 575, int(ax), 1, u, -ww))
    return out
# Tages-IFVG (r220): Einstieg (Tag, Minute, Richtung, Stop-Abstand) aus r219-Logik
exec(open("nacht/r219.py").read().split("ALTER = {")[0].replace("d = markt.lade", "d_ifvg = markt.lade").replace("d = d[", "d_ifvg = d_ifvg[").replace("ny = pd.to_datetime(d.t", "ny = pd.to_datetime(d_ifvg.t").replace('d["', 'd_ifvg["').replace("d.dt", "d_ifvg.dt").replace("d[c]", "d_ifvg[c]").replace("d.lm", "d_ifvg.lm").replace("d.mi", "d_ifvg.mi"))
idx_, end_, h_, l_, c_ = htf(1440); zz = []
for i in range(2, len(idx_)):
    s = end_[i]
    if s >= len(O): continue
    if l_[i] > h_[i - 2]: zz.append((s, 1, h_[i - 2], l_[i]))
    if h_[i] < l_[i - 2]: zz.append((s, -1, h_[i], l_[i - 2]))
ifv = []
for s, dd, lo, hi in zz:
    seg = C[s:min(s + 30 * 1440, len(C))]; br = np.flatnonzero(seg < lo) if dd == 1 else np.flatnonzero(seg > hi)
    if len(br) and s + br[0] + 1 < len(O): ifv.append((s + br[0] + 1, -dd, lo, hi))
IZ = pd.DataFrame(ifv, columns=["s", "d", "lo", "hi"]); li, le, lo_, lh, ll, lc, m2k = ltf_arrays(1)
_, einI = zonen_lauf(O, H, L, C, MI, IZ.s.to_numpy(np.int64), IZ.d.to_numpy(np.int64), IZ.lo.to_numpy(), IZ.hi.to_numpy(), 30 * 1440, 2, li, le, lo_, lh, ll, lc, m2k, 1, 0.0)
I_SIG = []
for (s, dd, lo, hi), e in zip(IZ.itertuples(index=False), einI):
    if e < 0: continue
    tap = next(j for j in range(s, len(O)) if (dd == 1 and L[j] <= hi) or (dd == -1 and H[j] >= lo))
    ext = L[tap:e].min() if dd == 1 else H[tap:e].max(); dist = abs((O[e] + dd * 0.25) - (ext - dd * 0.5))
    I_SIG.append((DT[e], int(MI[e]), int(dd), dist))
def gen_I(q):
    out = []
    for dt, m, dr, dist in I_SIG:
        if dt not in G: continue
        mi = G[dt][0]; w = np.flatnonzero(mi == m)
        if not len(w) or not (4 <= dist <= 200): continue
        u, ww, ax = pfad(dt, int(w[0]), dr, dist, q, 0, 0); out.append(("I", dt, m, int(ax), dr, u, -ww))
    return out
# Holy Grail 15m ADX>25 (r218b korrigiert): Einstieg zur Minute NACH der Ausloesung (konservativ)
HG_SIG = [x for x in pd.read_pickle("nacht/r218b_trades.pkl")["Holy Grail 15m ADX>25 Ausloesung 1 Kerze(n) bis 16:00 mit"]]
HGdays = pd.DataFrame(HG_SIG, columns=["dt", "usd"]).groupby("dt").usd.sum()
print(f"Signale: P {len(SP)} C {len(SC)} L {len(SL)} B {len(SB)} I {len(I_SIG)} M {len(MT)} HG-Tage {len(HGdays)}", flush=True)
CACHE = {}
def comp(s, q):
    key = (s, q)
    if key in CACHE: return CACHE[key]
    if s in ("P", "L"):
        q0, qa, X = q; r = trades(s, SP if s == "P" else SL, q0, qa, X, s)
    elif s == "C": r = trades("C", SC, q, 0, 0, "C")
    elif s == "B": r = gen_B(q)
    elif s == "I": r = gen_I(q)
    elif s == "M": r = gen_M(q)
    CACHE[key] = r; return r
def serie(k):
    rows = []
    for s, q in k.items():
        if s == "HG" or (not isinstance(q, tuple) and q == 0) or (isinstance(q, tuple) and q[0] == 0): continue
        rows += comp(s, q)
    TR = pd.DataFrame(rows, columns=["s", "dt", "ein", "aus", "dr", "usd", "mae"]).sort_values(["dt", "ein"])
    p, t = konto(TR)
    if k.get("HG", 0):
        hg = HGdays.reindex(TAGE).fillna(0).to_numpy() * k["HG"]; p = p + hg; t = t + np.minimum(hg, 0)
    return p, t
PAR = {"50K": dict(ziel=3000, dd=2000, gtag=150, cap=2000, fee=150), "150K": dict(ziel=9000, dd=4500, gtag=250, cap=3000, fee=300)}
def geschaeft(pe, te, pf_, tf_, s0, horiz, P_):
    """12-Monats-Konto-Platz ab Tag-Index s0: Eval mit Serie (pe,te), Funded mit (pf_,tf_). -> Netto, Auszahlungen, Evals, bestanden, geplatzt"""
    n = s0; ende = min(s0 + horiz, len(TAGE)); netto = 0.0; aus_n = 0; evals = 0; best = 0; platzt = 0
    while n < ende:
        evals += 1; netto -= P_["fee"]; bal = peak = 0.0; tage = 0; maxtag = 0.0; ok = False
        while n < ende:
            if bal + te[n] <= peak - P_["dd"]: n += 1; break
            bal += pe[n]; peak = max(peak, bal); n += 1
            if pe[n - 1] != 0: tage += 1; maxtag = max(maxtag, pe[n - 1])
            if bal >= P_["ziel"] and tage >= 2 and maxtag <= 0.5 * bal: ok = True; break
        if not ok: continue
        best += 1; bal = peak = 0.0; gt = 0; zyk = 0.0; na = 0
        while n < ende:
            thr = min(peak - P_["dd"], 100.0)
            if bal + tf_[n] <= thr: platzt += 1; n += 1; break
            bal += pf_[n]; zyk += pf_[n]; peak = max(peak, bal); gt += pf_[n] >= P_["gtag"]; n += 1
            if gt >= 5 and zyk > 0 and bal > 0 and 0.5 * bal >= 500:
                b_ = min(0.5 * bal, P_["cap"]); netto += 0.9 * b_; aus_n += 1; bal -= b_; gt = 0; zyk = 0.0; na += 1
                if na >= 5: break
    return netto, aus_n, evals, best, platzt
TA = np.array(TAGE); mstart = [i for i in range(len(TAGE)) if i == 0 or TAGE[i][:7] != TAGE[i - 1][:7]]
lern_st = [i for i in mstart if TAGE[i] <= "2024-09-30"]; test_st = [i for i in mstart if "2025-10-01" <= TAGE[i] <= "2025-12-31"]
def bewert(se, sf, starts, P_):
    X = np.array([geschaeft(se[0], se[1], sf[0], sf[1], s, 250, P_) for s in starts]); return X.mean(axis=0)
PGRID = [(1, 0, 0), (2, 0, 0), (3, 0, 0), (1, 2, 45), (2, 2, 45)]; LGRID = [(0, 0, 0), (1, 0, 0), (2, 0, 0), (1, 2, 45), (2, 2, 45)]
t0 = time.time(); SER = {}
for kP, kC, kL, kB, kI, kHG, kM in itertools.product(PGRID, (0, 1, 2), LGRID, (0, 1), (0, 1, 2), (0, 1), (0, 1)):
    k = dict(P=kP, C=kC, L=kL, B=kB, I=kI, HG=kHG, M=kM); SER[str(k)] = (k, serie(k))
print(f"{len(SER)} Aufstellungen berechnet in {time.time() - t0:.0f}s", flush=True)
def name(k):
    f = lambda q: (f"{q[0]}" + (f"+{q[1]}@{q[2]}" if q[1] else "")) if isinstance(q, tuple) else str(q)
    return " ".join(f"{s}{f(q)}" for s, q in k.items() if (q[0] if isinstance(q, tuple) else q))
for konto_, P_ in PAR.items():
    print(f"\n################ {konto_} (Gebuehr je Eval {P_['fee']} $ angenommen)", flush=True)
    # 1) gleiche Aufstellung fuer Eval und Funded
    res = []
    for key, (k, se) in SER.items():
        m = bewert(se, se, lern_st, P_); res.append((key, m[0], m[1], m[2], m[3], m[4]))
    R = pd.DataFrame(res, columns=["key", "Netto12M", "Auszahlungen", "Evals", "bestanden", "geplatzt"]).sort_values("Netto12M", ascending=False)
    R["Aufstellung"] = [name(SER[x][0]) for x in R.key]
    print("Gleiche Aufstellung Eval+Funded - Top 10 (Starts 2021-10..2024-09):"); print(R.head(10).drop(columns="key").round(2).to_string(index=False))
    ref = [x for x in SER if SER[x][0] == dict(P=(2, 0, 0), C=0, L=(0, 0, 0), B=0, I=0, HG=0, M=0)][0]
    kom = [x for x in SER if SER[x][0] == dict(P=(2, 0, 0), C=1, L=(2, 0, 0), B=0, I=0, HG=0, M=0)][0]
    for nm, key in (("ORB Pro 2 allein", ref), ("Kombi P2 C1 L2", kom)):
        m = bewert(SER[key][1], SER[key][1], lern_st, P_); print(f"  Referenz {nm}: Netto12M {m[0]:,.0f} $ | Auszahlungen {m[1]:.1f} | Evals {m[2]:.1f}")
    # 2) getrennte Aufstellung: Top 25 fuer Eval (nach Bestehens-Tempo) x Top 25 fuer Funded
    top = list(R.key[:40])
    best = None; rows2 = []
    for ke, kf in itertools.product(top, top):
        m = bewert(SER[ke][1], SER[kf][1], lern_st, P_); rows2.append((ke, kf, *m))
    R2 = pd.DataFrame(rows2, columns=["eval", "funded", "Netto12M", "Auszahlungen", "Evals", "bestanden", "geplatzt"]).sort_values("Netto12M", ascending=False)
    R2["Eval-Aufstellung"] = [name(SER[x][0]) for x in R2["eval"]]; R2["Funded-Aufstellung"] = [name(SER[x][0]) for x in R2.funded]
    print("\nGetrennte Aufstellung Eval / Funded - Top 8:"); print(R2.head(8).drop(columns=["eval", "funded"]).round(2).to_string(index=False))
    w = R2.iloc[0]; wg = R.iloc[0]
    for nm, ke, kf in (("BESTE getrennt", w["eval"], w.funded), ("BESTE gleich", wg.key, wg.key), ("Kombi P2 C1 L2", kom, kom), ("ORB Pro 2", ref, ref)):
        mt = bewert(SER[ke][1], SER[kf][1], test_st, P_); ml = bewert(SER[ke][1], SER[kf][1], lern_st, P_)
        print(f"  {nm:16s} Lernen: Netto12M {ml[0]:7,.0f} $ | TEST (Starts Q4/2025 bis 09/2026): Netto {mt[0]:7,.0f} $, Auszahlungen {mt[1]:.1f}, Evals {mt[2]:.1f}")
    R.drop(columns="key").to_csv(f"nacht/r222_{konto_}_gleich.csv", index=False); R2.drop(columns=["eval", "funded"]).head(200).to_csv(f"nacht/r222_{konto_}_getrennt.csv", index=False)
