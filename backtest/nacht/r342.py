# Runde 342: KLEINE GEWINNE MITNEHMEN, DAFUER MEHR TRADES (Wunsch Nutzer). Sitzungsplan L2 P2 C1 B1 W1 N3 I1 auf echten MNQ-Minuten (G aus r216).
# Jeder Original-Trade wird Minute fuer Minute nachgespielt: Ziel TP (Punkte oder Anteil der Tagesspanne ATR14) als Limit (Fuellung erst bei 1 Tick durch).
# Reihenfolge wie pfad(): Stop vor Ziel in derselben Kerze; die Original-Ausstiegskerze bleibt unveraendert (Stop/Trail/Ziel/16:10 wie bisher, konservativ).
# Varianten: (a) nur Ziel  (b) Ziel + Wiedereinstieg in Signalrichtung zur naechsten Kerze, bis das Original-Signal endet (max k mal) - jede Runde zahlt Gebuehr + Schlupf.
# Kontrolle: TP = unendlich muss die Original-Trades exakt ergeben. Bewertung: PF/Sharpe je Zeitraum, Trefferquote, maxDD, Lucid (Eval = Variante, Funded = Variante mit L1 P1).
import sys; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
src = open("nacht/r341.py").read(); exec(src.split("# ---- neue Bausteine")[0])
exec(open("nacht/r285.py").read().split("R = [pfad")[0].replace('exec(open("nacht/r240.py").read().split("P_ = PAR[")[0])', ""))
QS = {"L": 2, "P": 2, "C": 1, "B": 1, "W": 1, "N3": 1, "I": 1}
def nachspiel(r, q, tp, maxw, tp_atr):
    s, dt, ein, aus, dr, usd, mae = r; mi, o, h, l, c, _ = G[dt]
    i = int(np.searchsorted(mi, ein)); jx = int(np.searchsorted(mi, aus)); jx = min(jx, len(mi) - 1)
    if mi[i] != ein: return [r]
    e_orig = o[i] + dr * T; x_orig = e_orig + dr * (usd + q * FEE) / (q * PV)        # Original-Ausstiegspreis
    ziel = tp if tp_atr is None else tp_atr * atr.get(dt, np.nan)
    if not np.isfinite(ziel) or ziel <= 0: return [r]
    out = []; w = 0
    while True:
        e0 = o[i] + dr * T; worst = 0.0; tz = e0 + dr * ziel; hit = None
        for j in range(i, jx):
            adv = l[j] if dr == 1 else h[j]; worst = min(worst, ((adv - e0) * dr * PV - FEE) * q)
            if j > i and ((dr == 1 and h[j] >= tz + T) or (dr == -1 and l[j] <= tz - T)): hit = j; break
        if hit is None:                                             # laeuft bis zum Original-Ausstieg
            adv = l[jx] if dr == 1 else h[jx]; u = ((x_orig - e0) * dr * PV - FEE) * q
            worst = min(worst, u, ((adv - e0) * dr * PV - FEE) * q) if jx > i else min(worst, u)
            out.append((s, dt, int(mi[i]), int(aus), dr, u, -min(worst, 0))); break
        out.append((s, dt, int(mi[i]), int(mi[hit]), dr, (ziel * PV - FEE) * q, -min(worst, 0)))
        w += 1
        if w > maxw or hit + 1 >= jx: break
        i = hit + 1
    return out
def plan_rows(rows_dict, tp, maxw, tp_atr=None):
    if tp is None and tp_atr is None: return sum(rows_dict.values(), [])
    return [x for k, rr in rows_dict.items() for r in rr for x in nachspiel(r, QS[k] if rows_dict is ROWS else (1 if k in ("L", "P") else QS[k]), tp, maxw, tp_atr)]
# Kontrolle
ctl = plan_rows(ROWS, 1e9, 0); orig = sum(ROWS.values(), [])
print("Kontrolle TP=unendlich: max |Abweichung| $", round(max(abs(a[5] - b[5]) for a, b in zip(ctl, orig)), 6), "Trades", len(ctl), len(orig), flush=True)
TA = np.array(TAGE_); per = np.where(TA < "2024-01-01", 0, np.where(TA < "2026-01-01", 1, 2))
pf = lambda v: v[v > 0].sum() / max(-v[v < 0].sum(), 1e-9)
RF = {k: (ROWS_F[k] if k in ROWS_F else v) for k, v in ROWS.items()}
def lucid_t(re, rf):
    pe, te, _ = konto_ex(re); pf_, tf_, _ = konto_ex(rf); DT = pd.to_datetime(pd.Series(TAGE_)).to_numpy(); out = []
    for s in range(N - 20):
        if TAGE_[s] > "2025-12-31": break
        n_ = s; geb = 0.0; vers = 0
        while True:
            vers += 1; geb += 150; bal = peak = 0.0; tg = 0; mx = 0.0; ok = False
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
    if not out: return dict(erste_Ausz="0%", Auszahl=0, Ausz_je_Monat=0, Dollar_je_Monat=0, Netto_Med=np.nan, Netto_25=np.nan)   # keine Eval bestanden
    o_ = np.array(out, float)
    return dict(erste_Ausz=f"{o_[:, 0].mean():.0%}", Auszahl=round(o_[:, 2].mean(), 2), Ausz_je_Monat=round(o_[:, 2].sum() / o_[:, 3].sum(), 2),
                Dollar_je_Monat=round(o_[:, 4].sum() / o_[:, 3].sum()), Netto_Med=round(np.median(o_[:, 1])), Netto_25=round(np.percentile(o_[:, 1], 25)))
def bewerte(name, tp, maxw, tp_atr=None):
    re = plan_rows(ROWS, tp, maxw, tp_atr); rf = plan_rows(RF, tp, maxw, tp_atr)
    pp, tt, _ = konto_ex(re); lp = pp[per < 2]; tp_ = pp[per == 2]; eq = np.cumsum(pp); u = np.array([x[5] for x in re])
    z = dict(Variante=name, Trades=len(re), Treffer=f"{(u > 0).mean():.0%}", PF_L=round(pf(pp[per == 0]), 2), PF_P=round(pf(pp[per == 1]), 2), PF_T=round(pf(pp[per == 2]), 2),
             Sharpe_21_25=round(lp.mean() / (lp.std() + 1e-9) * np.sqrt(252), 2), Sharpe_2026=round(tp_.mean() / (tp_.std() + 1e-9) * np.sqrt(252), 2),
             Summe=round(pp.sum()), maxDD=round((eq - np.maximum.accumulate(eq)).min()), schl_Tag=round(tt.min()), Tage_150=f"{(pp >= 150).mean():.0%}")
    z.update(lucid_t(re, rf)); print(z, flush=True); return z
rows = [bewerte("Plan heute (Original)", None, 0)]
for tp in (4, 8, 12, 20, 30, 50):
    rows.append(bewerte(f"Ziel {tp} Pkt", tp, 0))
    rows.append(bewerte(f"Ziel {tp} Pkt + Wiedereinstieg max 3", tp, 3))
    rows.append(bewerte(f"Ziel {tp} Pkt + Wiedereinstieg unbegrenzt", tp, 999))
for fa in (0.05, 0.1, 0.2, 0.3):
    rows.append(bewerte(f"Ziel {fa:.0%} Tagesspanne", None, 0, fa))
    rows.append(bewerte(f"Ziel {fa:.0%} Tagesspanne + Wiedereinstieg unbegrenzt", None, 999, fa))
R = pd.DataFrame(rows); R.to_csv("nacht/r342_kleine_gewinne.csv", index=False)
pd.set_option("display.width", 300); pd.set_option("display.max_rows", 80); print(R.to_string(index=False))
