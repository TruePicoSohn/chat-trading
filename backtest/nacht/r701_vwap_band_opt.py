# r701: VWAP-Band-Rueckkehr optimieren (Vorab nacht/r701_vorab.json, Commit 9ca97f3). MNQ 1-Minuten-Kerzen ab 2021, alle Sitzungen.
# Entwicklung 2021-2023, Test 2024-01..2024-11-22 (einmal), Info 2024-11-24..2026-11-23. Kontrolle: Gegenrichtung (gespiegelt) fuer jede Variante.
import sys, itertools, pickle, warnings; warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
from multiprocessing import Pool
TICK = 0.25; SLIP = TICK; KOST = 0.62
KS = (2.0, 2.5, 3.0, 3.5); TFS = (1, 3, 5, 15); ES = ("E1 Docht", "E1 0,5 Sigma", "E1 1 Sigma", "E2 0,5 Sigma", "E2 1 Sigma"); ZIELE = ("VWAP", "inneres Band", "Haelfte + Runner", "1R", "2R")
SITZ = ("alle", "Asien", "London", "NY")
ANKER = {"Tag": dict(start=1080, min0=30, sig_ende=1005, cut=1018), "RTH": dict(start=570, min0=15, sig_ende=930, cut=958)}
VAR = [dict(anker=a, k=k, tf=tf, es=e, ziel=z, sitz=s) for a in ANKER for k, tf, e, z, s in itertools.product(KS, TFS, ES, ZIELE, SITZ) if not (a == "RTH" and s != "NY")]
PER = lambda d: "Entw" if d <= "2023-12-31" else ("Test" if d <= "2024-11-22" else ("Info" if d >= "2024-11-24" else None))


def sitzung_von(nym):
    return "NY" if 570 <= nym < 960 else ("London" if 180 <= nym < 570 else "Asien")


def ausstieg(h, l, o, c, i0, d, e, stop, ziel, cut, erste_ziel, ziel2=None):
    """1-Min-Kerzen ab i0 bis cut; Stop zuerst bei Gleichstand. ziel2: Haelfte bei ziel, Rest (Einstand) bis ziel2."""
    hh, ll = h[i0:cut + 1], l[i0:cut + 1]; n = len(hh)
    if n == 0: return None
    st = (hh >= stop) if d < 0 else (ll <= stop)
    zt = (ll <= ziel - TICK) if d < 0 else (hh >= ziel + TICK)
    if not erste_ziel: zt = zt.copy(); zt[0] = False
    js = np.flatnonzero(st); jz = np.flatnonzero(zt); js = js[0] if len(js) else n; jz = jz[0] if len(jz) else n
    R = d * (e - stop)
    zeit = (o[cut] if cut < len(o) else c[-1])
    if js <= jz and js < n: return -R - SLIP, R, i0 + js
    if jz >= n: return d * (zeit - e), R, cut
    if ziel2 is None: return d * (ziel - e), R, i0 + jz
    a = d * (ziel - e); j0 = i0 + jz + 1
    if j0 > cut: return 0.5 * a + 0.5 * d * (zeit - e), R, cut
    h2, l2 = h[j0:cut + 1], l[j0:cut + 1]
    b_ = (h2 >= e) if d < 0 else (l2 <= e); z2 = (l2 <= ziel2 - TICK) if d < 0 else (h2 >= ziel2 + TICK)
    jb = np.flatnonzero(b_); jz2 = np.flatnonzero(z2); jb = jb[0] if len(jb) else len(h2); jz2 = jz2[0] if len(jz2) else len(h2)
    if jb <= jz2 and jb < len(h2): x, j = -SLIP, j0 + jb
    elif jz2 < len(h2): x, j = d * (ziel2 - e), j0 + jz2
    else: x, j = d * (zeit - e), cut
    return 0.5 * a + 0.5 * x, R, j


def lauf(paket):
    anker, sitzungen = paket; A_ = ANKER[anker]; agg = {}
    for datum, S in sitzungen:
        per = PER(datum)
        if per is None: continue
        o, h, l, c, v, nym = S["o"], S["h"], S["l"], S["c"], S["v"], S["nym"]; mos = (nym - A_["start"]) % 1440
        tp = (h + l + c) / 3; CV = np.cumsum(v); CVP = np.cumsum(v * tp); CVP2 = np.cumsum(v * tp * tp)
        with np.errstate(invalid="ignore", divide="ignore"):
            VW = CVP / CV; SG = np.sqrt(np.maximum(CVP2 / CV - VW ** 2, 0))
        cc = np.flatnonzero(nym == A_["cut"]); cut = int(cc[0]) if len(cc) else len(o) - 1
        for tf in TFS:
            b = mos // tf; st = np.r_[0, np.flatnonzero(np.diff(b)) + 1]; en = np.r_[st[1:], len(b)]
            kand = {}                                                              # (k, es-Art) -> Liste (zeitindex, d, e, stop-Basis, ...)
            for ci in range(len(st)):
                s0, e0 = st[ci], en[ci]
                if s0 < 1 or mos[s0] < A_["min0"]: continue
                endm = int(nym[e0 - 1]) + 1
                if A_["start"] == 1080 and not (endm % 1440 < A_["sig_ende"] or endm % 1440 >= 1080 + A_["min0"]): continue
                if A_["start"] == 570 and endm > A_["sig_ende"]: continue
                vs, ss = VW[s0 - 1], SG[s0 - 1]
                if not (ss > 0): continue
                hc, lc, cl = h[s0:e0].max(), l[s0:e0].min(), c[e0 - 1]; ve, se = VW[e0 - 1], SG[e0 - 1]; sz = sitzung_von(endm % 1440)
                for k in KS:
                    for d in (-1, 1):
                        band = vs - d * k * ss                                        # Short: vs + k ss
                        # E1: Docht beruehrt, Schluss zurueck
                        if (hc >= band and cl < band) if d < 0 else (lc <= band and cl > band):
                            ie = e0
                            if ie <= cut:
                                ent = o[ie] + d * SLIP
                                for es in ES[:3]:
                                    stop = (hc + 3 * TICK if d < 0 else lc - 3 * TICK) if es == "E1 Docht" else vs - d * (k + (0.5 if "0,5" in es else 1.0)) * ss
                                    kand.setdefault((k, es), []).append((ie, d, ent, stop, ve, ve - d * (k - 1) * se, True, sz))
                        # E2: Limit am Band innerhalb der Kerze (1 Tick durch)
                        jj = np.flatnonzero(h[s0:e0] >= band + TICK) if d < 0 else np.flatnonzero(l[s0:e0] <= band - TICK)
                        if len(jj):
                            j = s0 + int(jj[0])
                            if j <= cut:
                                ent = max(band, o[j]) if d < 0 else min(band, o[j]); vj, sj = VW[j - 1], SG[j - 1]
                                for es in ES[3:]:
                                    stop = vs - d * (k + (0.5 if "0,5" in es else 1.0)) * ss
                                    kand.setdefault((k, es), []).append((j, d, ent, stop, vj, vj - d * (k - 1) * sj, False, sz))
            for (k, es), L in kand.items():
                L.sort(key=lambda x: x[0])
                for ziel in ZIELE:
                    for sit in SITZ:
                        if anker == "RTH" and sit != "NY": continue
                        for gegen in (False, True):
                            frei = -1; key = (anker, k, tf, es, ziel, sit, gegen, per); a = agg.setdefault(key, [0, 0.0, 0.0, 0.0, 0])
                            for (i0, d, ent, stop, vwz, inner, erste, sz) in L:
                                if i0 <= frei or (sit != "alle" and sz != sit): continue
                                R = d * (ent - stop)
                                if R < TICK: continue
                                if ziel == "VWAP": z1, z2 = vwz, None
                                elif ziel == "inneres Band": z1, z2 = inner, None
                                elif ziel == "Haelfte + Runner": z1, z2 = (inner, vwz) if k > 1 else (vwz, None)
                                else: z1, z2 = ent + d * float(ziel[0]) * R, None
                                if d * (z1 - ent) <= 0 or (z2 is not None and d * (z2 - z1) <= 0): continue
                                if gegen:                                                     # gespiegelt: Gegenrichtung, gleiche Abstaende
                                    dd = -d; e2 = ent - 2 * d * SLIP if erste else ent; stp = e2 - dd * R
                                    zz1 = e2 + dd * abs(z1 - ent); zz2 = None if z2 is None else e2 + dd * abs(z2 - ent)
                                    r = ausstieg(h, l, o, c, i0, dd, e2, stp, zz1, cut, erste, zz2)
                                else: r = ausstieg(h, l, o, c, i0, d, ent, stop, z1, cut, erste, z2)
                                if r is None: continue
                                pts, RR, jx = r; net = pts - KOST
                                a[0] += 1; a[1] += max(net, 0); a[2] += max(-net, 0); a[3] += net / RR; a[4] += net > 0; frei = jx
    return agg


def sitzungen_bauen():
    K = pd.read_parquet("daten/mnq_1m_db.parquet", columns=["t", "o_adj", "h_adj", "l_adj", "c_adj", "v"]).sort_values("t")
    K = K[K.t >= int(pd.Timestamp("2020-12-30", tz="America/New_York").timestamp())]
    ny = pd.to_datetime(K.t.values, unit="s", utc=True).tz_convert("America/New_York"); nym = (ny.hour * 60 + ny.minute).values
    out = {}
    for anker, A_ in ANKER.items():
        if anker == "Tag":
            m = (nym >= 1080) | (nym < 1020); dat = (ny + pd.Timedelta(hours=6)).strftime("%Y-%m-%d").values
        else:
            m = (nym >= 570) & (nym < 960); dat = ny.strftime("%Y-%m-%d").values
        X = pd.DataFrame({"d": dat[m], "o": K.o_adj.values[m], "h": K.h_adj.values[m], "l": K.l_adj.values[m], "c": K.c_adj.values[m], "v": K.v.values[m].astype(float), "nym": nym[m]})
        L = []
        for d_, g in X.groupby("d", sort=True):
            if len(g) < (600 if anker == "Tag" else 300) or pd.Timestamp(d_).weekday() >= 5: continue
            L.append((d_, {c_: g[c_].values for c_ in ("o", "h", "l", "c", "v", "nym")}))
        out[anker] = L
    return out


if __name__ == "__main__":
    S = sitzungen_bauen(); pakete = []
    for anker, L in S.items():
        if len(sys.argv) > 1 and sys.argv[1] == "probe": L = L[:20]
        for i in range(0, len(L), 25): pakete.append((anker, L[i:i + 25]))
    print({a: len(L) for a, L in S.items()}, "Sitzungen;", len(VAR), "Varianten;", len(pakete), "Pakete", flush=True)
    agg = {}
    with Pool(4) as pool:
        for part in pool.imap_unordered(lauf, pakete):
            for key, a in part.items():
                b = agg.setdefault(key, [0, 0.0, 0.0, 0.0, 0])
                for i in range(5): b[i] += a[i]
    pickle.dump(agg, open("/tmp/claude-0/-home-user-chat-trading/753563d0-4c33-5f8a-8539-feba54a2882c/scratchpad/r701_agg.pkl", "wb"))
    print("fertig", len(agg), flush=True)
