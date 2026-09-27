# Runde 279: Gegenpruefung Gold-Pine Baustein S (4h-S/R-Fehlausbruch) - Python-Umsetzung der Pine-Logik (Minute fuer Minute) vs. Maschine r278.
import sys; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
exec(open("nacht/r278.py").read().split("G = pd.read_pickle")[0])
MASCH = {(DT[e + 1], int(MI[e + 1]), int(-dd)) for e, dd in zip(ein[ok], Z.d.to_numpy()[ok])}
# ---- Pine-Logik
NM_ = MI; n = len(C); SESS = ((LM - 18 * 60) // 1440)
s4h, s4l, s4c, s4tr, pvH, pvL = [], [], [], [], [], []; b4h = b4l = None; b4id = None; zonen = []; PINE = set(); TK_ = 0.1
for i in range(n):
    sid = ((NM_[i] - 1080) % 1440) // 240; neu = i == 0 or SESS[i] != SESS[i - 1]
    if neu or sid != b4id:
        if b4h is not None:
            pc4 = s4c[-1] if s4c else None
            s4tr.append(b4h - b4l if pc4 is None else max(b4h - b4l, abs(b4h - pc4), abs(b4l - pc4))); s4h.append(b4h); s4l.append(b4l); s4c.append(C[i - 1]); pvH.append(None); pvL.append(None)
            if len(s4h) > 80: s4h.pop(0); s4l.pop(0); s4c.pop(0); s4tr.pop(0); pvH.pop(0); pvL.pop(0)
            n4 = len(s4h)
            if n4 >= 15:
                a4 = sum(s4tr[n4 - 15:n4 - 1]) / 14; j = n4 - 1
                for arr, pv, sgn, dneu in ((s4h, pvH, 1, -1), (s4l, pvL, -1, 1)):
                    p = arr[j - 2]
                    if all(sgn * (p - arr[k]) > 0 for k in (j - 3, j - 4, j - 1, j)):
                        pv[j - 2] = p
                        for q in range(max(0, j - 52), j - 4):
                            if pv[q] is not None and abs(pv[q] - p) <= 0.25 * a4:
                                zonen.append([min(p, pv[q]) - 0.1 * a4, max(p, pv[q]) + 0.1 * a4, dneu, 0, i]); break
        b4h, b4l, b4id = H[i], L[i], sid
    else: b4h = max(b4h, H[i]); b4l = min(b4l, L[i])
    rest = []; sig_done = False
    for z in reversed(zonen):
        lo, hi, dr, st, sb = z; weg = i - sb > 14400
        if not weg and st == 0:
            if (dr == 1 and C[i] < lo) or (dr == -1 and C[i] > hi): z[2] = -dr; z[3] = 1; z[4] = i + 1
        elif not weg and st == 1 and i >= sb:
            if (dr == 1 and L[i] <= hi) or (dr == -1 and H[i] >= lo):
                weg = True; dist = hi - lo + 2 * TK_
                if 500 <= NM_[i] < 795 and ((dr == 1 and L[i] <= hi - TK_) or (dr == -1 and H[i] >= lo + TK_)) and 4 * 0.084 <= dist <= 200 * 0.084 and not sig_done and i + 1 < n:
                    PINE.add((DT[i + 1], int(NM_[i + 1]), int(-dr))); sig_done = True
        if not weg: rest.append(z)
    zonen = list(reversed(rest))
gl = len(MASCH & PINE); print(f"Baustein S: Maschine {len(MASCH)} | Pine-Logik {len(PINE)} | gleich {gl} ({gl / max(len(MASCH), 1):.0%}) | nur Maschine {len(MASCH - PINE)} | nur Pine {len(PINE - MASCH)}")
print("  Beispiele nur Maschine:", sorted(MASCH - PINE)[:5]); print("  Beispiele nur Pine:", sorted(PINE - MASCH)[:5])
