# Runde 215: NACHKAUFEN IM GEWINN (eine Position, Kontrakte erhoehen waehrend des Trades) fuer ORB Pro (P) und London-ORB (L).
# Basis: 1 Kontrakt, Stop 30 Pkt, raus 16:00. Nachkauf: +n Kontrakte, sobald der Trade X Pkt im Plus ist (Einstieg zur naechsten Minute +1 Tick).
# Stop der Nachkauf-Kontrakte: "gleich" = gemeinsamer Stop der Position (urspruenglicher Stop), "BE" = Stop der GANZEN Position auf Einstieg der Basis,
# "Nachkauf-30" = gemeinsamer Stop 30 Pkt unter dem Nachkaufkurs (Position wird zusammen geschlossen). Alles auf 1m-Kerzen, Stop zuerst.
# Lernen 2021-23 | Pruefen 2024-25 | Test 2026 - verglichen mit gleichem Risiko OHNE Nachkauf.
import sys; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd, markt, bib, itertools
T, PV, FEE = 0.25, 2.0, 2.48
d = markt.lade("MNQ").reset_index(drop=True); tt = bib.trend_minute("MNQ").reindex(d.t + 60).fillna(0).to_numpy()
ny = pd.to_datetime(d.t, unit="s", utc=True).dt.tz_convert("America/New_York"); d["dt"] = ny.dt.strftime("%Y-%m-%d"); d["mi"] = ny.dt.hour * 60 + ny.dt.minute; d["tt"] = tt
d = d[(d.dt >= "2021-10-22") & (d.mi < 1000)]
G = {k: (g.mi.to_numpy(), g.o.to_numpy(), g.h.to_numpy(), g.l.to_numpy(), g.c.to_numpy(), g.tt.to_numpy()) for k, g in d.groupby("dt")}
def signale(box, tf, win, tmin):
    out = []
    for dt, (mi, o, h, l, c, tr) in G.items():
        bx = (mi >= box[0]) & (mi < box[1])
        if bx.sum() < 0.8 * (box[1] - box[0]): continue
        bH, bL = h[bx].max(), l[bx].min()
        for k in np.flatnonzero((mi >= box[1]) & (mi < min(box[1] + win, 959))):
            if ((mi[k] - box[1] + 1) % tf) != 0: continue
            dr = 1 if c[k] > bH else -1 if c[k] < bL else 0
            if dr == 0: continue
            if abs(tr[k]) >= tmin and k + 1 < len(mi) and mi[k + 1] < 960: out.append((dt, k + 1, dr))
            break
    return out
def pfad(dt, i, dr, X, n, modus):
    mi, o, h, l, c, _ = G[dt]; e0 = o[i] + dr * T; sl = e0 - dr * 30.0; pos = [(e0, 1)]; nach = False; kosten = FEE
    for j in range(i, len(mi)):
        if mi[j] >= 960:
            x = o[j] - dr * T; return sum((x - e) * dr * q for e, q in pos) * PV - kosten
        if (dr == 1 and l[j] <= sl) or (dr == -1 and h[j] >= sl):
            x = (min(o[j], sl) if dr == 1 else max(o[j], sl)) - dr * T; return sum((x - e) * dr * q for e, q in pos) * PV - kosten
        if not nach and n > 0 and ((h[j] - e0) if dr == 1 else (e0 - l[j])) >= X and j + 1 < len(mi) and mi[j + 1] < 960:
            en = o[j + 1] + dr * T; pos.append((en, n)); nach = True; kosten += n * FEE
            if modus == "BE": sl = e0
            elif modus == "Nachkauf-30": sl = en - dr * 30.0
    x = c[-1] - dr * T; return sum((x - e) * dr * q for e, q in pos) * PV - kosten
pf = lambda v: v[v > 0].sum() / max(-v[v < 0].sum(), 1e-9)
per = lambda dts: np.where(dts < "2024-01-01", 0, np.where(dts < "2026-01-01", 1, 2))
for name, sig in (("P  ORB Pro 09:15", signale((555, 570), 5, 400, 0)), ("L  London-ORB 03:00", signale((180, 195), 5, 60, 3))):
    dts = np.array([s[0] for s in sig]); P_ = per(dts)
    print(f"\n######## {name}: {len(sig)} Trades")
    rows = []
    for X, n, modus in [(0, 0, "-")] + list(itertools.product((20, 30, 45, 60, 90, 120), (1, 2), ("gleich", "BE", "Nachkauf-30"))):
        u = np.array([pfad(dt, i, dr, X, n, modus) for dt, i, dr in sig])
        r = dict(Nachkauf=f"+{n} ab +{X} Pkt ({modus})" if n else "OHNE (Basis)")
        for p_, nm in enumerate(("Lernen21-23", "Pruefen24-25", "Test2026")):
            v = u[P_ == p_]; r[f"PF_{nm}"] = round(pf(v), 2); r[f"Summe_{nm}"] = round(v.sum())
        eq = np.cumsum(u); r["MaxDD_alle"] = round((eq - np.maximum.accumulate(eq)).min()); r["Summe_alle"] = round(u.sum()); rows.append(r)
    R = pd.DataFrame(rows); base = R.iloc[0]
    R["besser_lern"] = R["Summe_Lernen21-23"] > base["Summe_Lernen21-23"]; R["besser_pruef"] = R["Summe_Pruefen24-25"] > base["Summe_Pruefen24-25"]
    pd.set_option("display.width", 260); pd.set_option("display.max_rows", 100)
    print(R.sort_values("Summe_Lernen21-23", ascending=False).head(14).to_string(index=False))
    print(f"Basis: {base.to_dict()}")
    ok = R[R.besser_lern & R.besser_pruef]
    print(f"Nachkauf-Varianten besser als Basis in Lernen UND Pruefen: {len(ok)} von {len(R) - 1}; davon auch 2026 besser: {(ok['Summe_Test2026'] > base['Summe_Test2026']).sum()}")
    R.to_csv(f"nacht/r215_{name[0]}.csv", index=False)
