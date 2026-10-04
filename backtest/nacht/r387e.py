# Runde 387e: wie r387c, aber 15-MINUTEN-Break-Kerze (Nutzer). Frueher r387c: ORB 07:00-07:30 NY, BREAK OHNE RETEST (Nutzer: "break no retest"): Einstieg direkt beim Schluss der ersten 5m-Kerze jenseits der Range
#   (Markt beim naechsten Tick, +1 Tick Schlupf). Stop: Gegenseite der 5m-Break-Kerze -/+2 Ticks | Range-Mitte | andere Range-Seite. Ziel 1/1,5/2/3 R. Raus 11:00 bzw. 16:00.
# Vergleich zu r387 (1m-Break + Retest) und r387b (5m-Break + Retest). Lucid-Kosten, 1 MNQ, NY-Zeit, Lernen 2/3 / Test 1/3, Permutationstest N=200.
import sys, itertools; sys.argv = sys.argv[:1]
_s = open("nacht/r387.py").read(); exec(_s[:_s.index("GRID = list")])
GRID = list(itertools.product((15,), ("Break",), ("Break-Kerze", "Mitte", "Gegenseite"), (1.0, 1.5, 2.0, 3.0), (660, 960)))
STANDARD = (15, "Break", "Break-Kerze", 2.0, 660)
def tag(tg, px, ts):
    t0 = ts0(tg, 0); mi = (ts - t0) // 60000; r = (mi >= 420) & (mi < 450)
    if r.sum() < 100: return [None] * len(GRID)
    RH, RL = px[r].max(), px[r].min(); MID = (RH + RL) / 2
    a5 = np.searchsorted(mi, 450); minuten = np.unique(mi[a5:]); grenz = np.r_[np.searchsorted(mi, minuten), len(mi)]
    kb = None
    for k in range(len(minuten)):
        m = minuten[k]
        if m >= 660: break
        if (m + 1) % 15 != 0: continue
        c = px[grenz[k + 1] - 1]
        if c > RH or c < RL:
            d = 1 if c > RH else -1; b0 = np.searchsorted(mi, m - 14); seg5 = px[b0:grenz[k + 1]]; kb = k; break
    out = []
    for _, _, stp_m, zr, aus_m in GRID:
        if kb is None: out.append(None); continue
        ie = grenz[kb + 1]
        if ie >= len(px): out.append(None); continue
        e = px[ie] + d * TK
        stp = {"Break-Kerze": (seg5.min() - 2 * TK) if d == 1 else (seg5.max() + 2 * TK), "Mitte": MID, "Gegenseite": (RL - 2 * TK) if d == 1 else (RH + 2 * TK)}[stp_m]
        dist = (e - stp) * d
        if dist < 2 * TK: stp = e - d * 2 * TK; dist = 2 * TK
        ziel = e + d * zr * dist; ende = np.searchsorted(ts, t0 + aus_m * 60000); seg = px[ie + 1:ende]
        if not len(seg): out.append(None); continue
        hs = np.flatnonzero(seg <= stp if d == 1 else seg >= stp); hz = np.flatnonzero(seg >= ziel + TK if d == 1 else seg <= ziel - TK)
        js = hs[0] if len(hs) else 10**9; jz = hz[0] if len(hz) else 10**9
        if js == 10**9 and jz == 10**9: ex = seg[-1] - d * TK
        elif js <= jz: ex = (min(seg[js], stp) if d == 1 else max(seg[js], stp)) - d * TK
        else: ex = ziel
        out.append(((ex - e) * d - GEB, d, dist))
    return out
_m = _s[_s.index("def perm("):]
_m = _m.replace('R.to_csv("nacht/r387_orb_retest.csv"', 'R.to_csv("nacht/r387e_orb_break_direkt_15m.csv"').replace('f"ORB 7:00-7:30 B&R {nm}"', 'f"ORB 7:00-7:30 Break direkt {nm}"')
_m = _m.replace("rows.append(dict(Retest_min=W, Einstieg=ein,", "rows.append(dict(Break_min=W, Einstieg=ein,")
_m = _m.replace('print("\\nSTANDARD-REGEL (vorher festgelegt: Retest binnen 60 min, Bestaetigungskerze + Stop-Order, Stop unter Retest-Tief, Ziel 2 R, raus 11:00):")', 'print("\\nSTANDARD (vorher festgelegt: 15m-Break direkt, Stop Gegenseite Break-Kerze, Ziel 2 R, raus 11:00):")')
exec(_m)
