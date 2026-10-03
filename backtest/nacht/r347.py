# Runde 347: "Ziel 20 Pkt + Wiedereinstieg" (r342) mit WENIGER RISIKO (Nutzerwunsch). Varianten:
#  Stop max X Pkt (alle Trades bzw. nur Wiedereinstiege), Tages-Verlustgrenze (danach keine neuen Trades), kleinere Groesse (alle 1 Kontrakt), Kombinationen.
# Neue Tagesrechnung konto2: tiefster Tagesstand = min ueber Einstiege (realisiert bis dahin - MAE aller dann offenen Trades) statt Summe aller MAE (r342 war zu streng).
# Achtung 1m-Kerzen: Stop vor Ziel in derselben Kerze -> enge Stops werden eher zu SCHLECHT bewertet (r344a).
import sys; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
src = open("nacht/r341.py").read(); exec(src.split("# ---- neue Bausteine")[0])
exec(open("nacht/r285.py").read().split("R = [pfad")[0].replace('exec(open("nacht/r240.py").read().split("P_ = PAR[")[0])', ""))
QS = {"L": 2, "P": 2, "C": 1, "B": 1, "W": 1, "N3": 1, "I": 1}
def nachspiel(r, q, tp, maxw, stopX=None, stopXw=None):
    s, dt, ein, aus, dr, usd, mae = r; mi_, o, h, l, c, _ = G[dt]
    i = int(np.searchsorted(mi_, ein)); jx = min(int(np.searchsorted(mi_, aus)), len(mi_) - 1)
    if mi_[i] != ein: return [r]
    e_orig = o[i] + dr * T; x_orig = e_orig + dr * (usd + q * FEE) / (q * PV)
    out = []; w = 0
    while True:
        e0 = o[i] + dr * T; X = stopX if w == 0 else (stopXw if stopXw is not None else stopX)
        sl = e0 - dr * X if X is not None else None; worst = 0.0; tz = e0 + dr * tp; ende = None
        for j in range(i, jx + 1):
            adv = l[j] if dr == 1 else h[j]
            if sl is not None and ((dr == 1 and adv <= sl) or (dr == -1 and adv >= sl)):
                x = (min(o[j], sl) if dr == 1 else max(o[j], sl)) - dr * T if j > i else sl - dr * T
                if j < jx or (x - e0) * dr < (x_orig - e0) * dr:                    # enger Stop vor dem Original-Ausstieg
                    u = ((x - e0) * dr * PV - FEE) * q; out.append((s, dt, int(mi_[i]), int(mi_[j]), dr, u, -min(worst, u, 0))); ende = ("stop", j); break
            if j == jx:
                u = ((x_orig - e0) * dr * PV - FEE) * q; worst = min(worst, ((adv - e0) * dr * PV - FEE) * q, u)
                out.append((s, dt, int(mi_[i]), int(aus), dr, u, -min(worst, 0))); ende = ("orig", j); break
            worst = min(worst, ((adv - e0) * dr * PV - FEE) * q)
            if j > i and ((dr == 1 and h[j] >= tz + T) or (dr == -1 and l[j] <= tz - T)):
                out.append((s, dt, int(mi_[i]), int(mi_[j]), dr, (tp * PV - FEE) * q, -min(worst, 0))); ende = ("ziel", j); break
        w += 1
        if ende[0] == "orig" or w > maxw or ende[1] + 1 >= jx: break
        i = ende[1] + 1                                     # nach Ziel ODER engem Stop: wieder rein, solange das Original-Signal laeuft
    return out
def rows_var(tp, maxw, stopX=None, stopXw=None, klein=False):
    out = []
    for k, rr in ROWS.items():
        for r in rr:
            q = QS[k]
            if klein and q > 1: r = r[:5] + (r[5] / q, r[6] / q); q = 1
            out += nachspiel(r, q, tp, maxw, stopX, stopXw) if tp else [r]
    return out
def konto2(rows, tagesgrenze=None):
    TR = pd.DataFrame(rows, columns=["s", "dt", "ein", "aus", "dr", "usd", "mae"]).sort_values(["dt", "ein", "aus"])
    p = dict.fromkeys(TAGE, 0.0); t = dict.fromkeys(TAGE, 0.0); n = 0
    for dt, g in TR.groupby("dt"):
        if dt not in p: continue
        offen = []; zu = []; tief = 0.0; gesperrt_ab = None
        for r in g.itertuples():
            real = sum(u for (a, u) in zu if a <= r.ein)
            if tagesgrenze is not None and real <= -tagesgrenze: break
            offen = [o_ for o_ in offen if o_[1] > r.ein]
            if any(o_[0] != r.dr for o_ in offen): continue
            offen.append((r.dr, r.aus, r.mae)); zu.append((r.aus, r.usd)); n += 1
            tief = min(tief, real - sum(m for (_, _, m) in offen))
        p[dt] = sum(u for _, u in zu); t[dt] = min(tief, p[dt])
    return np.array([p[x] for x in TAGE]), np.array([t[x] for x in TAGE]), n
TA = np.array(TAGE_); per = np.where(TA < "2024-01-01", 0, np.where(TA < "2026-01-01", 1, 2)); pf = lambda v: v[v > 0].sum() / max(-v[v < 0].sum(), 1e-9)
DT = pd.to_datetime(pd.Series(TAGE_)).to_numpy()
def lucid2(pe, te, pf_, tf_):
    out = []
    for s in range(N - 20):
        if TAGE_[s] > "2025-12-31": break
        n_ = s; geb = 0.0
        while True:
            geb += 150; bal = peak = 0.0; tg = 0; mx = 0.0; ok = False
            while n_ < N:
                if bal + te[n_] <= peak - 2000: n_ += 1; break
                bal += pe[n_]; peak = max(peak, bal); n_ += 1
                if pe[n_ - 1] != 0: tg += 1; mx = max(mx, pe[n_ - 1])
                if bal >= 3000 and tg >= 2 and mx <= 0.5 * bal: ok = True; break
            if ok or n_ >= N: break
        if not ok: continue
        f0 = n_; bal = peak = 0.0; gt = 0; zyk = 0.0; aus = []; ende = N - 1
        while n_ < N and len(aus) < 5:
            if bal + tf_[n_] <= min(peak - 2000, 100.0): ende = n_; n_ += 1; break
            bal += pf_[n_]; zyk += pf_[n_]; peak = max(peak, bal); gt += pf_[n_] >= 150; n_ += 1
            if gt >= 5 and zyk > 0 and 0.5 * bal >= 500: b_ = min(0.5 * bal, 2000.0); aus.append((n_ - 1, 0.9 * b_)); bal -= b_; gt = 0; zyk = 0.0
        if len(aus) == 5: ende = aus[-1][0]
        fm = max((DT[min(ende, N - 1)] - DT[f0]) / np.timedelta64(1, "D"), 1) / 30.44
        out.append((len(aus) > 0, sum(b for _, b in aus) - geb, len(aus), fm, sum(b for _, b in aus)))
    if not out: return dict(erste_Ausz="0%", Ausz_je_Monat=0, Dollar_je_Monat=0, Netto_Med=np.nan, Netto_25=np.nan)
    o_ = np.array(out, float)
    return dict(erste_Ausz=f"{o_[:, 0].mean():.0%}", Ausz_je_Monat=round(o_[:, 2].sum() / o_[:, 3].sum(), 2), Dollar_je_Monat=round(o_[:, 4].sum() / o_[:, 3].sum()), Netto_Med=round(np.median(o_[:, 1])), Netto_25=round(np.percentile(o_[:, 1], 25)))
def bewerte(name, tp, maxw, stopX=None, stopXw=None, grenze=None, klein=False):
    re = rows_var(tp, maxw, stopX, stopXw, klein); rf = rows_var(tp, maxw, stopX, stopXw, True)
    pp, tt, n = konto2(re, grenze); pf2, tf2, _ = konto2(rf, grenze); lp = pp[per < 2]; tp_ = pp[per == 2]; eq = np.cumsum(pp)
    u = np.array([x[5] for x in re])
    z = dict(Variante=name, Zeitraum=f"{TAGE_[0][:7]} bis {TAGE_[-1][:7]}", Trades=n, Trades_je_Tag=round(n / len(TAGE_), 1), PnL_je_Tag=round(pp.mean()), Treffer=f"{(u > 0).mean():.0%}",
             PF_L=round(pf(pp[per == 0]), 2), PF_P=round(pf(pp[per == 1]), 2), PF_T=round(pf(tp_), 2), Sharpe_21_25=round(lp.mean() / (lp.std() + 1e-9) * np.sqrt(252), 2), Sharpe_2026=round(tp_.mean() / (tp_.std() + 1e-9) * np.sqrt(252), 2),
             Summe=round(pp.sum()), maxDD=round((eq - np.maximum.accumulate(eq)).min()), schl_Tag_Tief=round(tt.min()))
    z.update(lucid2(pp, tt, pf2, tf2)); print(z, flush=True); return z
rows = [bewerte("Plan heute (Original)", None, 0), bewerte("Ziel 20 + Wiedereinstieg (wie r342)", 20, 999)]
for X in (8, 12, 16, 20): rows.append(bewerte(f"Ziel 20 + Wiedereinst. + Stop max {X} Pkt", 20, 999, X))
for X in (8, 12): rows.append(bewerte(f"Ziel 20 + Wiedereinst., nur Wiedereinstiege Stop {X}", 20, 999, None, X))
for g in (300, 500, 800): rows.append(bewerte(f"Ziel 20 + Wiedereinst. + Tagesgrenze -{g} $", 20, 999, grenze=g))
rows.append(bewerte("Ziel 20 + Wiedereinst. + alle 1 Kontrakt", 20, 999, klein=True))
rows.append(bewerte("Ziel 20 + Wiedereinst. max 3 + Stop 12 + Tagesgrenze -500", 20, 3, 12, grenze=500))
rows.append(bewerte("Ziel 20 + Wiedereinst. + Stop 20 = 1:1 + Tagesgrenze -500", 20, 999, 20, grenze=500))
rows.append(bewerte("Ziel 20 + Wiedereinst. + Stop 12 + Tagesgrenze -500 + 1 Kontrakt", 20, 999, 12, grenze=500, klein=True))
rows.append(bewerte("Plan heute + Tagesgrenze -500 $", None, 0, grenze=500))
R = pd.DataFrame(rows); R.to_csv("nacht/r347_risiko_ziel20.csv", index=False); pd.set_option("display.width", 400); pd.set_option("display.max_colwidth", 60); print(R.to_string(index=False))
