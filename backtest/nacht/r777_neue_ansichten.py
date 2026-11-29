#!/usr/bin/env python3
# r777: genau nach r777_vorab.json (Commit 5455fa9). F1 MNQ-Momentum-Schub ab 10:00 (+ QQQ-Gegenprobe), F2 USDJPY-Zeitstruktur (Familie gegen verschobene Signale).
import glob, warnings; warnings.filterwarnings("ignore")
import numpy as np, pandas as pd

rng = np.random.default_rng(777)
LOG = []


def p(*a):
    s = " ".join(str(x) for x in a); print(s, flush=True); LOG.append(s)


def pf(x):
    x = np.asarray(x); v = -x[x < 0].sum(); return x[x > 0].sum() / v if v > 0 else np.inf


# ======================================================================= F1
def schub(tag, mi, o, c, rg, N, k, h, ab, bis):
    atr = pd.Series(rg).rolling(30).mean().shift(1).values
    mv = np.full(len(c), np.nan); mv[N:] = c[N:] - c[:-N]
    ok = np.abs(mv) > k * atr * np.sqrt(N)
    out = []; i = N + 30; n = len(c)
    while i < n - h - 1:
        if mi[i] < ab + N or mi[i] > bis - h or tag[i + h + 1] != tag[i] or tag[i - N] != tag[i] or not ok[i]:
            i += 1; continue
        d = np.sign(mv[i]); out.append((tag[i], d * (c[i + h] - o[i + 1]), o[i + 1])); i += h
    return pd.DataFrame(out, columns=["tag", "brutto", "ein"])


def lade_min(df, tz_col):
    z = tz_col.dt.tz_convert("America/New_York")
    tag = ((z.dt.tz_localize(None).dt.normalize() - pd.Timestamp("1970-01-01")) // pd.Timedelta(days=1)).values
    return tag, (z.dt.hour * 60 + z.dt.minute).values


p("r777 - neue Ansichten (Vorab r777_vorab.json, Commit 5455fa9)")
p("\n=============== F1 MNQ-Momentum-Schub ab 10:00 (Kosten 0,75 Pkt)")
d = pd.read_parquet("daten/mnq_1m_db.parquet", columns=["t", "o_adj", "h_adj", "l_adj", "c_adj"]).sort_values("t")
z = pd.to_datetime(d.t, unit="s", utc=True); m = (z.dt.year >= 2021).values; d, z = d[m], z[m]
tag, mi = lade_min(d, z)
o, c, rg = d.o_adj.values, d.c_adj.values, (d.h_adj - d.l_adj).values
jahr_von = lambda t: pd.to_datetime(t, unit="D").year
p("  Alle Varianten (Lernen 2021-23 | Pruefen 2024-26 nur zur Offenlegung):")
best, bm, ERG = None, -np.inf, {}
for N in (3, 5, 10):
    for k in (2.0, 2.5, 3.0):
        for h in (5, 15, 30):
            R = schub(tag, mi, o, c, rg, N, k, h, 600, 959); R["netto"] = R.brutto - 0.75; y = jahr_von(R.tag.values)
            L, P = R[y <= 2023], R[y >= 2024]; ERG[(N, k, h)] = R
            p(f"   N{N:2d} k{k} h{h:2d}: Lernen n={len(L):4d} {L.netto.mean():+6.2f} Pkt PF {pf(L.netto):.2f} | Pruefen n={len(P):4d} {P.netto.mean():+6.2f} Pkt PF {pf(P.netto):.2f}")
            if len(L) >= 100 and pf(L.netto) > 1 and L.netto.mean() > bm:
                best, bm = (N, k, h), L.netto.mean()
f1 = False
if best:
    R = ERG[best]; y = jahr_von(R.tag.values); P = R[y >= 2024]
    ist = P.netto.values; zm = np.array([(np.where(rng.random(len(P)) < .5, 1, -1) * P.brutto.values - 0.75).mean() for _ in range(1000)])
    pz = (np.sum(zm >= ist.mean()) + 1) / 1001
    f1 = pf(ist) > 1.15 and ist.mean() > 0 and pz < 0.05
    p(f"\n  >>> F1 gewaehlt N{best[0]} k{best[1]} h{best[2]} | PRUEFEN n={len(P)} {ist.mean():+.2f} Pkt PF {pf(ist):.2f} | Zufallsrichtung p {pz:.3f} | "
      f"mit CFD-Kosten 1,5 Pkt: PF {pf(P.brutto.values - 1.5):.2f} -> {'BESTANDEN' if f1 else 'nicht bestanden'}")
    q = pd.read_parquet("/home/user/btc/massive/aktien/QQQ_1m.parquet", columns=["o", "h", "l", "c", "zeit"]).sort_values("zeit")
    tq, mq = lade_min(q, q.zeit)
    Q = schub(tq, mq, q.o.values, q.c.values, (q.h - q.l).values, *best, 600, 959)
    qn = Q.brutto / Q.ein - 0.0002
    p(f"  QQQ-Gegenprobe (Massive {pd.to_datetime(q.zeit.iloc[0]).date()} - {pd.to_datetime(q.zeit.iloc[-1]).date()}): n={len(Q)} Schnitt {100 * qn.mean():+.3f} % PF {pf(qn.values):.2f} -> {'ok' if pf(qn.values) > 1 else 'NICHT ok'}")
    mm = R.copy(); mm["y"] = y
    p("  Gewaehlte Variante je Jahr (PF): " + " | ".join(f"{a} {pf(g.netto.values):.2f} ({len(g)})" for a, g in mm.groupby("y")))

# ======================================================================= F2
p("\n=============== F2 USDJPY-Zeitstruktur (Fenster -> Folgefenster, 432 Varianten, Kosten 1 Pip)")
U = pd.concat([pd.read_parquet(f, columns=["t", "o"]) for f in sorted(glob.glob("/home/user/btc/histdata/USDJPY_1m/*.parquet"))]).sort_values("t").drop_duplicates("t")
tU, oU = U.t.values.astype(np.int64), U.o.values; del U


def px(ts):
    i = np.searchsorted(tU, ts); i2 = np.minimum(i, len(tU) - 1)
    return np.where((i < len(tU)) & (tU[i2] - ts < 300), oU[i2], np.nan)


tage = pd.bdate_range("2013-01-02", "2026-11-11")
t0 = ((tage - pd.Timestamp("1970-01-01")) // pd.Timedelta(seconds=1)).values.astype(np.int64)
lern = np.asarray(tage.year <= 2019); pruef = ~lern
KOMBI = [(S, L, H) for S in range(24) for L in (1, 2, 4) for H in (1, 2, 4)]
SIG = np.zeros((len(KOMBI), len(tage))); MOV = np.full((len(KOMBI), len(tage)), np.nan)
for j, (S, L, H) in enumerate(KOMBI):
    p1, p2, p3 = px(t0 + S * 3600), px(t0 + (S + L) * 3600), px(t0 + (S + L + H) * 3600)
    s_ = np.sign(p2 - p1); mv = (p3 - p2) / p2; ok = np.isfinite(s_) & np.isfinite(mv) & (s_ != 0)
    SIG[j, ok] = s_[ok]; MOV[j, ok] = mv[ok]
KOST = 0.010 / 150.0                                    # 1 Pip relativ (~150 JPY)


def robust(sig, mov):
    zaehl = 0; rows = []
    for modus, fak in (("mit", 1), ("gegen", -1)):
        R = fak * sig * mov - KOST * (sig != 0); R[(sig == 0) | ~np.isfinite(mov)] = np.nan
        for j in range(len(KOMBI)):
            rl, rp = R[j, lern], R[j, pruef]; rl, rp = rl[np.isfinite(rl)], rp[np.isfinite(rp)]
            if len(rl) < 200 or len(rp) < 200: continue
            a, b = pf(rl), pf(rp)
            rows.append((KOMBI[j], modus, len(rl), rl.mean(), a, len(rp), rp.mean(), b))
            if a > 1.1 and b > 1.1: zaehl += 1
    return zaehl, rows


n_echt, ROWS = robust(SIG, MOV)
ktr = []
for _ in range(200):
    sh = int(rng.integers(50, 501)); ktr.append(robust(np.roll(SIG, sh, axis=1), MOV)[0])
ktr = np.array(ktr); pfam = (np.sum(ktr >= n_echt) + 1) / 201
p(f"  robuste Varianten (PF > 1,1 in 2013-19 UND 2020-26): echt {n_echt} von {len(ROWS)} | Kontrolle (verschobene Signale, 200x): Median {np.median(ktr):.0f}, 95 % {np.quantile(ktr, .95):.0f} | Familie p = {pfam:.3f}")
T = pd.DataFrame(ROWS, columns=["SLH", "modus", "n_L", "schnitt_L", "PF_L", "n_P", "schnitt_P", "PF_P"])
T["S_UTC"] = T.SLH.map(lambda x: x[0]); T["L"] = T.SLH.map(lambda x: x[1]); T["H"] = T.SLH.map(lambda x: x[2])
rob = T[(T.PF_L > 1.1) & (T.PF_P > 1.1)].sort_values("PF_L", ascending=False)
p("  robuste Varianten (Start UTC, Signal-Std., Halte-Std., Modus, PF Lernen/Pruefen):")
for _, r in rob.head(15).iterrows():
    p(f"     S {r.S_UTC:02d}:00 L{r.L} H{r.H} {r.modus:5s}  PF {r.PF_L:.2f} / {r.PF_P:.2f}  (n {r.n_L}/{r.n_P}, {1e4 * r.schnitt_L:+.1f} / {1e4 * r.schnitt_P:+.1f} Bp)")
f2 = False
if pfam < 0.05:
    top = T[T.n_L >= 200].sort_values("schnitt_L", ascending=False).head(3)
    p("  Familie traegt -> die 3 besten Lern-Varianten einzeln im Pruefen:")
    for _, r in top.iterrows():
        j = KOMBI.index(r.SLH); fak = 1 if r.modus == "mit" else -1
        s_, mv = SIG[j, pruef], MOV[j, pruef]; ok = (s_ != 0) & np.isfinite(mv); bru = fak * s_[ok] * mv[ok]; ist = bru - KOST
        zm = np.array([(np.where(rng.random(len(bru)) < .5, 1, -1) * bru - KOST).mean() for _ in range(1000)]); pz = (np.sum(zm >= ist.mean()) + 1) / 1001
        okk = pf(ist) > 1.15 and pz < 0.05; f2 = f2 or okk
        p(f"     S {r.S_UTC:02d}:00 L{r.L} H{r.H} {r.modus}: Pruefen n={len(ist)} {1e4 * ist.mean():+.1f} Bp PF {pf(ist):.2f} p {pz:.3f} -> {'KANDIDAT' if okk else 'nein'}")
else:
    p("  Familie traegt NICHT (nicht besser als verschobene Signale) -> keine Einzelauswahl.")
p(f"\n=============== ERGEBNIS: F1 {'BESTANDEN' if f1 else 'nicht bestanden'} | F2 {'Kandidat(en)' if f2 else 'nichts'}")
T.drop(columns="SLH").to_csv("nacht/r777_usdjpy_varianten.csv", index=False)
open("nacht/r777_log.txt", "w").write("\n".join(LOG) + "\n")
