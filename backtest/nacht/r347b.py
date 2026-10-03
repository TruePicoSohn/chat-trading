# Runde 347b: "Ziel 20 + Wiedereinstieg" mit WENIGER RISIKO - faire Varianten (r347 stieg auch nach engem Stop wieder ein -> 40-80 Trades/Tag).
# Hier: Wiedereinstieg NUR nach erreichtem Ziel. Varianten: enger Stop nur fuer Wiedereinstiege / fuer alle, Wiedereinstiege mit 1 Kontrakt,
# max. Wiedereinstiege je Signal, Tages-Verlustgrenze, Tagesgewinn-Sicherung, Kombinationen. Tagesrechnung konto2, Lucid wie r347.
import sys; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
exec(open("nacht/r347.py").read().split("rows = [bewerte(")[0])
def nachspiel(r, q, tp, maxw, stopX=None, stopXw=None, qw=None):
    s, dt, ein, aus, dr, usd, mae = r; mi_, o, h, l, c, _ = G[dt]
    i = int(np.searchsorted(mi_, ein)); jx = min(int(np.searchsorted(mi_, aus)), len(mi_) - 1)
    if mi_[i] != ein: return [r]
    e_orig = o[i] + dr * T; x_orig = e_orig + dr * (usd + q * FEE) / (q * PV)
    out = []; w = 0
    while True:
        e0 = o[i] + dr * T; X = stopX if w == 0 else (stopXw if stopXw is not None else stopX); qq = q if (w == 0 or qw is None) else qw
        sl = e0 - dr * X if X is not None else None; worst = 0.0; tz = e0 + dr * tp; ende = None
        for j in range(i, jx + 1):
            adv = l[j] if dr == 1 else h[j]
            if sl is not None and ((dr == 1 and adv <= sl) or (dr == -1 and adv >= sl)):
                x = (min(o[j], sl) if dr == 1 else max(o[j], sl)) - dr * T if j > i else sl - dr * T
                if j < jx or (x - e0) * dr < (x_orig - e0) * dr:
                    u = ((x - e0) * dr * PV - FEE) * qq; out.append((s, dt, int(mi_[i]), int(mi_[j]), dr, u, -min(worst, u, 0))); ende = ("stop", j); break
            if j == jx:
                u = ((x_orig - e0) * dr * PV - FEE) * qq; worst = min(worst, ((adv - e0) * dr * PV - FEE) * qq, u)
                out.append((s, dt, int(mi_[i]), int(aus), dr, u, -min(worst, 0))); ende = ("orig", j); break
            worst = min(worst, ((adv - e0) * dr * PV - FEE) * qq)
            if j > i and ((dr == 1 and h[j] >= tz + T) or (dr == -1 and l[j] <= tz - T)):
                out.append((s, dt, int(mi_[i]), int(mi_[j]), dr, (tp * PV - FEE) * qq, -min(worst, 0))); ende = ("ziel", j); break
        w += 1
        if ende[0] != "ziel" or w > maxw or ende[1] + 1 >= jx: break      # NUR nach Ziel wieder rein
        i = ende[1] + 1
    return out
def rows_var(tp, maxw, stopX=None, stopXw=None, klein=False, qw=None):
    out = []
    for k, rr in ROWS.items():
        for r in rr:
            q = QS[k]
            if klein and q > 1: r = r[:5] + (r[5] / q, r[6] / q); q = 1
            out += nachspiel(r, q, tp, maxw, stopX, stopXw, qw) if tp else [r]
    return out
def bewerte(name, tp, maxw, stopX=None, stopXw=None, grenze=None, klein=False, qw=None):
    re = rows_var(tp, maxw, stopX, stopXw, klein, qw); rf = rows_var(tp, maxw, stopX, stopXw, True, qw)
    pp, tt, n = konto2(re, grenze); pf2, tf2, _ = konto2(rf, grenze); lp = pp[per < 2]; tp_ = pp[per == 2]; eq = np.cumsum(pp); u = np.array([x[5] for x in re])
    z = dict(Variante=name, Zeitraum=f"{TAGE_[0][:7]} bis {TAGE_[-1][:7]}", Trades=n, Trades_je_Tag=round(n / len(TAGE_), 1), PnL_je_Tag=round(pp.mean()), Treffer=f"{(u > 0).mean():.0%}",
             PF_L=round(pf(pp[per == 0]), 2), PF_P=round(pf(pp[per == 1]), 2), PF_T=round(pf(tp_), 2), Sharpe_21_25=round(lp.mean() / (lp.std() + 1e-9) * np.sqrt(252), 2), Sharpe_2026=round(tp_.mean() / (tp_.std() + 1e-9) * np.sqrt(252), 2),
             Summe=round(pp.sum()), maxDD=round((eq - np.maximum.accumulate(eq)).min()), schl_Tag_Tief=round(tt.min()))
    z.update(lucid2(pp, tt, pf2, tf2)); print(z, flush=True); return z
rows = [bewerte("Plan heute (Original)", None, 0), bewerte("Ziel 20 + Wiedereinstieg (r342)", 20, 999)]
for X in (8, 12, 16, 20, 25): rows.append(bewerte(f"Wiedereinstiege mit Stop {X} Pkt (erster Trade Original-Stop)", 20, 999, None, X))
for X in (16, 20, 25): rows.append(bewerte(f"alle Trades Stop max {X} Pkt (kein Wiedereinstieg nach Stop)", 20, 999, X))
rows.append(bewerte("Wiedereinstiege nur 1 Kontrakt", 20, 999, qw=1))
for m in (1, 2, 3, 5): rows.append(bewerte(f"max {m} Wiedereinstiege je Signal", 20, m))
for g in (400, 600, 1000): rows.append(bewerte(f"Tagesgrenze -{g} $", 20, 999, grenze=g))
rows.append(bewerte("Wiedereinst. Stop 12 + 1 Kontrakt", 20, 999, None, 12, qw=1))
rows.append(bewerte("Wiedereinst. Stop 16 + max 3", 20, 3, None, 16))
rows.append(bewerte("Wiedereinst. Stop 12 + 1 Kontrakt + Tagesgrenze -600", 20, 999, None, 12, grenze=600, qw=1))
rows.append(bewerte("alles 1 Kontrakt + Wiedereinst. Stop 12", 20, 999, None, 12, klein=True))
for tp in (30, 40): rows.append(bewerte(f"Ziel {tp} + Wiedereinst. Stop 16", tp, 999, None, 16))
R = pd.DataFrame(rows); R.to_csv("nacht/r347b_risiko_fair.csv", index=False); pd.set_option("display.width", 400); pd.set_option("display.max_colwidth", 60); print(R.to_string(index=False))
