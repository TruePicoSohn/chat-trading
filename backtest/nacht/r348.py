# Runde 348: TEILGEWINNE auf 500-TICK-KERZEN (Nutzer-Chart; 2-Min als Vergleich) (Nutzer handelt MNQ, mehrere Kontrakte, Teilprofit). Absorptions-Setup aus r346/346b auf echten MNQ-Ticks (Footprint = MNQ, passt zum Nutzer-Chart).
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
erg = {}; t0 = time.time(); ntage = 0; TI = []
for ti, (tag, f) in enumerate(zip(TAGE, FILES)):
    x = pd.read_parquet(f, columns=["price", "size", "side", "t"])
    t930 = int(pd.Timestamp(f"{tag} 09:30", tz="America/New_York").tz_convert("UTC").value // 1_000_000)
    if (x.t >= t930).sum() < 1000: continue
    ntage += 1; t_ende = t930 + 90 * 60000
    for N in ("500t", 2):
        if N == "500t":
            K_, ts, px = kerzen_t(x, 500); ab = K_["start"] >= t930; sg = [(k, d) for k, d in signale2(K_, 0.05, "B") if ab[k] and k + 1 < len(K_["O"])]
        else:
            K_, ts, px = kerzen(x, N, t930); sg = signale2(K_, 0.05, "B")
        if not sg: continue
        for art in (1, 2):
            a_ = auftraege_t(K_, sg, art) if N == "500t" else auftraege(K_, sg, art, N)
            for pn, (zl, be) in PLAENE.items():
                r_, te = handel_teil(ts, px, a_[0], a_[1], art, a_[2], a_[3], np.array(zl), be, a_[4], t_ende, 1.24)
                if len(r_): erg.setdefault((N, art, pn), []).append((ti, r_, len(zl)))
    if ti % 40 == 0: print(tag, f"{time.time() - t0:.0f}s", flush=True)
pf = lambda v: v[v > 0].sum() / max(-v[v < 0].sum(), 1e-9); nT = len(TAGE); nL = int(nT * 2 / 3); rows = []
for (N, art, pn), lst in erg.items():
    ti = np.concatenate([np.full(len(r), t) for t, r, _ in lst]); v = np.concatenate([r for _, r, _ in lst]); nk = lst[0][2]; L_ = ti < nL
    tp = pd.Series(v * 2).groupby(ti).sum().reindex(range(nT)).fillna(0); eq = tp.cumsum()
    rows.append(dict(Kerze=(N if isinstance(N, str) else f"{N}m"), Einstieg="E2 Stop ueber Hoch" if art == 1 else "E3 Markt", Plan=pn, Kontrakte=nk, Zeitraum=f"{TAGE[0]} bis {TAGE[-1]}", Trades=len(v), Trades_je_Tag=round(len(v) / ntage, 2),
                     Treffer=round((v > 0).mean(), 2), PF_Lernen=round(pf(v[L_]), 2), PF_Test=round(pf(v[~L_]), 2), PnL_je_Tag=round(tp.sum() / ntage, 1), PnL_je_Tag_je_Kontrakt=round(tp.sum() / ntage / nk, 1),
                     schlechtester_Tag=round(tp.min()), max_Rueckgang=round((eq - eq.cummax()).min())))
R = pd.DataFrame(rows).sort_values(["Kerze", "Einstieg", "Kontrakte"]); R.to_csv("nacht/r348_teilgewinne.csv", index=False)
pd.set_option("display.width", 400); pd.set_option("display.max_rows", 200); print(R.to_string(index=False))
