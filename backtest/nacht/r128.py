# Runde 128: ChatGPT-ORB auf MNQ mit ECHTEN TICKS (Databento, jeder Trade), 2026, Handel nur bis 12:00 NY (Datenfenster 09:14-12:00).
# Regeln wie im Pine: ORB-Box, Signal beim Schluss jeder 3m-Kerze ausserhalb der Box, Market-Einstieg (naechster Tick + 1 Tick Schlupf),
# TP 20 (Limit, gefuellt nur wenn der Kurs 1 Tick durchhandelt), SL 20 und Trailing (Start 1,5, Abstand 1,0) als Stop: ausgeloest beim
# ersten Tick am/ueber dem Stop, Fuellung = dieser Tick - 1 Tick Schlupf. Variante "Webhook": Ausstieg erst 2 s nach dem Ausloesen
# (TradersPost-Verzoegerung). 8 Kontrakte, 1,20 $ je Kontrakt und Seite. Schluss um 12:00 (Datenende).
import sys, glob, numpy as np, pandas as pd, numba
sys.path.insert(0, "."); sys.path.insert(0, "nacht")
TICK, PV = 0.25, 2.0

@numba.njit(cache=True)
def tag_sim(tm, px, orb_a, orb_b, ende, ein_je_tag, tp, sl, akt, off, verz_ms, trail):
    # tm: NY-Millisekunden seit Mitternacht (aufsteigend), px: Preis. Rueckgabe: Liste (t_ein, t_aus, dir, ein, aus, grund)
    n = len(tm); res = []
    oH = -1e18; oL = 1e18; hat = False
    for i in range(n):
        if tm[i] >= orb_a and tm[i] < orb_b:
            hat = True; oH = max(oH, px[i]); oL = min(oL, px[i])
    if not hat: return res
    pos = 0; e = 0.0; best = 0.0; aktiv = False; t_e = 0; done = False
    ausl = -1; ausl_grund = 0; ausl_px = 0.0
    i = 0
    while i < n and tm[i] < orb_b: i += 1
    while i < n:
        t = tm[i]; p = px[i]
        if t >= ende:
            if pos != 0: res.append((t_e, t, pos, e, p - pos * TICK, 3.0)); pos = 0
            break
        # 1) Position verwalten
        if pos != 0:
            if ausl >= 0:
                if t >= ausl:                      # Webhook-Verzoegerung abgelaufen -> zum aktuellen Tick raus
                    res.append((t_e, t, pos, e, p - pos * TICK, float(ausl_grund))); pos = 0; ausl = -1
            else:
                if pos * (p - e) >= tp + TICK:
                    res.append((t_e, t, pos, e, e + pos * tp, 0.0)); pos = 0
                else:
                    if trail:
                        if not aktiv and pos * (p - e) >= akt: aktiv = True; best = p
                        elif aktiv:
                            if pos == 1: best = max(best, p)
                            else: best = min(best, p)
                    stp = e - pos * sl
                    if aktiv:
                        if pos == 1: stp = max(stp, best - off)
                        else: stp = min(stp, best + off)
                    if pos * (p - stp) <= 0:
                        g = 2 if (aktiv and stp != e - pos * sl) else 1
                        if verz_ms > 0: ausl = t + verz_ms; ausl_grund = g
                        else: res.append((t_e, t, pos, e, p - pos * TICK, float(g))); pos = 0
        # 2) 3m-Kerzenschluss: letzter Tick vor einer 3-Minuten-Grenze
        if pos == 0 and not (ein_je_tag and done) and i + 1 < n and (tm[i + 1] // 180000) != (t // 180000) and t >= orb_b:
            d = 0
            if p > oH: d = 1
            elif p < oL: d = -1
            if d != 0 and tm[i + 1] < ende:
                pos = d; e = px[i + 1] + d * TICK; best = e; aktiv = False; t_e = tm[i + 1]; done = True; ausl = -1
        i += 1
    return res

def lade():
    tage = []
    for f in sorted(glob.glob("daten/ticks_MNQ/trades/*.parquet")):
        x = pd.read_parquet(f, columns=["t", "price"])
        ny = pd.to_datetime(x.t, unit="ms", utc=True).dt.tz_convert("America/New_York")
        ms = ((ny.dt.hour * 60 + ny.dt.minute) * 60 + ny.dt.second) * 1000 + (x.t % 1000)
        tage.append((f[-18:-8], ms.to_numpy(np.int64), x.price.to_numpy(float)))
    return tage

def lauf(tage, orb=(555, 570), ein_je_tag=False, K=8, tp=20.0, sl=20.0, akt=1.5, off=1.0, verz=0, trail=True, ende=720):
    rows = []
    for tag, tm, px in tage:
        for r in tag_sim(tm, px, orb[0] * 60000, orb[1] * 60000, ende * 60000, ein_je_tag, tp, sl, akt, off, verz, trail):
            rows.append((tag,) + tuple(r))
    T = pd.DataFrame(rows, columns=["tag", "t_ein", "t_aus", "dir", "ein", "aus", "grund"])
    T["pkt"] = (T.aus - T.ein) * T.dir; T["usd"] = T.pkt * PV * K - 2 * 1.20 * K; return T

def serien(pos):
    r = []; c = 0
    for p in pos:
        if p: c += 1
        elif c: r.append(c); c = 0
    if c: r.append(c)
    return r or [0]

if __name__ == "__main__":
    tage = lade(); print("Tage mit Ticks:", len(tage), "| Ticks gesamt:", sum(len(x[1]) for x in tage), flush=True)
    G = {0: "TP", 1: "SL", 2: "Trail", 3: "12:00"}
    for orb, bn in (((555, 570), "Box 09:15-09:30"), ((570, 585), "Box 09:30-09:45")):
        for ej in (True, False):
            for vn, kw in (("Broker-Stop sofort", {}), ("Webhook +2 s", {"verz": 2000}), ("ohne Trailing", {"trail": False})):
                T = lauf(tage, orb=orb, ein_je_tag=ej, **kw); u = T.usd.to_numpy()
                t = T.groupby("tag").usd.sum(); pos = (t > 0).to_numpy(); eq = t.cumsum()
                mo = T.groupby(T.tag.str[:7]).usd.sum()
                print(f"MNQ {bn} {'1/Tag  ' if ej else 'mehrere'} {vn:18s}: {len(T):5d} Tr Treffer {np.mean(u > 0):.0%} ØGew {T.pkt[u > 0].mean():5.2f} ØVerl {T.pkt[u < 0].mean():6.2f} Pkt | Netto {u.sum():+9,.0f} $ PF {u[u > 0].sum() / -u[u < 0].sum():.2f}"
                      f" | Tage im Plus {pos.mean():.0%} Serie Ø {np.mean(serien(pos)):.1f} | maxDD {(eq - eq.cummax()).min():,.0f} $ | Monate + {int((mo > 0).sum())}/{len(mo)}", flush=True)
                if vn == "Broker-Stop sofort": print("      Ausstiege:", {G[int(k)]: int(v) for k, v in T.grund.value_counts().items()}, "| Monate:", {k: round(v) for k, v in mo.items()}, flush=True)
