# Runde 217: 1R erreicht -> Kontrakte nachkaufen + Stop auf Break-even; wird BE getroffen und schliesst der Kurs danach wieder ueber (Long)
# dem urspruenglichen Einstieg -> WIEDEREINSTIEG (1 Kontrakt, Stop 30 Pkt, bei +1R wieder nachkaufen + BE), max. N Wiedereinstiege. Raus 16:00.
# Fuer ORB Pro (P) und London-ORB (L). Vergleich: ohne Nachkauf, Nachkauf ohne BE (r215-Sieger), Nachkauf+BE ohne Wiedereinstieg.
# Lernen 2021-23 | Pruefen 2024-25 | Test 2026. 1m-Kerzen, Stop zuerst, Kosten 2,48 $ je Kontrakt.
import sys; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd, itertools
exec(open("nacht/r216.py").read().split("def pfad(")[0])            # Daten G, TAGE, sig_orb()
SP = sig_orb((555, 570), 5, 400, 0); SL = sig_orb((180, 195), 5, 60, 3)
def lauf(dt, i, dr, qa, X, be, wieder, reX=0.0):
    """qa Nachkauf ab X Pkt; be: Stop der ganzen Position auf Einstieg; wieder: max. Wiedereinstiege nach BE-Stop (Schluss wieder ueber Einstieg + reX)."""
    mi, o, h, l, c, _ = G[dt]; ges = 0.0; e_ref = o[i] + dr * T; j = i; runden = 0
    while True:
        e0 = o[j] + dr * T; sl = e0 - dr * 30.0; pos = [(e0, 1)]; kosten = FEE; nach = False; bes = False; x = None
        for k in range(j, len(mi)):
            if mi[k] >= 960: x = o[k] - dr * T; grund = "Zeit"; break
            if (dr == 1 and l[k] <= sl) or (dr == -1 and h[k] >= sl):
                x = (min(o[k], sl) if dr == 1 else max(o[k], sl)) - dr * T; grund = "BE" if bes else "Stop"; break
            if not nach and qa > 0 and ((h[k] - e0) if dr == 1 else (e0 - l[k])) >= X and k + 1 < len(mi) and mi[k + 1] < 960:
                pos.append((o[k + 1] + dr * T, qa)); kosten += qa * FEE; nach = True
                if be: sl = e0; bes = True
        if x is None: x = c[-1] - dr * T; grund = "Zeit"; k = len(mi) - 1
        ges += sum((x - e) * dr * q for e, q in pos) * PV - kosten
        if grund != "BE" or runden >= wieder: return ges
        # Wiedereinstieg: erster 1m-Schluss nach dem BE-Stop wieder ueber (Long) dem urspruenglichen Einstieg
        nj = None
        for m in range(k + 1, len(mi) - 1):
            if mi[m] >= 955: break
            if (dr == 1 and c[m] > e_ref + reX) or (dr == -1 and c[m] < e_ref - reX): nj = m + 1; break
        if nj is None: return ges
        j = nj; runden += 1
pf = lambda v: v[v > 0].sum() / max(-v[v < 0].sum(), 1e-9)
per = lambda dts: np.where(dts < "2024-01-01", 0, np.where(dts < "2026-01-01", 1, 2))
VAR = [("ohne Nachkauf", 0, 0, False, 0), ("+2 ab +45, Stop bleibt (bisher bester)", 2, 45, False, 0),
       ("+1 ab 1R, Stop bleibt", 1, 30, False, 0), ("+2 ab 1R, Stop bleibt", 2, 30, False, 0),
       ("+1 ab 1R + BE", 1, 30, True, 0), ("+2 ab 1R + BE", 2, 30, True, 0)]
for n in (1, 2, 3, 5):
    VAR += [(f"+1 ab 1R + BE + bis {n}x Wiedereinstieg", 1, 30, True, n), (f"+2 ab 1R + BE + bis {n}x Wiedereinstieg", 2, 30, True, n)]
VAR += [("+2 ab 1R + BE + bis 3x Wiedereinst. (nur 1 Kontrakt Nachkauf spaeter)", 2, 30, True, 3)]
for name, sig in (("ORB Pro (P)", SP), ("London-ORB (L)", SL)):
    items = list(sig.items()); dts = np.array([k for k, _ in items]); P_ = per(dts); rows = []
    for vn, qa, X, be, w in VAR[:-1]:
        u = np.array([lauf(dt, i, dr, qa, X, be, w) for dt, (i, dr, *_r) in items]); eq = np.cumsum(u)
        r = dict(Variante=vn)
        for p_, nm in enumerate(("21-23", "24-25", "2026")): v = u[P_ == p_]; r[f"PF {nm}"] = round(pf(v), 2); r[f"$ {nm}"] = round(v.sum())
        r["Summe"] = round(u.sum()); r["MaxDD"] = round((eq - np.maximum.accumulate(eq)).min()); r["Gewinn/DD"] = round(u.sum() / -r["MaxDD"], 1); rows.append(r)
    R = pd.DataFrame(rows); pd.set_option("display.width", 260)
    print(f"\n######## {name}: {len(items)} Signale (1 Kontrakt Basis)"); print(R.to_string(index=False)); R.to_csv(f"nacht/r217_{name[-2]}.csv", index=False)
