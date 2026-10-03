# Runde 348c: TEILGEWINN-VARIANTEN DES NUTZERS: (a) 2 Lots, 1 Lot bei der HAELFTE des Ziels (1,5R), 2. Lot am Ziel 3R (mit/ohne Einstand)
# (b) 1 Lot am Ziel 3R, 2. Lot LAEUFT WEITER (Runner): nach 3R Stop auf Einstand / auf +1R / Nachziehen 1R hinter Bestkurs; Runner-Ziel 5R, 6R oder offen (bis 12:00 flat).
# Absorption-Setup wie r348 (Kill Zone, E2 Stop ueber Hoch, Stop 3 Ticks unter Tief), echte MNQ-Ticks 09/2025-09/2026, MNQ-Kosten 1,24 Pkt je Kontrakt.
import sys; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
exec(open("nacht/r346b.py").read().split("FEN = {")[0])
from footprint import kerzen, kerzen_t
exec("def auftraege_t(" + open("nacht/r346c.py").read().split("def auftraege_t(")[1].split("NT = (")[0])
@numba.njit
def handel_runner(ts, px, t_sig, dr, lvl, sl, z1, z2, nach_modus, gueltig, t_ende, kom):
    """2 Lots: Lot1 Ziel z1 (R), Lot2 Ziel z2 (R, 0 = offen). Nach Lot1-Ziel: nach_modus 0 Stop bleibt, 1 Einstand, 2 Stop auf +1R, 3 Nachziehen 1R hinter Bestkurs."""
    res = np.empty(len(t_sig)); k = 0; frei = 0
    for q in range(len(t_sig)):
        if t_sig[q] < frei or t_sig[q] >= t_ende: continue
        a = np.searchsorted(ts, t_sig[q]); d = dr[q]; e = np.nan; m = a
        while m < len(ts) and ts[m] < t_sig[q] + gueltig[q]:
            p = px[m]
            if (d == 1 and p >= lvl[q]) or (d == -1 and p <= lvl[q]): e = max(p, lvl[q]) + TK if d == 1 else min(p, lvl[q]) - TK; break
            m += 1
        if np.isnan(e): continue
        r = (e - sl[q]) * d
        if r < 2 * TK: continue
        stp = sl[q]; o1 = True; o2 = True; pnl = 0.0; best = e; m += 1
        while m < len(ts) and (o1 or o2):
            p = px[m]
            if (d == 1 and p <= stp) or (d == -1 and p >= stp):
                x = (min(p, stp) if d == 1 else max(p, stp)) - d * TK
                if o1: pnl += (x - e) * d - kom; o1 = False
                if o2: pnl += (x - e) * d - kom; o2 = False
                break
            if o1 and ((d == 1 and p >= e + d * z1 * r + TK) or (d == -1 and p <= e + d * z1 * r - TK)):
                pnl += z1 * r - kom; o1 = False
                if nach_modus == 1: stp = e + d * kom / 2
                elif nach_modus == 2: stp = e + d * r
            if o2 and z2 > 0 and ((d == 1 and p >= e + d * z2 * r + TK) or (d == -1 and p <= e + d * z2 * r - TK)): pnl += z2 * r - kom; o2 = False
            if not o1 and nach_modus == 3:
                best = max(best, p) if d == 1 else min(best, p); ns = best - d * r
                if (ns - stp) * d > 0: stp = ns
            m += 1
        if o1 or o2:
            x = px[len(px) - 1] - d * TK
            if o1: pnl += (x - e) * d - kom
            if o2: pnl += (x - e) * d - kom
            m = len(ts) - 1
        res[k] = pnl; frei = ts[min(m, len(ts) - 1)] + 1; k += 1
    return res[:k]
PL = {"Referenz: 1 Lot 1:3": None,
      "2 Lots beide am Ziel 3R": (3.0, 3.0, 0), "2 Lots: Haelfte 1,5R + Ziel 3R": (1.5, 3.0, 0), "2 Lots: Haelfte 1,5R + Ziel 3R, danach Einstand": (1.5, 3.0, 1),
      "2 Lots: Ziel 3R + Runner 5R, Einstand": (3.0, 5.0, 1), "2 Lots: Ziel 3R + Runner 6R, Einstand": (3.0, 6.0, 1), "2 Lots: Ziel 3R + Runner 6R, Stop +1R": (3.0, 6.0, 2),
      "2 Lots: Ziel 3R + Runner offen, Stop +1R": (3.0, 0.0, 2), "2 Lots: Ziel 3R + Runner offen, Nachziehen 1R": (3.0, 0.0, 3), "2 Lots: Ziel 3R + Runner 6R, Nachziehen 1R": (3.0, 6.0, 3),
      "2 Lots: Ziel 2R + Runner offen, Nachziehen 1R": (2.0, 0.0, 3)}
CH = [("Min", 2), ("Min", 1), ("Tick", 500)]; erg = {}; ntage = 0
for ti, (tag, f) in enumerate(zip(TAGE, FILES)):
    x = pd.read_parquet(f, columns=["price", "size", "side", "t"])
    t930 = int(pd.Timestamp(f"{tag} 09:30", tz="America/New_York").tz_convert("UTC").value // 1_000_000)
    if (x.t >= t930).sum() < 1000: continue
    ntage += 1
    for typ, n in CH:
        if typ == "Min": K_, ts, px = kerzen(x, n, t930); ab = np.ones(len(K_["O"]), bool)
        else: K_, ts, px = kerzen_t(x, n); ab = K_["start"] >= t930
        sg = [(k, d) for k, d in signale2(K_, 0.05, "B") if ab[k] and k + 1 < len(K_["O"])]
        if not sg: continue
        a_ = auftraege(K_, sg, 1, n) if typ == "Min" else auftraege_t(K_, sg, 1)
        for pn, cfg in PL.items():
            z1, z2, nm = (3.0, 3.0, 0) if cfg is None else cfg
            r_ = handel_runner(ts, px, a_[0], a_[1], a_[2], a_[3], z1, z2, nm, a_[4], t930 + 90 * 60000, 1.24)
            if cfg is None: r_ = r_ / 2
            erg.setdefault((f"{typ} {n}", pn), []).append((ti, r_))
    if ti % 60 == 0: print(tag, flush=True)
pf = lambda v: v[v > 0].sum() / max(-v[v < 0].sum(), 1e-9); nT = len(TAGE); nL = int(nT * 2 / 3); rows = []
for (c, pn), lst in erg.items():
    ti = np.concatenate([np.full(len(r), t) for t, r in lst]); v = np.concatenate([r for _, r in lst]); L_ = ti < nL
    tp = pd.Series(v * 2).groupby(ti).sum().reindex(range(nT)).fillna(0); eq = tp.cumsum(); nk = 1 if pn.startswith("Referenz") else 2
    rows.append(dict(Chart=c, Plan=pn, Lots=nk, Zeitraum=f"{TAGE[0]} bis {TAGE[-1]}", Trades=len(v), Trades_je_Tag=round(len(v) / ntage, 2), Treffer=round((v > 0).mean(), 2),
                     PF_Lernen=round(pf(v[L_]), 2), PF_Test=round(pf(v[~L_]), 2), PnL_je_Tag=round(tp.sum() / ntage, 1), PnL_je_Tag_je_Lot=round(tp.sum() / ntage / nk, 1),
                     schlechtester_Tag=round(tp.min()), max_Rueckgang=round((eq - eq.cummax()).min())))
R = pd.DataFrame(rows); R.to_csv("nacht/r348c_runner.csv", index=False); pd.set_option("display.width", 400); pd.set_option("display.max_rows", 100); print(R.to_string(index=False))
