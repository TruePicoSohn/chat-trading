#!/usr/bin/env python3
# r760: neue Strategien mit Massive-Aktiendaten - genau nach r760_vorab.json (Commit 20cc8e4)
#  A Eroeffnungsimpuls je Aktie | B Querschnitt-Momentum | D News-Schock | E Uebernacht vs. Tag
#  Lernen 12/2024-11/2025, Pruefen 12/2025-11/2026. Je Familie EINE Variante (bester Lern-Schnitt,
#  mind. 60 Trades, Lern-PF > 1) einmal im Pruefen. Erfolg: PF > 1,1, Schnitt > 0, Zufalls-p < 0,05.
import numpy as np, pandas as pd
from pathlib import Path

B = Path("/home/user/btc/massive")
AUS = Path(__file__).resolve().parent
TK = "NVDA MSFT AAPL AMZN META GOOGL AVGO TSLA COST NFLX AMD".split()
NEWS = "NVDA MSFT AAPL AMZN META GOOGL AVGO TSLA".split()
KOST = 0.0005                      # 0,05 % je Runde
L0, L1 = pd.Timestamp("2024-12-01"), pd.Timestamp("2025-11-30")
P0, P1 = pd.Timestamp("2025-12-01"), pd.Timestamp("2026-11-30")
NZ = 1000
rng = np.random.default_rng(760)
LOG = []


def p(*a):
    s = " ".join(str(x) for x in a)
    print(s, flush=True)
    LOG.append(s)


def lade(tk):
    d = pd.read_parquet(B / "aktien" / f"{tk}_1m.parquet", columns=["o", "h", "l", "c", "zeit"])
    z = d.zeit.dt.tz_convert("America/New_York")
    d["tag"] = z.dt.tz_localize(None).dt.normalize()
    d["mi"] = z.dt.hour * 60 + z.dt.minute
    return d[(d.mi >= 570) & (d.mi < 960)]          # nur RTH 09:30-15:59


def tage(tk):
    d = lade(tk)
    zeilen, pfade = [], {}
    for tag, g in d.groupby("tag", sort=True):
        mi = g.mi.values; o = g.o.values; h = g.h.values; l = g.l.values; c = g.c.values

        def erst(a, b, arr):
            k = np.nonzero((mi >= a) & (mi < b))[0]
            return arr[k[0]] if len(k) else np.nan

        def letzt(a, b, arr):
            k = np.nonzero((mi >= a) & (mi <= b))[0]
            return arr[k[-1]] if len(k) else np.nan

        z = dict(tag=tag, o930=erst(570, 575, o), c944=letzt(580, 584, c), o945=erst(585, 590, o),
                 o935=erst(575, 580, o), c954=letzt(900, 954, c), clast=letzt(900, 959, c),
                 hoch=h.max(), tief=l.min())
        for T in (600, 630, 660):
            z[f"p{T}"] = letzt(T - 5, T - 1, c)
            z[f"e{T}"] = erst(T, T + 5, o)
        z["x720"] = letzt(715, 719, c)
        zeilen.append(z)
        k = (mi >= 585) & (mi <= 954)
        pfade[tag] = (h[k], l[k])
    T = pd.DataFrame(zeilen).set_index("tag")
    T["atr"] = (T.hoch - T.tief).rolling(14).mean().shift(1)
    T["vorC"] = T.clast.shift(1)
    T["naechO"] = T.o930.shift(-1)
    return T, pfade


def ausstieg(e, r, stopd, zield, H, L, cx):
    """Ausstiegskurs; Stop vor Ziel, wenn beide in derselben Kerze (vorsichtig)."""
    if r > 0:
        st = e - stopd; hs = L <= st
        ht = H >= e + zield if zield else np.zeros(len(H), bool)
    else:
        st = e + stopd; hs = H >= st
        ht = L <= e - zield if zield else np.zeros(len(H), bool)
    i_s = np.argmax(hs) if hs.any() else 10 ** 9
    i_t = np.argmax(ht) if ht.any() else 10 ** 9
    if i_s == 10 ** 9 and i_t == 10 ** 9:
        return cx
    if i_s <= i_t:
        return st
    return e + zield if r > 0 else e - zield


def kenn(x):
    x = np.asarray(x, float)
    if len(x) == 0:
        return dict(n=0, schnitt=np.nan, pf=np.nan, treffer=np.nan, summe=0.0)
    g, v = x[x > 0].sum(), -x[x < 0].sum()
    return dict(n=len(x), schnitt=x.mean() * 100, pf=g / v if v > 0 else np.inf,
                treffer=(x > 0).mean() * 100, summe=x.sum() * 100)


def fmt(k):
    return f"n={k['n']:4d}  Schnitt {k['schnitt']:+.3f} %  PF {k['pf']:.2f}  Treffer {k['treffer']:.0f} %  Summe {k['summe']:+.1f} %"


def lern(tag):
    return (tag >= L0) & (tag <= L1)


def pruef(tag):
    return (tag >= P0) & (tag <= P1)


# ---------------------------------------------------------------- Daten
p("r760 - neue Strategien mit Massive-Aktiendaten (Vorab: r760_vorab.json, Commit 20cc8e4)")
p("Kosten 0,05 % je Runde | Lernen 12/2024-11/2025 | Pruefen 12/2025-11/2026\n")
D, PF_ = {}, {}
for tk in TK:
    D[tk], PF_[tk] = tage(tk)
    p(f"  {tk}: {len(D[tk])} Handelstage {D[tk].index.min().date()} - {D[tk].index.max().date()}")

zeilen_csv = []


def auswahl(fam, varianten):
    """varianten: dict name -> (lern_returns, pruef_returns). Auswahl nach Vorab-Regel."""
    p(f"\n  Alle Varianten (Lernen | Pruefen nur zur Offenlegung, NICHT zur Auswahl):")
    best, bestm = None, -np.inf
    for name, (rl, rp) in varianten.items():
        kl, kp = kenn(rl), kenn(rp)
        zeilen_csv.append(dict(familie=fam, variante=name, **{f"lern_{a}": b for a, b in kl.items()},
                               **{f"pruef_{a}": b for a, b in kp.items()}))
        p(f"   {name:32s} L: {fmt(kl)}\n   {'':32s} P: {fmt(kp)}")
        if kl["n"] >= 60 and kl["pf"] > 1 and kl["schnitt"] > bestm:
            best, bestm = name, kl["schnitt"]
    return best


def urteil(fam, name, kp, pz, extra=""):
    if name is None:
        p(f"\n  >>> {fam}: KEINE Variante erfuellt die Auswahl (mind. 60 Trades, Lern-PF > 1) -> nichts zu pruefen.")
        return False
    ok = kp["pf"] > 1.1 and kp["schnitt"] > 0 and (pz is not None and pz < 0.05)
    p(f"\n  >>> {fam}: gewaehlt '{name}' | PRUEFEN: {fmt(kp)} | Zufalls-p = "
      f"{'-' if pz is None else f'{pz:.3f}'} {extra}-> {'ERFOLG' if ok else 'durchgefallen'}")
    return ok


ergebnis = {}

# ---------------------------------------------------------------- A Eroeffnungsimpuls
p("\n=============== A  Eroeffnungsimpuls je Aktie (09:30->09:44 > k ATR14 -> 09:45 in Richtung, raus 15:55)")
recA = []
for tk in TK:
    T, P = D[tk], PF_[tk]
    for tag, z in T.iterrows():
        if np.isnan([z.o930, z.c944, z.o945, z.c954, z.atr]).any() or z.atr <= 0:
            continue
        m = z.c944 - z.o930
        if m == 0:
            continue
        H, L = P[tag]
        rec = dict(tk=tk, tag=tag, q=abs(m) / z.atr, r=np.sign(m))
        for s in (0.25, 0.5):
            for zz in ("2R", "keins"):
                for r in (1, -1):
                    sd = s * z.atr
                    x = ausstieg(z.o945, r, sd, 2 * sd if zz == "2R" else 0, H, L, z.c954)
                    rec[(s, zz, r)] = r * (x - z.o945) / z.o945 - KOST
        recA.append(rec)
A = pd.DataFrame(recA)
A["ret_ist"] = 0.0
varA = {}
for k in (0.10, 0.15, 0.25):
    for s in (0.25, 0.5):
        for zz in ("2R", "keins"):
            sel = A[A.q > k]
            ri = np.where(sel.r > 0, sel[(s, zz, 1)], sel[(s, zz, -1)])
            varA[f"k{k:.2f} s{s} Ziel {zz}"] = (ri[lern(sel.tag).values], ri[pruef(sel.tag).values])
bA = auswahl("A", varA)
if bA:
    k = float(bA.split()[0][1:]); s = float(bA.split()[1][1:]); zz = bA.split()[3]
    sel = A[(A.q > k) & pruef(A.tag)]
    lo, sh = sel[(s, zz, 1)].values, sel[(s, zz, -1)].values
    ist = np.where(sel.r > 0, lo, sh)
    kp = kenn(ist)
    # Vorab: Zufallsrichtung je Trade
    zr = rng.random((NZ, len(ist))) < 0.5
    zm = np.where(zr, lo, sh).mean(axis=1)
    pz = (np.sum(zm >= ist.mean()) + 1) / (NZ + 1)
    # zusaetzlich (strenger, nicht vorab): eine Zufallsrichtung je TAG fuer alle Aktien
    tg = sel.tag.values; ut, inv = np.unique(tg, return_inverse=True)
    zr2 = rng.random((NZ, len(ut))) < 0.5
    zm2 = np.where(zr2[:, inv], lo, sh).mean(axis=1)
    pz2 = (np.sum(zm2 >= ist.mean()) + 1) / (NZ + 1)
    ergebnis["A"] = urteil("A", bA, kp, pz, f"(streng je Tag: p = {pz2:.3f}) ")
    p("   je Aktie im Pruefen:")
    for tk in TK:
        m_ = (sel.tk == tk).values
        p(f"     {tk:5s} {fmt(kenn(ist[m_]))}")

# ---------------------------------------------------------------- B Querschnitt-Momentum
p("\n=============== B  Querschnitt-Momentum (um T die N staerksten seit 09:30 kaufen [und schwaechsten verkaufen])")
tage_alle = sorted(set().union(*[set(D[tk].index) for tk in TK]))
varB, detB = {}, {}
for T_ in (600, 630, 660):
    for H_ in (720, 955):
        xc = "x720" if H_ == 720 else "c954"
        O = pd.DataFrame({tk: D[tk].o930 for tk in TK}).reindex(tage_alle)
        Pp = pd.DataFrame({tk: D[tk][f"p{T_}"] for tk in TK}).reindex(tage_alle)
        E = pd.DataFrame({tk: D[tk][f"e{T_}"] for tk in TK}).reindex(tage_alle)
        X = pd.DataFrame({tk: D[tk][xc] for tk in TK}).reindex(tage_alle)
        mom = (Pp / O - 1).values
        roh = (X / E - 1).values
        for N in (1, 2):
            for seite in ("long", "long+short"):
                rets, tg_, rohlist = [], [], []
                for i, tag in enumerate(tage_alle):
                    ok = ~np.isnan(mom[i]) & ~np.isnan(roh[i])
                    if ok.sum() < 8:
                        continue
                    mo, ro = mom[i][ok], roh[i][ok]
                    ordn = np.argsort(-mo)
                    r = list(ro[ordn[:N]] - KOST)
                    if seite == "long+short":
                        r += list(-ro[ordn[-N:]] - KOST)
                    rets.append(np.mean(r)); tg_.append(tag); rohlist.append(ro)
                tg_ = pd.DatetimeIndex(tg_); rets = np.array(rets)
                name = f"T{T_//60}:{T_%60:02d} N{N} raus {H_//60}:{H_%60:02d} {seite}"
                varB[name] = (rets[lern(tg_)], rets[pruef(tg_)])
                detB[name] = (tg_, rets, rohlist, N, seite)
bB = auswahl("B", varB)
if bB:
    tg_, rets, rohlist, N, seite = detB[bB]
    mk = pruef(tg_)
    ist = rets[mk]; kp = kenn(ist)
    zsum = np.zeros(NZ)
    idx = np.nonzero(mk)[0]
    for i in idx:
        ro = rohlist[i]
        perm = rng.random((NZ, len(ro))).argsort(axis=1)
        r = ro[perm[:, :N]] - KOST
        if seite == "long+short":
            r = np.concatenate([r, -ro[perm[:, N:2 * N]] - KOST], axis=1)
        zsum += r.mean(axis=1)
    zm = zsum / len(idx)
    pz = (np.sum(zm >= ist.mean()) + 1) / (NZ + 1)
    ergebnis["B"] = urteil("B", bB, kp, pz)

# ---------------------------------------------------------------- D News-Schock
p("\n=============== D  News-Schock (Vorboersen-News >= th x Median 60 Tage -> 09:35 mit/gegen Luecke, raus 15:55)")
frueh = pd.bdate_range("2024-06-01", "2024-11-28")
frueh = frueh[~frueh.isin(pd.to_datetime(["2024-06-19", "2024-07-04", "2024-09-02", "2024-11-28"]))]
recD = []
for tk in NEWS:
    n = pd.read_parquet(B / "news" / f"{tk}_news.parquet", columns=["id", "zeit"]).drop_duplicates("id")
    nt = np.sort(n.zeit.dt.tz_convert("America/New_York").dt.tz_localize(None).values)
    T = D[tk]
    kal = pd.DatetimeIndex(sorted(set(frueh) | set(T.index)))
    bis = (kal + pd.Timedelta(hours=9, minutes=30)).values
    von = np.r_[np.datetime64("NaT"), (kal[:-1] + pd.Timedelta(hours=16)).values]
    cnt = np.searchsorted(nt, bis, "right") - np.searchsorted(nt, von, "right")
    cnt = pd.Series(cnt.astype(float), index=kal); cnt.iloc[0] = np.nan
    med = cnt.rolling(60).median().shift(1)
    for tag, z in T.iterrows():
        if np.isnan([z.o930, z.o935, z.c954, z.vorC]).any():
            continue
        gap = z.o930 - z.vorC
        if gap == 0 or np.isnan(med.get(tag, np.nan)) or med[tag] <= 0:
            continue
        roh = (z.c954 - z.o935) / z.o935
        recD.append(dict(tk=tk, tag=tag, x=cnt[tag] / med[tag], g=np.sign(gap), roh=roh))
Dn = pd.DataFrame(recD)
varD = {}
for th in (2, 3):
    for art in ("mit", "gegen"):
        sel = Dn[Dn.x >= th]
        r = (sel.g if art == "mit" else -sel.g).values * sel.roh.values - KOST
        varD[f"th{th} {art} Luecke"] = (r[lern(sel.tag).values], r[pruef(sel.tag).values])
p(f"  News-Tage gesamt (>= 2x Median): {int((Dn.x >= 2).sum())}, (>= 3x): {int((Dn.x >= 3).sum())}")
bD = auswahl("D", varD)
if bD:
    th = int(bD[2]); art = bD.split()[1]
    sel = Dn[(Dn.x >= th) & pruef(Dn.tag)]
    rich = (sel.g if art == "mit" else -sel.g).values
    roh = sel.roh.values
    ist = rich * roh - KOST; kp = kenn(ist)
    zr = np.where(rng.random((NZ, len(roh))) < 0.5, 1, -1)
    zm = (zr * roh - KOST).mean(axis=1)
    pz = (np.sum(zm >= ist.mean()) + 1) / (NZ + 1)
    ergebnis["D"] = urteil("D", bD, kp, pz)

# ---------------------------------------------------------------- E Uebernacht vs. Tag
p("\n=============== E  Uebernacht vs. Tag (long; beschreibend, keine Zufallskontrolle)")
recE = []
for tk in TK:
    T = D[tk]
    for tag, z in T.iterrows():
        recE.append(dict(tk=tk, tag=tag,
                         nacht=(z.naechO / z.clast - 1 - KOST) if not np.isnan([z.naechO, z.clast]).any() else np.nan,
                         minus=bool(z.clast < z.vorC) if not np.isnan([z.clast, z.vorC]).any() else False,
                         tagr=(z.c954 / z.o935 - 1 - KOST) if not np.isnan([z.c954, z.o935]).any() else np.nan))
E = pd.DataFrame(recE)
varE = {}
for name, sel, col in (("Uebernacht alle Tage", E, "nacht"), ("Uebernacht nach Minus-Tag", E[E.minus], "nacht"),
                       ("Tag long 09:35-15:55", E, "tagr")):
    s2 = sel[~sel[col].isna()]
    varE[name] = (s2[col].values[lern(s2.tag).values], s2[col].values[pruef(s2.tag).values])
bE = auswahl("E", varE)
if bE:
    ergebnis["E"] = urteil("E", bE, kenn(varE[bE][1]), None, "(nur beschreibend) ")
    p("   Hinweis: CFD-Uebernacht kostet zusaetzlich Swap/Finanzierung (bei FTMO/Vantage ca. 5-8 %/Jahr aufs Volumen,"
      " ~0,02-0,03 % je Nacht) - in den Zahlen NICHT enthalten.")

# ---------------------------------------------------------------- Abschluss
p("\n=============== ERGEBNIS")
for f in "ABDE":
    p(f"  {f}: {'ERFOLG' if ergebnis.get(f) else 'kein Erfolg'}")
pd.DataFrame(zeilen_csv).to_csv(AUS / "r760_varianten.csv", index=False)
(AUS / "r760_log.txt").write_text("\n".join(LOG) + "\n")
p("\nGeschrieben: r760_varianten.csv, r760_log.txt")
