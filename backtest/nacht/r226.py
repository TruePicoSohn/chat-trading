# Runde 226: "Die dritte Kerze der FVG" (Instagram/NQ): Klasse der 3. Kerze entscheidet die Aktion.
#  Konsolidierung (Koerper <= 35 % der Spanne, kein grosser Docht)  -> warten auf Ruecktest in die FVG, Kauf an der Oberkante (Limit), Stop unter FVG
#  Ablehnungsdocht (Docht gegen die FVG-Richtung >= 50 % der Spanne) -> bei Schluss durch die FVG (IFVG) Gegenrichtung, Stop ueber 3. Kerze
#  Stark (Koerper >= 70 %, Schluss im aeussersten 20 %)            -> sofort Einstieg zur naechsten Eroeffnung, Stop unter FVG
# Kontrolle: dieselbe Aktion bei ALLEN FVGs (bringt die Klasse etwas?) + Gegenrichtung. FVG auf 1m/5m/15m, nur RTH 09:30-15:30, raus 16:00.
import sys; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd, numba, markt, itertools
d = markt.lade("MNQ").reset_index(drop=True)
ny = pd.to_datetime(d.t, unit="s", utc=True).dt.tz_convert("America/New_York"); d["mi"] = (ny.dt.hour * 60 + ny.dt.minute).to_numpy(); d["dt"] = ny.dt.strftime("%Y-%m-%d").to_numpy()
d = d[d.dt >= "2021-10-01"].reset_index(drop=True)
O, H, L, C = (d[c].to_numpy(np.float64) for c in "ohlc"); MI = d.mi.to_numpy(np.int64); DT = d.dt.to_numpy(); TS = d.t.to_numpy(np.int64)
PER = np.where(DT < "2024-01-01", 0, np.where(DT < "2026-01-01", 1, 2))
@numba.njit
def aus(O, H, L, MI, i, dr, sl, tp):
    e = O[i] + dr * 0.25
    if dr * (e - sl) <= 0: return np.nan
    for j in range(i, len(O)):
        if MI[j] >= 960 and (j == i or MI[j - 1] < 960): return ((O[j] - dr * 0.25) - e) * dr * 2.0 - 2.48
        if (dr == 1 and L[j] <= sl) or (dr == -1 and H[j] >= sl): return ((min(O[j], sl) if dr == 1 else max(O[j], sl)) - dr * 0.25 - e) * dr * 2.0 - 2.48
        if tp > 0 and j > i and ((dr == 1 and H[j] >= tp + 0.25) or (dr == -1 and L[j] <= tp - 0.25)): return (tp - e) * dr * 2.0 - 2.48
    return np.nan
pf = lambda v: v[v > 0].sum() / max(-v[v < 0].sum(), 1e-9)
rows = []
for tf in (1, 5, 15):
    key = TS // (tf * 60); st = np.flatnonzero(np.r_[True, key[1:] != key[:-1]]); en = np.r_[st[1:], len(key)]
    ko, kh, kl, kc = O[st], np.maximum.reduceat(H, st), np.minimum.reduceat(L, st), C[en - 1]; kmi = MI[st]
    res = {}
    for k in range(2, len(st) - 1):
        if not (570 <= kmi[k] < 930 - tf) or DT[st[k]] != DT[st[k - 2]]: continue
        for dr in (1, -1):
            if dr == 1 and not (kl[k] > kh[k - 2]): continue
            if dr == -1 and not (kh[k] < kl[k - 2]): continue
            zb, zt = (kh[k - 2], kl[k]) if dr == 1 else (kh[k], kl[k - 2])
            sp = kh[k] - kl[k]
            if sp <= 0 or zt - zb < 1: continue
            body = abs(kc[k] - ko[k]) / sp; gegendocht = ((kh[k] - max(kc[k], ko[k])) if dr == 1 else (min(kc[k], ko[k]) - kl[k])) / sp
            schluss_aussen = ((kc[k] - kl[k]) / sp) if dr == 1 else ((kh[k] - kc[k]) / sp)
            klasse = "Ablehnungsdocht" if gegendocht >= 0.5 else "Stark" if (body >= 0.7 and schluss_aussen >= 0.8) else "Konsolidierung" if body <= 0.35 else "Sonstige"
            i1 = en[k]                                                      # erste 1m-Minute nach der 3. Kerze
            if i1 >= len(O) or MI[i1] >= 955: continue
            # Aktion A "sofort" (Stark): Einstieg naechste Eroeffnung, Stop unter FVG
            a_sl = zb - 0.5 if dr == 1 else zt + 0.5
            # Aktion B "Ruecktest" (Konsolidierung): Limit an der Oberkante (1 Tick durch) innerhalb 60 Min, dann Weg ab naechster Minute
            b_i = -1
            for j in range(i1, min(i1 + 60, len(O) - 1)):
                if MI[j] >= 930: break
                if (dr == 1 and L[j] <= zt - 0.25) or (dr == -1 and H[j] >= zb + 0.25):
                    if (dr == 1 and L[j] <= a_sl) or (dr == -1 and H[j] >= a_sl): b_i = -2
                    else: b_i = j + 1
                    break
            # Aktion C "IFVG gegen" (Ablehnungsdocht): Schluss durch die FVG innerhalb 60 Min -> Gegenrichtung, Stop ueber 3. Kerze
            c_i = -1
            for j in range(i1, min(i1 + 60, len(O) - 1)):
                if MI[j] >= 930: break
                if (dr == 1 and C[j] < zb) or (dr == -1 and C[j] > zt): c_i = j + 1; break
            c_sl = kh[k] + 0.5 if dr == 1 else kl[k] - 0.5
            for zn, zr in (("2R", 2.0), ("16:00", 0.0)):
                e = O[i1] + dr * 0.25; dist = abs(e - a_sl)
                if 3 <= dist <= 150: res.setdefault(("sofort", klasse, zn, "mit"), []).append((PER[i1], aus(O, H, L, MI, i1, dr, a_sl, e + dr * zr * dist if zr else 0.0)))
                if b_i == -2: res.setdefault(("Ruecktest", klasse, zn, "mit"), []).append((PER[i1], (a_sl - dr * 0.25 - zt if dr == 1 else zb - (a_sl - dr * 0.25)) * 2.0 * 1 - 2.48 if False else ((a_sl - dr * 0.25) - (zt if dr == 1 else zb)) * dr * 2.0 - 2.48))
                elif b_i > 0 and b_i < len(O):
                    e = zt if dr == 1 else zb; dist = abs(e - a_sl)
                    if 3 <= dist <= 150:
                        r_ = aus(O, H, L, MI, b_i, dr, a_sl, e + dr * zr * dist if zr else 0.0)
                        if r_ == r_: r_ += (O[b_i] + dr * 0.25 - e) * dr * 2.0      # Einstieg zum Limitkurs statt Eroeffnung
                        res.setdefault(("Ruecktest", klasse, zn, "mit"), []).append((PER[b_i], r_))
                if c_i > 0 and c_i < len(O) and MI[c_i] < 955:
                    e = O[c_i] - dr * 0.25; dist = abs(e - c_sl)
                    if 3 <= dist <= 150:
                        res.setdefault(("IFVG gegen", klasse, zn, "mit"), []).append((PER[c_i], aus(O, H, L, MI, c_i, -dr, c_sl, e - dr * zr * dist if zr else 0.0)))
    for (akt, kl_, zn, rn), v in res.items():
        a = np.array([x for x in v if x[1] == x[1]]);
        if len(a) < 30: continue
        r = dict(TF=f"{tf}m", Aktion=akt, Klasse=kl_, Ziel=zn)
        for p_, nm in enumerate(("21-23", "24-25", "2026")): w = a[a[:, 0] == p_, 1]; r[f"N {nm}"] = len(w); r[f"PF {nm}"] = round(pf(w), 2) if len(w) else np.nan
        rows.append(r)
    # "alle Klassen" je Aktion
    for akt, zn in itertools.product(("sofort", "Ruecktest", "IFVG gegen"), ("2R", "16:00")):
        a = np.array([x for (ak, kl_, z, rn), v in res.items() if ak == akt and z == zn for x in v if x[1] == x[1]])
        r = dict(TF=f"{tf}m", Aktion=akt, Klasse="ALLE (Kontrolle)", Ziel=zn)
        for p_, nm in enumerate(("21-23", "24-25", "2026")): w = a[a[:, 0] == p_, 1]; r[f"N {nm}"] = len(w); r[f"PF {nm}"] = round(pf(w), 2) if len(w) else np.nan
        rows.append(r)
R = pd.DataFrame(rows); R.to_csv("nacht/r226_dritte_kerze.csv", index=False)
pd.set_option("display.width", 220); pd.set_option("display.max_rows", 200)
passt = {"sofort": "Stark", "Ruecktest": "Konsolidierung", "IFVG gegen": "Ablehnungsdocht"}
R["Reel-Regel"] = [("<- REEL" if passt[a] == k else "") for a, k in zip(R.Aktion, R.Klasse)]
print(R.sort_values(["TF", "Aktion", "Ziel", "Klasse"]).to_string(index=False))
