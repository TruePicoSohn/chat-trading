# Runde 131: Nutzer-Strategie "1-Minuten-ORB 09:14" auf ECHTEN MNQ-Ticks 2026.
# Box = Hoch/Tief der 1m-Kerze 09:14-09:15 NY. Signal: eine 1m-Kerze schliesst mit dem KOERPER ausserhalb (Long: Eroeffnung UND Schluss > Box-Hoch;
# Short: beide < Box-Tief). Market-Einstieg = naechster Tick + 1 Tick. Stop = CE (Mitte der Box), Ziel = 2R (Limit, 1 Tick durch).
# Stop-Fuellung = erster Tick am Stop - 1 Tick. Varianten: max. Trades je Tag, nur Schluss statt Koerper, Einstieg bis, andere CRV. 1 MNQ, 1,24 $/Seite.
import sys, itertools, numpy as np, pandas as pd, numba
sys.path.insert(0, "."); sys.path.insert(0, "nacht"); import r129
TICK, PV, FEE = 0.25, 2.0, 1.24

@numba.njit(cache=True)
def tag_sim(tm, px, box_a, box_b, ein_ende, ende, max_n, koerper, crv, min_risk, sl_ticks):
    n = len(tm); res = []
    H = -1e18; L = 1e18; hat = False
    for i in range(n):
        if tm[i] >= box_a and tm[i] < box_b: hat = True; H = max(H, px[i]); L = min(L, px[i])
    if not hat: return res
    CE = (H + L) / 2
    pos = 0; e = 0.0; sl = 0.0; tp = 0.0; t_e = 0; anz = 0; risk = 0.0
    i = 0
    while i < n and tm[i] < box_b: i += 1
    if i >= n: return res
    m_open = px[i]
    while i < n:
        t = tm[i]; p = px[i]
        if t >= ende:
            if pos != 0: res.append((t_e, t, pos, e, p - pos * TICK, risk)); pos = 0
            break
        if pos != 0:
            if pos * (p - tp) >= TICK: res.append((t_e, t, pos, e, tp, risk)); pos = 0
            elif pos * (p - sl) <= 0: res.append((t_e, t, pos, e, p - pos * TICK, risk)); pos = 0
        neue_min = i + 1 < n and (tm[i + 1] // 60000) != (t // 60000)
        if neue_min:
            o = m_open; c = p
            if pos == 0 and anz < max_n and t < ein_ende and tm[i + 1] < ende:
                d = 0
                if koerper:
                    if min(o, c) > H: d = 1
                    elif max(o, c) < L: d = -1
                else:
                    if c > H: d = 1
                    elif c < L: d = -1
                if d != 0:
                    e = px[i + 1] + d * TICK; sl = CE - d * sl_ticks * TICK; risk = d * (e - sl)
                    if risk >= min_risk:
                        tp = e + d * crv * risk; pos = d; t_e = tm[i + 1]; anz += 1
            m_open = px[i + 1]
        i += 1
    return res

def lauf(tage, max_n=1, koerper=True, crv=2.0, ein=720, min_risk=2.0, box=(554, 555), sl_ticks=0):
    rows = []
    for tag, tm, px, _, _ in tage:
        for r in tag_sim(tm, px, box[0] * 60000, box[1] * 60000, ein * 60000, 719 * 60000, max_n, koerper, crv, min_risk, sl_ticks):
            rows.append((tag,) + tuple(r))
    T = pd.DataFrame(rows, columns=["tag", "t_ein", "t_aus", "dir", "ein", "aus", "risk"])
    T["pkt"] = (T.aus - T.ein) * T.dir; T["R"] = T.pkt / T.risk; T["usd"] = T.pkt * PV - 2 * FEE; return T

def zeile(T, nm):
    u = T.usd.to_numpy(); v = -u[u < 0].sum(); t = T.groupby("tag").usd.sum(); eq = t.cumsum(); mo = T.groupby(T.tag.str[:7]).usd.sum()
    print(f"{nm:52s}: {len(T):5d} Tr ({len(T) / max(1, T.tag.nunique()):.1f}/Tag) Treffer {np.mean(u > 0):.0%} Ø Risiko {T.risk.mean():5.1f} Pkt | PF {u[u > 0].sum() / v if v > 0 else np.inf:.2f} Netto 1 MNQ {u.sum():+7,.0f} $"
          f" | maxDD {(eq - eq.cummax()).min():,.0f} $ | Monate im Plus {int((mo > 0).sum())}/{len(mo)}", flush=True)

if __name__ == "__main__":
    tage = r129.lade(); print("Tage:", len(tage), tage[0][0], "-", tage[-1][0], flush=True)
    T = lauf(tage); zeile(T, "NUTZER: Koerper, 1 Trade/Tag, SL CE, 1:2")
    print("   Monate:", {k: round(v) for k, v in T.groupby(T.tag.str[:7]).usd.sum().items()}, "| Ø Box-Spanne",
          round(np.mean([(lambda s: s.max() - s.min())(px[(tm >= 554 * 60000) & (tm < 555 * 60000)]) for _, tm, px, _, _ in tage]), 2), "Pkt")
    for mx, kp, crv, ein in itertools.product((1, 3, 99), (True, False), (1.0, 2.0, 3.0), (600, 720)):
        if (mx, kp, crv, ein) == (1, True, 2.0, 720): continue
        zeile(lauf(tage, mx, kp, crv, ein), f"max {mx}/Tag {'Koerper' if kp else 'Schluss'} 1:{crv:.0f} Einstieg bis {ein // 60}:{ein % 60:02d}")
