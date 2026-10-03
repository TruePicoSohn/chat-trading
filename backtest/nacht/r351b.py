# Runde 351b: ABSORPTION AUF ALLEN CHARTS (Min 1-5, Tick 250-3000, Range 4-16, Renko 4-16; MNQ, Kill Zone) DURCH DIE LUCID-50K-FLEX-REGELN - allein und zusammen mit dem Sitzungsplan (Nutzerwunsch).
# Zeitraum = Tick-Daten 09/2025-09/2026 (nur ~1 Jahr -> Lucid-Pfade kurz, Ergebnis unsicher). Absorption: Docht-Delta 5 %, POC unter Koerper, Delta-Divergenz,
# Bestaetigung ueber Signal-Schluss, E2 Stop-Kauf 1 Tick ueber Hoch k+1, Stop 3 Ticks unter Tief k, Ziel 1:3 bzw. Teilgewinne. MNQ-Kosten 1,24 Pkt/Kontrakt.
# Tages-Tal Absorption = schlechtester Zwischenstand (realisiert + volles Stop-Risiko des offenen Trades). Plan wie r341 (konto_ex). Plan-Tal + Absorptions-Tal (konservativ addiert).
# Lucid: Eval-Ziel 3.000, Trailing 2.000, mind. 2 Tage, Konsistenz 50 %; Funded wie r285 (Plan dort L1 P1). Start jeden Handelstag, Lauf bis Datenende.
import sys; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
exec(open("nacht/r346b.py").read().split("FEN = {")[0])
@numba.njit
def handel_r(ts, px, t_sig, dr, art, lvl, sl, ziele, gueltig, t_ende, kom):
    nz = len(ziele); res = np.empty(len(t_sig)); rk = np.empty(len(t_sig)); k = 0; frei = 0
    for q in range(len(t_sig)):
        if t_sig[q] < frei or t_sig[q] >= t_ende: continue
        a = np.searchsorted(ts, t_sig[q]); d = dr[q]; e = np.nan; m = a
        while m < len(ts) and ts[m] < t_sig[q] + gueltig[q]:
            p = px[m]
            if (d == 1 and p >= lvl[q]) or (d == -1 and p <= lvl[q]): e = max(p, lvl[q]) + TK if d == 1 else min(p, lvl[q]) - TK; break
            m += 1
        if np.isnan(e): continue
        risk = (e - sl[q]) * d
        if risk < 2 * TK: continue
        offen = np.ones(nz, np.bool_); pnl = 0.0; m += 1
        while m < len(ts) and offen.any():
            p = px[m]
            if (d == 1 and p <= sl[q]) or (d == -1 and p >= sl[q]):
                x = (min(p, sl[q]) if d == 1 else max(p, sl[q])) - d * TK
                for z in range(nz):
                    if offen[z]: pnl += (x - e) * d - kom; offen[z] = False
                break
            for z in range(nz):
                zl = e + d * ziele[z] * risk
                if offen[z] and ((d == 1 and p >= zl + TK) or (d == -1 and p <= zl - TK)): pnl += ziele[z] * risk - kom; offen[z] = False
            m += 1
        if offen.any():
            for z in range(nz):
                if offen[z]: pnl += (px[len(px) - 1] - d * TK - e) * d - kom
            m = len(ts) - 1
        res[k] = pnl; rk[k] = (risk + TK + kom) * nz; frei = ts[min(m, len(ts) - 1)] + 1; k += 1
    return res[:k], rk[:k]
@numba.njit
def ci_range(px, n):
    ci = np.empty(len(px), np.int64); b = 0; hi = px[0]; lo = px[0]
    for i in range(len(px)):
        p = px[i]
        if max(hi, p) - min(lo, p) > n * TK + 1e-9: b += 1; hi = p; lo = p
        else: hi = max(hi, p); lo = min(lo, p)
        ci[i] = b
    return ci
@numba.njit
def ci_renko(px, n):
    ci = np.empty(len(px), np.int64); b = 0; base = px[0]; rich = 0; br = n * TK
    for i in range(len(px)):
        p = px[i]; ci[i] = b
        if rich >= 0 and p >= base + br - 1e-9: base = base + br * np.floor((p - base) / br + 1e-9); rich = 1; b += 1
        elif rich <= 0 and p <= base - br + 1e-9: base = base - br * np.floor((base - p) / br + 1e-9); rich = -1; b += 1
        elif rich == 1 and p <= base - 2 * br + 1e-9: base = base - br * np.floor((base - p) / br + 1e-9); rich = -1; b += 1
        elif rich == -1 and p >= base + 2 * br - 1e-9: base = base + br * np.floor((p - base) / br + 1e-9); rich = 1; b += 1
    return ci
def kerzen_ci(x, ci):
    t = x.t.to_numpy(np.int64); p = x.price.to_numpy(); z = x["size"].to_numpy(); sg = np.where(x.side.to_numpy() == "B", 1, -1)
    nC = int(ci[-1]) + 1; pmin = p.min(); li = np.round((p - pmin) / TK).astype(np.int64); K = int(li.max()) + 1
    vol = np.bincount(ci * K + li, z, nC * K).reshape(nC, K); dl = np.bincount(ci * K + li, z * sg, nC * K).reshape(nC, K)
    first = np.searchsorted(ci, np.arange(nC)); last = np.r_[first[1:], len(ci)] - 1; ok = (first <= last); ok[-1] = False
    first = np.minimum(first, len(p) - 1); last = np.maximum(last, first)
    O, Cc = p[first], p[last]; H = np.maximum.reduceat(p, first); L = np.minimum.reduceat(p, first)
    lev = pmin + np.arange(K) * TK; poc = lev[vol.argmax(1)]; V = vol.sum(1); D = dl.sum(1); bo, bu = np.maximum(O, Cc), np.minimum(O, Cc)
    du = (dl * (lev[None, :] < bu[:, None])).sum(1); do = (dl * (lev[None, :] > bo[:, None])).sum(1)
    return dict(O=O, H=H, L=L, C=Cc, V=V, D=D, poc=poc, du=du, do=do, ok=ok & (V > 0), ende=t[last] + 1, start=t[first]), t, p
exec("def kerzen_t(" + open("nacht/r346c.py").read().split("def kerzen_t(")[1].split("NT = (")[0])
from footprint import kerzen_ci, kerzen_t, kerzen          # speicherarm, identische Werte (geprueft)
CHARTS = [("Min", n) for n in (1, 2, 3, 5)] + [("Tick", n) for n in (250, 500, 750, 1000, 1500, 2000, 3000)] + [("Range", n) for n in (4, 8, 16)] + [("Renko", n) for n in (4, 8, 16)]
VAR0 = {"1 MNQ 1:3": [3.0], "2 MNQ 1:3": [3.0, 3.0], "4 MNQ 1:3": [3.0] * 4, "2 MNQ 1R+3R": [1.0, 3.0]}
VAR = {f"{t} {n} | {v}": (t, n, zl) for t, n in CHARTS for v, zl in VAR0.items()}
AB = {v: {} for v in VAR}; NTR = {v: 0 for v in VAR}
for tag, f in zip(TAGE, FILES):
    x = pd.read_parquet(f, columns=["price", "size", "side", "t"])
    t930 = int(pd.Timestamp(f"{tag} 09:30", tz="America/New_York").tz_convert("UTC").value // 1_000_000)
    if (x.t >= t930).sum() < 1000: continue
    pxa = x.price.to_numpy(); KC = {}
    for t_, n_ in CHARTS:
        if t_ == "Min": K_, ts, px = kerzen(x, n_, t930); ab = np.ones(len(K_["O"]), bool)
        else:
            ci = (np.arange(len(pxa)) // n_) if t_ == "Tick" else (ci_range(pxa, n_) if t_ == "Range" else ci_renko(pxa, n_))
            K_, ts, px = kerzen_ci(x, ci); ab = K_["start"] >= t930
            if t_ == "Tick": K_["ok"][-1] = (len(pxa) % n_) == 0
        sg = [(k, d) for k, d in signale2(K_, 0.05, "B") if ab[k] and k + 1 < len(K_["O"])]
        a_ = (auftraege(K_, sg, 1, n_) if t_ == "Min" else auftraege_t(K_, sg, 1)) if sg else None
        for v0, zl in VAR0.items():
            v = f"{t_} {n_} | {v0}"; p_ = t_min = 0.0
            if sg:
                r_, rk = handel_r(ts, px, a_[0], a_[1], 1, a_[2], a_[3], np.array(zl), a_[4], t930 + 90 * 60000, 1.24)
                cum = 0.0
                for pp, rr in zip(r_, rk): t_min = min(t_min, cum - rr); cum += pp
                p_ = cum; NTR[v] += len(r_)
            AB[v][tag] = (p_ * 2, min(t_min, p_) * 2)
print("Absorption fertig", flush=True)
# ---- Plan
src = open("nacht/r341.py").read(); exec(src.split("# ---- neue Bausteine")[0])
exec(open("nacht/r285.py").read().split("R = [pfad")[0].replace('exec(open("nacht/r240.py").read().split("P_ = PAR[")[0])', ""))
pe_all, te_all, _ = konto_ex(sum(ROWS.values(), [])); pf_all, tf_all, _ = konto_ex(sum((ROWS_F[c] if c in ROWS_F else ROWS[c] for c in ROWS), []))
TA = list(TAGE_); tick_tage = sorted(set(AB[next(iter(VAR))]))
TT = [t for t in TA if tick_tage[0] <= t <= tick_tage[-1]]; ix = [TA.index(t) for t in TT]; n = len(TT)
DTT = pd.to_datetime(pd.Series(TT)).to_numpy()
def lucid_kurz(pe, te, pf_, tf_):
    out = []
    for s in range(n - 30):
        k = s; geb = 0.0; ok = False; tage_ev = 0
        while k < n:
            geb += 150; bal = peak = 0.0; tg = 0; mx = 0.0; ok = False; k0 = k
            while k < n:
                if bal + te[k] <= peak - 2000: k += 1; break
                bal += pe[k]; peak = max(peak, bal); k += 1
                if pe[k - 1] != 0: tg += 1; mx = max(mx, pe[k - 1])
                if bal >= 3000 and tg >= 2 and mx <= 0.5 * bal: ok = True; break
            if ok: tage_ev = k - s; break
        if not ok: out.append((0, 0, 0, -geb, np.nan, np.nan)); continue
        bal = peak = 0.0; gt = 0; zyk = 0.0; aus = []; f0 = k
        while k < n and len(aus) < 5:
            if bal + tf_[k] <= min(peak - 2000, 100.0): k += 1; break
            bal += pf_[k]; zyk += pf_[k]; peak = max(peak, bal); gt += pf_[k] >= 150; k += 1
            if gt >= 5 and zyk > 0 and 0.5 * bal >= 500: b_ = min(0.5 * bal, 2000.0); aus.append((k - 1, 0.9 * b_)); bal -= b_; gt = 0; zyk = 0.0
        out.append((1, len(aus) > 0, len(aus), sum(b for _, b in aus) - geb, tage_ev, (aus[0][0] - s) if aus else np.nan))
    o = np.array(out, float)
    return dict(Eval_bestanden=f"{o[:, 0].mean():.0%}", Handelstage_bis_Eval=np.nanmedian(o[:, 4]), erste_Ausz=f"{o[:, 1].mean():.0%}", Handelstage_bis_1_Ausz=np.nanmedian(o[:, 5]),
                Auszahlungen=round(o[:, 2].mean(), 2), Netto_Median=round(np.median(o[:, 3])), Netto_25=round(np.percentile(o[:, 3], 25)), Netto_Mittel=round(o[:, 3].mean()))
def reihe(v):
    return np.array([AB[v].get(t, (0, 0))[0] for t in TT]), np.array([AB[v].get(t, (0, 0))[1] for t in TT])
rows = []
P_e, T_e, P_f, T_f = pe_all[ix], te_all[ix], pf_all[ix], tf_all[ix]
def zeile(name, pe, te, pf_, tf_, ntr):
    z = dict(Variante=name, Zeitraum=f"{TT[0]} bis {TT[-1]}", Trades_je_Tag=round(ntr / n, 2), PnL_je_Tag=round(pe.mean()), schlechtester_Tag=round(te.min()))
    z.update(lucid_kurz(pe, te, pf_, tf_)); print(z, flush=True); rows.append(z)
nplan = sum(1 for c in ROWS for r in ROWS[c] if tick_tage[0] <= r[1] <= tick_tage[-1])
zeile("Plan allein (Eval voll, Funded L1 P1)", P_e, T_e, P_f, T_f, nplan)
for v in VAR:
    a_p, a_t = reihe(v)
    zeile(f"Absorption allein {v}", a_p, a_t, a_p, a_t, NTR[v])
for v in VAR:
    a_p, a_t = reihe(v)
    zeile(f"Plan + Absorption {v}", P_e + a_p, T_e + a_t, P_f + a_p, T_f + a_t, nplan + NTR[v])
R = pd.DataFrame(rows); R.to_csv("nacht/r351b_lucid_alle_charts.csv", index=False); pd.set_option("display.width", 400); print(R.to_string(index=False))
