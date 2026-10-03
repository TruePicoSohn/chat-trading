# Runde 348b: TEILGEWINNE auf ALLEN Charts (Nutzer: nicht nur 500t/2m): Minuten 1-15, Tick 250-3000, Range 4-24, Renko 4-16 (Nutzer handelt MNQ, mehrere Kontrakte, Teilprofit). Absorptions-Setup aus r346/346b auf echten MNQ-Ticks (Footprint = MNQ, passt zum Nutzer-Chart).
# Signal: Docht-Delta >= 5 %, POC unter Koerper, Delta-Divergenz, Bestaetigung ueber Signal-Schluss, Kill Zone 09:30-11:00. Kerzen 1/2/3 Min. Einstieg E2 / E3, Stop 3 Ticks hinter Tief/POC.
# Ausstieg in Stufen: jeder Kontrakt hat sein eigenes Ziel (Vielfaches des Risikos); optional Stop auf Einstand nach dem 1. Ziel. MNQ-Kosten 1,24 Pkt je Kontrakt und Runde, Stop -1 Tick.
import sys; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
exec(open("nacht/r346b.py").read().split("FEN = {")[0])
exec("def kerzen_t(" + open("nacht/r346c.py").read().split("def kerzen_t(")[1].split("NT = (")[0])          # Tick-Kerzen + auftraege_t
@numba.njit
def handel_teil(ts, px, t_sig, dr, art, lvl, sl, ziele, be, gueltig, t_ende, kom):
    nz = len(ziele); res = np.empty(len(t_sig)); te = np.empty(len(t_sig), np.int64); k = 0; frei = 0
    for q in range(len(t_sig)):
        if t_sig[q] < frei or t_sig[q] >= t_ende: continue
        a = np.searchsorted(ts, t_sig[q]); d = dr[q]; e = np.nan; m = a
        while m < len(ts) and ts[m] < t_sig[q] + gueltig[q]:
            p = px[m]
            if art == 2: e = p + d * TK; break
            if (d == 1 and p >= lvl[q]) or (d == -1 and p <= lvl[q]): e = max(p, lvl[q]) + TK if d == 1 else min(p, lvl[q]) - TK; break
            m += 1
        if np.isnan(e): continue
        risk = (e - sl[q]) * d
        if risk < 2 * TK: continue
        stp = sl[q]; offen = np.ones(nz, np.bool_); pnl = 0.0; m += 1; erstes = False
        while m < len(ts) and offen.any():
            p = px[m]
            if (d == 1 and p <= stp) or (d == -1 and p >= stp):
                x = (min(p, stp) if d == 1 else max(p, stp)) - d * TK
                for z in range(nz):
                    if offen[z]: pnl += (x - e) * d - kom; offen[z] = False
                break
            for z in range(nz):
                zl = e + d * ziele[z] * risk
                if offen[z] and ((d == 1 and p >= zl + TK) or (d == -1 and p <= zl - TK)):
                    pnl += ziele[z] * risk - kom; offen[z] = False
                    if be and not erstes: erstes = True; stp = e + d * kom / 2       # Einstand (Gebuehr gedeckt)
            m += 1
        if offen.any():
            x = px[len(px) - 1] - d * TK
            for z in range(nz):
                if offen[z]: pnl += (x - e) * d - kom
            m = len(ts) - 1
        res[k] = pnl; te[k] = ts[min(m, len(ts) - 1)]; frei = te[k] + 1; k += 1
    return res[:k], te[:k]
PLAENE = {"1 MNQ, Ziel 1:3 (Referenz)": ([3.0], False), "1 MNQ, Ziel 1:2": ([2.0], False), "2 MNQ: 1R + 3R": ([1.0, 3.0], False), "2 MNQ: 1R + 3R, danach Einstand": ([1.0, 3.0], True),
          "2 MNQ: 2R + 4R": ([2.0, 4.0], False), "2 MNQ: 2R + 4R, danach Einstand": ([2.0, 4.0], True), "3 MNQ: 1R + 2R + 3R": ([1.0, 2.0, 3.0], False),
          "3 MNQ: 1R + 2R + 3R, danach Einstand": ([1.0, 2.0, 3.0], True), "3 MNQ: 1R + 3R + 3R, danach Einstand": ([1.0, 3.0, 3.0], True),
          "4 MNQ: 1R + 2R + 3R + 4R": ([1.0, 2.0, 3.0, 4.0], False), "4 MNQ: 1R + 2R + 3R + 4R, danach Einstand": ([1.0, 2.0, 3.0, 4.0], True),
          "4 MNQ: 1R + 1R + 3R + 5R, danach Einstand": ([1.0, 1.0, 3.0, 5.0], True)}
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
from footprint import kerzen_ci, kerzen_t, kerzen          # speicherarm, identische Werte (geprueft)
CHARTS = [("Min", n) for n in (1, 2, 3, 5, 10, 15)] + [("Tick", n) for n in (250, 500, 750, 1000, 1500, 2000, 3000)] + [("Range", n) for n in (4, 8, 12, 16, 24)] + [("Renko", n) for n in (4, 8, 12, 16)]
erg = {}; t0 = time.time(); ntage = 0; TI = []
for ti, (tag, f) in enumerate(zip(TAGE, FILES)):
    x = pd.read_parquet(f, columns=["price", "size", "side", "t"])
    t930 = int(pd.Timestamp(f"{tag} 09:30", tz="America/New_York").tz_convert("UTC").value // 1_000_000)
    if (x.t >= t930).sum() < 1000: continue
    ntage += 1; t_ende = t930 + 90 * 60000
    pxa = x.price.to_numpy()
    for typ, n in CHARTS:
        if typ == "Min": K_, ts, px = kerzen(x, n, t930); ab = np.ones(len(K_["O"]), bool)
        else:
            ci = (np.arange(len(pxa)) // n) if typ == "Tick" else (ci_range(pxa, n) if typ == "Range" else ci_renko(pxa, n))
            K_, ts, px = kerzen_ci(x, ci); ab = K_["start"] >= t930
            if typ == "Tick": K_["ok"][-1] = (len(pxa) % n) == 0
        sg = [(k, d) for k, d in signale2(K_, 0.05, "B") if ab[k] and k + 1 < len(K_["O"])]
        if not sg: continue
        for art in (1, 2):
            a_ = auftraege(K_, sg, art, n) if typ == "Min" else auftraege_t(K_, sg, art)
            for pn, (zl, be) in PLAENE.items():
                r_, te = handel_teil(ts, px, a_[0], a_[1], art, a_[2], a_[3], np.array(zl), be, a_[4], t_ende, 1.24)
                if len(r_): erg.setdefault((f"{typ} {n}", art, pn), []).append((ti, r_, len(zl)))
    if ti % 40 == 0: print(tag, f"{time.time() - t0:.0f}s", flush=True)
pf = lambda v: v[v > 0].sum() / max(-v[v < 0].sum(), 1e-9); nT = len(TAGE); nL = int(nT * 2 / 3); rows = []
for (N, art, pn), lst in erg.items():
    ti = np.concatenate([np.full(len(r), t) for t, r, _ in lst]); v = np.concatenate([r for _, r, _ in lst]); nk = lst[0][2]; L_ = ti < nL
    tp = pd.Series(v * 2).groupby(ti).sum().reindex(range(nT)).fillna(0); eq = tp.cumsum()
    rows.append(dict(Kerze=N, Einstieg="E2 Stop ueber Hoch" if art == 1 else "E3 Markt", Plan=pn, Kontrakte=nk, Zeitraum=f"{TAGE[0]} bis {TAGE[-1]}", Trades=len(v), Trades_je_Tag=round(len(v) / ntage, 2),
                     Treffer=round((v > 0).mean(), 2), PF_Lernen=round(pf(v[L_]), 2), PF_Test=round(pf(v[~L_]), 2), PnL_je_Tag=round(tp.sum() / ntage, 1), PnL_je_Tag_je_Kontrakt=round(tp.sum() / ntage / nk, 1),
                     schlechtester_Tag=round(tp.min()), max_Rueckgang=round((eq - eq.cummax()).min())))
R = pd.DataFrame(rows); R.to_csv("nacht/r348b_teilgewinne_alle.csv", index=False)
pd.set_option("display.width", 400); pd.set_option("display.max_rows", 900)
print("Je Chart: bester Plan (PF Lernen) und Referenz 1 MNQ 1:3:")
for c, g in R.groupby("Kerze", sort=False):
    ref = g[g.Plan.str.startswith("1 MNQ, Ziel 1:3")].sort_values("PF_Lernen").iloc[-1]; b_ = g.sort_values("PF_Lernen").iloc[-1]
    print(f"  {c:10s} Ref {ref.Einstieg[:2]} PF {ref.PF_Lernen:.2f}/{ref.PF_Test:.2f} {ref.PnL_je_Tag_je_Kontrakt:+6.1f} $/Tag/Ktr {ref.Trades_je_Tag:5.2f} T/Tag | bester: {b_.Plan[:38]:38s} {b_.Einstieg[:2]} PF {b_.PF_Lernen:.2f}/{b_.PF_Test:.2f} {b_.PnL_je_Tag:+7.1f} $/Tag ({b_.PnL_je_Tag_je_Kontrakt:+.1f}/Ktr)")
print()
pd.set_option("display.width", 400); pd.set_option("display.max_rows", 200); print(R.to_string(index=False))
