# Runde 398: Pruefung des TradingView-Exports des Nutzers (MNQ Renko CHoCH, Renko Traditional 3 Pkt, 1-Min, Laenge 5, Stop 2 Steine, BE 5).
#   Nachbau mit echten MNQ-Ticks 13.09.-24.09.2026, durchgehend (Asien/London/NY), Steine auf Vielfachen der Box verankert (wie TradingView).
#   Modus TV = Fuellung zur Eroeffnung des naechsten Steins (Steinpreis), Stop exakt; Modus ECHT = naechster echter Tick nach Minutenschluss, Stop auf Ticks.
import sys; _s = open("nacht/r392.py").read(); exec(_s[:_s.index('if __name__ == "__main__":')])
@numba.njit
def sim(px, am, box, L, be_st, tv):
    im = minutenschluss(px, am); pm = px[im].copy(); pm[0] = np.round(pm[0] / box) * box     # Anker auf Box-Vielfaches
    Im, D, WL, WH = steine(pm, box, 2); I = im[Im]; nb = len(I)
    H = np.empty(nb); Lo = np.empty(nb); C = np.empty(nb); O = np.empty(nb)
    T = np.empty((nb + 5, 5)); k = 0                                     # Einstiegsminute, Richtung, Einstieg, Ausstieg, Ausstiegsart(0 Stop/BE,1 CHoCH,2 Ende)
    lvl = pm[0]; leg = -1; top = np.nan; top_x = True; bot = np.nan; bot_x = True; bias = 0; pend = 0
    pos = 0; e = 0.0; stp = 0.0; e_m = 0; j = 0; i_last = 0
    for i in range(len(px)):
        p = px[i]
        if not tv:
            if pend != 0:
                if pos == -pend: T[k, 0] = e_m; T[k, 1] = pos; T[k, 2] = e; T[k, 3] = p - pos * TK; T[k, 4] = 1; k += 1; pos = 0
                if pos == 0: pos = pend; e = p + pend * TK; e_m = am[i]; stp = e - pend * 2 * box
                pend = 0
            if pos != 0 and (p - e) * pos >= be_st * box: stp = max(stp, e) if pos == 1 else min(stp, e)
            if pos != 0 and ((pos == 1 and p <= stp) or (pos == -1 and p >= stp)):
                T[k, 0] = e_m; T[k, 1] = pos; T[k, 2] = e; T[k, 3] = (min(p, stp) if pos == 1 else max(p, stp)) - pos * TK; T[k, 4] = 0; k += 1; pos = 0
        while j < nb and I[j] == i:
            step = box if (j == 0 or D[j] == D[j - 1]) else 2 * box; lvl += D[j] * step
            C[j] = lvl; O[j] = lvl - D[j] * box; H[j] = max(O[j], lvl); Lo[j] = min(O[j], lvl)
            if tv:
                if pend != 0:
                    if pos == -pend: T[k, 0] = e_m; T[k, 1] = pos; T[k, 2] = e; T[k, 3] = O[j] - pos * TK; T[k, 4] = 1; k += 1; pos = 0
                    if pos == 0: pos = pend; e = O[j] + pend * TK; e_m = am[i]; stp = e - pend * 2 * box
                    pend = 0
                if pos != 0:
                    if (H[j] - e if pos == 1 else e - Lo[j]) >= be_st * box: stp = max(stp, e) if pos == 1 else min(stp, e)
                    if (pos == 1 and Lo[j] <= stp) or (pos == -1 and H[j] >= stp):
                        T[k, 0] = e_m; T[k, 1] = pos; T[k, 2] = e; T[k, 3] = stp - pos * TK; T[k, 4] = 0; k += 1; pos = 0
            if j >= L:
                hh = H[j - L + 1:j + 1].max(); ll = Lo[j - L + 1:j + 1].min(); nl = leg
                if H[j - L] > hh: nl = 0
                elif Lo[j - L] < ll: nl = 1
                if nl != leg:
                    if nl == 0: top = H[j - L]; top_x = False
                    else: bot = Lo[j - L]; bot_x = False
                    leg = nl
            if j >= 1 and not top_x and C[j] > top and C[j - 1] <= top:
                top_x = True
                if bias == -1: pend = 1
                bias = 1
            if j >= 1 and not bot_x and C[j] < bot and C[j - 1] >= bot:
                bot_x = True
                if bias == 1: pend = -1
                bias = -1
            j += 1
        i_last = i
    if pos != 0: T[k, 0] = e_m; T[k, 1] = pos; T[k, 2] = e; T[k, 3] = px[i_last]; T[k, 4] = 2; k += 1
    return T[:k]
if __name__ == "__main__":
    tage = [t for t in pd.bdate_range("2026-09-14", "2026-09-24").strftime("%Y-%m-%d")]
    P_, M_ = [], []
    for tg in tage:
        r = lade_tag(tg)
        if r is None: print("fehlt", tg); continue
        pxi, mi = r; d0 = (pd.Timestamp(tg) - pd.Timestamp("2026-09-14")).days
        P_.append(pxi.astype(np.float64) * TK); M_.append(mi.astype(np.int64) + d0 * 1440)
    px = np.concatenate(P_); am = np.concatenate(M_)
    def zeit(m): return pd.Timestamp("2026-09-14") + pd.Timedelta(minutes=int(m))
    tv = pd.read_csv("nacht/tv_export/tv_trades_aufbereitet.csv", parse_dates=["zeit"]); tv = tv[tv.zeit < "2026-09-24 16:00"]
    pt = tv.pkt * 2 - 1.0
    rows = [dict(Version="TradingView-Export (Nutzer)", Trades=len(tv), Winrate=f"{(pt > 0).mean():.0%}", PF=round(pt[pt > 0].sum() / -pt[pt <= 0].sum(), 2), Summe_1MNQ=round(pt.sum()), Pkt_je_Trade=round(tv.pkt.mean(), 2))]
    out = {}
    for nm, m in (("Nachbau TradingView-Fuellung", True), ("Nachbau ECHTE Fuellung", False)):
        T = sim(px, am, 3.0, 5, 5.0, m); pk = (T[:, 3] - T[:, 2]) * T[:, 1]; pp = pk * 2 - 1.0; out[nm] = T
        rows.append(dict(Version=nm, Trades=len(T), Winrate=f"{(pp > 0).mean():.0%}", PF=round(pp[pp > 0].sum() / -pp[pp <= 0].sum(), 2), Summe_1MNQ=round(pp.sum()), Pkt_je_Trade=round(pk.mean(), 2)))
    R = pd.DataFrame(rows); pd.set_option("display.width", 200); print(R.to_string(index=False))
    # Abgleich: wie viele TV-Einstiege findet der Nachbau (gleiche Minute +-1, gleiche Richtung, gleicher Preis)?
    A = out["Nachbau TradingView-Fuellung"]; nb_ = pd.DataFrame({"zeit": [zeit(m) for m in A[:, 0]], "dir": A[:, 1].astype(int), "ein": A[:, 2]})
    tr = 0; tp = 0
    for _, r in tv.iterrows():
        q = nb_[(abs((nb_.zeit - r.zeit).dt.total_seconds()) <= 60) & (nb_.dir == r.dir)]
        if len(q): tr += 1; tp += int((abs(q.ein - r.ein) < 0.01).any())
    print(f"\nAbgleich: {tr} von {len(tv)} TradingView-Einstiegen im Nachbau gefunden (+-1 Min, gleiche Richtung), davon {tp} zum exakt gleichen Preis")
    E = out["Nachbau ECHTE Fuellung"]; Tt = out["Nachbau TradingView-Fuellung"]
    print("\nBeispiele (erste 10 Einstiege): Zeit NY | Richtung | TradingView-Preis | echter Preis beim Signal")
    ee = pd.DataFrame({"zeit": [zeit(m) for m in E[:, 0]], "dir": E[:, 1].astype(int), "ein": E[:, 2]})
    for _, r in tv.head(10).iterrows():
        q = ee[(ee.zeit >= r.zeit - pd.Timedelta(minutes=2)) & (ee.zeit <= r.zeit + pd.Timedelta(minutes=2)) & (ee.dir == r.dir)]
        print(r.zeit, "LONG " if r.dir == 1 else "SHORT", f"{r.ein:10.2f}", f"{q.ein.iloc[0]:10.2f}" if len(q) else "   -")
    R.to_csv("nacht/r398_tv_export_pruefung.csv", index=False)
