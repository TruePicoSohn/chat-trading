# Runde 304 (Nacht-Zyklus 1): 100 BENANNTE SETUPS aus Buechern/Papern (Crabel, Raschke/Connors, Larry Williams, Connors-Kurzfrist, Dalton/Market Profile,
# Sitzungs-Muster, Statistik/Regime, Kim-Hansen Viertelstunden-Effekt 2026, Mesfin MNQ 2026) auf MNQ (09:30-16:00, flat 16:00) und BTC (Binance 24/7, Start 13:30 UTC).
# Kreuz und quer: (1) jedes Setup allein x 4 Ausstiege, (2) x 12 Tages-Filter (hoehere Zeitebene, zustimmend/gegen), (3) alle PAARE (beide Setups gleiche Richtung
# am selben Tag, Einstieg beim spaeteren). Kontrolle: Muenze (gleiche Einstiege, zufaellige Richtung). Lernen <=2023 | Pruefen 2024-25 | Test 2026.
import sys, itertools; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
from rahmen304 import *
t0 = time.time()

def setups(X):
    O, H, L, C, V = X["O"], X["H"], X["L"], X["C"], X["V"]; D = X["D"]; S, M = C.shape; r0, e = X["r0"], X["end"]
    j = np.arange(M)[None, :]
    a = D.atr.to_numpy(); po, ph, pl, pc = (D[k].shift(1).to_numpy() for k in "ohlc"); ppc = D.c.shift(2).to_numpy()
    rng_ = (D.h - D.l); prr = rng_.shift(1).to_numpy(); ro = D.ro.to_numpy()
    rs = lambda s_, n: s_.rolling(n).max().shift(1).to_numpy(); rmn = lambda s_, n: s_.rolling(n).min().shift(1).to_numpy()
    cs = D.c
    # laufendes Hoch/Tief ab r0 (inkl. aktueller Minute)
    Hc = np.where(j >= r0, H, -np.inf); Lc = np.where(j >= r0, L, np.inf)
    runH = np.maximum.accumulate(Hc, 1); runL = np.minimum.accumulate(Lc, 1)
    def box(lo, hi):
        return H[:, lo:hi].max(1), L[:, lo:hi].min(1)
    def bruch(hoch, tief, lo, hi, schluss=True):
        """erster Schluss ueber hoch (long) / unter tief (short) in [lo,hi): fruehere Seite gewinnt"""
        up = erste(C > hoch[:, None], lo, hi); dn = erste(C < tief[:, None], lo, hi)
        ent = np.where((up >= 0) & ((dn < 0) | (up <= dn)), up, np.where(dn >= 0, dn, -1))
        dr = np.where(ent < 0, 0, np.where(ent == up, 1, -1)); return ent, dr
    def zurueck(level_tief, level_hoch, lo, hi):
        """Fehlausbruch: Tief unter level_tief und danach Schluss wieder darueber -> long; spiegelbildlich short"""
        u1 = erste(L < level_tief[:, None], lo, hi); d1 = erste(H > level_hoch[:, None], lo, hi)
        u2 = erste((C > level_tief[:, None]) & (j > np.where(u1 < 0, M, u1)[:, None]), lo, hi)
        d2 = erste((C < level_hoch[:, None]) & (j > np.where(d1 < 0, M, d1)[:, None]), lo, hi)
        ent = np.where((u2 >= 0) & ((d2 < 0) | (u2 <= d2)), u2, np.where(d2 >= 0, d2, -1))
        dr = np.where(ent < 0, 0, np.where(ent == u2, 1, -1)); return ent, dr
    bei = lambda idx, cond, d: (np.where(cond, idx, -1), np.where(cond, d, 0))
    vollR = r0 + 15                                          # Standard-Ende frueher Einstiege
    T = {}
    # ---------------- Crabel
    stretch = pd.Series(np.minimum(D.h - D.o, D.o - D.l)).rolling(10).mean().shift(1).to_numpy()
    orb_s = bruch(ro + stretch, ro - stretch, r0, e - 30)
    nr4 = (rng_ <= rng_.rolling(4).min()).shift(1).to_numpy(bool); nr7 = (rng_ <= rng_.rolling(7).min()).shift(1).to_numpy(bool)
    inside = ((D.h < D.h.shift(1)) & (D.l > D.l.shift(1))).shift(1).to_numpy(bool); wr7 = (rng_ >= rng_.rolling(7).max()).shift(1).to_numpy(bool)
    nr2 = ((rng_ < rng_.shift(1)) & (rng_.shift(1) < rng_.shift(2))).shift(1).to_numpy(bool)
    T["Crabel ORB-Stretch"] = orb_s
    for nm, m in (("NR4", nr4), ("NR7", nr7), ("ID/NR4", inside & nr4), ("2-Bar-NR", nr2), ("Innentag", inside)): T[f"Crabel ORB-Stretch nach {nm}"] = (np.where(m, orb_s[0], -1), np.where(m, orb_s[1], 0))
    T["Crabel WR7 -> ORB-Stretch Fade"] = (np.where(wr7, orb_s[0], -1), np.where(wr7, -orb_s[1], 0))
    down3 = (cs < cs.shift(1)).rolling(3).sum().shift(1).to_numpy() == 3
    T["Crabel 3 Abwaertstage -> Long ueber Stretch"] = (np.where(down3 & (orb_s[1] > 0), orb_s[0], -1), np.where(down3 & (orb_s[1] > 0), 1, 0))
    for mins in (5, 15, 30, 60):
        bh, bl = box(r0, r0 + mins); T[f"ORB {mins} Min"] = bruch(bh, bl, r0 + mins, e - 30)
    bh60, bl60 = box(r0, r0 + 60); ib = bh60 - bl60
    T["IB-Ausbruch nur schmale IB (<0,5 ATR)"] = tuple(np.where(ib < 0.5 * a, x, y) for x, y in zip(T["ORB 60 Min"], (-np.ones(S, int), np.zeros(S, int))))
    fb = zurueck(bl60, bh60, r0 + 60, e - 30); T["IB-Fehlausbruch zurueck (Fade)"] = fb
    T["IB breit (>1 ATR) -> Ausbruch faden"] = (np.where(ib > a, T["ORB 60 Min"][0], -1), np.where(ib > a, -T["ORB 60 Min"][1], 0))
    # ---------------- Raschke / Connors (Street Smarts)
    low20 = rmn(D.l, 20); high20 = rs(D.h, 20)
    T["Turtle Soup (20-Tage-Fehlausbruch)"] = zurueck(low20, high20, r0, e - 30)
    T["Turtle Soup +1 (Vortag neues 20T-Extrem)"] = zurueck(np.where(pl <= rmn(D.l, 21) + 1e-9, pl, -np.inf), np.where(ph >= rs(D.h, 21) - 1e-9, ph, np.inf), r0, e - 30)
    pos = ((D.c - D.l) / (D.h - D.l)); opos = ((D.o - D.l) / (D.h - D.l))
    lang = ((opos >= 0.8) & (pos <= 0.2)).shift(1).to_numpy(bool); kurz = ((opos <= 0.2) & (pos >= 0.8)).shift(1).to_numpy(bool)
    z80 = zurueck(np.where(lang, pl, -np.inf), np.where(kurz, ph, np.inf), r0, e - 30); T["80-20"] = z80
    roc1 = cs.diff(); import talib
    rsi3 = pd.Series(talib.RSI(roc1.fillna(0).to_numpy(), 3), index=D.index).shift(1).to_numpy()
    fh_up = erste(C > bh60[:, None], r0 + 60, e - 30); fh_dn = erste(C < bl60[:, None], r0 + 60, e - 30)
    T["Momentum Pinball"] = (np.where(rsi3 < 30, fh_up, np.where(rsi3 > 70, fh_dn, -1)), np.where((rsi3 < 30) & (fh_up >= 0), 1, np.where((rsi3 > 70) & (fh_dn >= 0), -1, 0)))
    roc2 = (cs - cs.shift(2)); sw = (np.sign(roc2) != np.sign(roc2.shift(1))).shift(1).to_numpy(bool); dsw = np.sign(roc2).shift(1).to_numpy()
    T["2-Perioden-ROC Wende -> Erste Stunde in Richtung"] = (np.where(sw & (dsw > 0), fh_up, np.where(sw & (dsw < 0), fh_dn, -1)), np.where(sw & (dsw > 0) & (fh_up >= 0), 1, np.where(sw & (dsw < 0) & (fh_dn >= 0), -1, 0)))
    osc = cs.rolling(3).mean() - cs.rolling(10).mean(); sig = osc.rolling(16).mean()
    anti_l = ((sig.diff() > 0) & (osc.diff() > 0) & (osc.diff().shift(1) < 0) & (osc.diff().shift(2) < 0)).shift(1).to_numpy(bool)
    anti_s = ((sig.diff() < 0) & (osc.diff() < 0) & (osc.diff().shift(1) > 0) & (osc.diff().shift(2) > 0)).shift(1).to_numpy(bool)
    T["The Anti (3-10)"] = (np.where(anti_l | anti_s, r0, -1), np.where(anti_l, 1, np.where(anti_s, -1, 0)))
    adx = pd.Series(talib.ADX(D.h.to_numpy(), D.l.to_numpy(), D.c.to_numpy(), 14), index=D.index).shift(1).to_numpy()
    pdi = pd.Series(talib.PLUS_DI(D.h.to_numpy(), D.l.to_numpy(), D.c.to_numpy(), 14)).shift(1).to_numpy(); mdi = pd.Series(talib.MINUS_DI(D.h.to_numpy(), D.l.to_numpy(), D.c.to_numpy(), 14)).shift(1).to_numpy()
    ema20 = cs.ewm(span=20, adjust=False).mean(); pe20 = ema20.shift(1).to_numpy()
    hg_l = (adx > 30) & (pdi > mdi) & (pl <= pe20); hg_s = (adx > 30) & (mdi > pdi) & (ph >= pe20)
    up_ph = erste(C > ph[:, None], r0, e - 30); dn_pl = erste(C < pl[:, None], r0, e - 30)
    T["Holy Grail"] = (np.where(hg_l, up_ph, np.where(hg_s, dn_pl, -1)), np.where(hg_l & (up_ph >= 0), 1, np.where(hg_s & (dn_pl >= 0), -1, 0)))
    gap_dn = ro < pl; gap_up = ro > ph
    ag = zurueck(np.where((adx > 30) & (pdi > mdi) & gap_dn, pl, -np.inf), np.where((adx > 30) & (mdi > pdi) & gap_up, ph, np.inf), r0, e - 30); T["ADX Gapper"] = ag
    pgap_dn = (D.o < D.l.shift(1)).shift(1).to_numpy(bool); pgap_up = (D.o > D.h.shift(1)).shift(1).to_numpy(bool); ppos = pos.shift(1).to_numpy()
    wl = pgap_dn & (ppos > 0.5); ws = pgap_up & (ppos < 0.5)
    T["Whiplash"] = (np.where(wl | ws, r0, -1), np.where(wl, 1, np.where(ws, -1, 0)))
    T["ID/NR4 Vortages-Ausbruch"] = tuple(np.where(inside & nr4, x, y) for x, y in zip(bruch(ph, pl, r0, e - 30), (-np.ones(S, int), np.zeros(S, int))))
    # ---------------- Larry Williams
    for k in (0.25, 0.5, 1.0): T[f"Williams Vola-Ausbruch {k} x Vortagesspanne"] = bruch(ro + k * prr, ro - k * prr, r0, e - 30)
    T["Williams Oops"] = zurueck(np.where(gap_dn, pl, -np.inf), np.where(gap_up, ph, np.inf), r0, e - 30)
    smash_d = (D.c < D.l.shift(1)).shift(1).to_numpy(bool); smash_u = (D.c > D.h.shift(1)).shift(1).to_numpy(bool)
    T["Williams Smash-Tag Umkehr"] = (np.where(smash_d, up_ph, np.where(smash_u, dn_pl, -1)), np.where(smash_d & (up_ph >= 0), 1, np.where(smash_u & (dn_pl >= 0), -1, 0)))
    hid_s = ((D.c > D.c.shift(1)) & (pos < 0.25)).shift(1).to_numpy(bool); hid_l = ((D.c < D.c.shift(1)) & (pos > 0.75)).shift(1).to_numpy(bool)
    T["Williams Hidden Smash"] = (np.where(hid_l, up_ph, np.where(hid_s, dn_pl, -1)), np.where(hid_l & (up_ph >= 0), 1, np.where(hid_s & (dn_pl >= 0), -1, 0)))
    outd = ((D.h > D.h.shift(1)) & (D.l < D.l.shift(1)) & (D.c < D.c.shift(1))).shift(1).to_numpy(bool); outu = ((D.h > D.h.shift(1)) & (D.l < D.l.shift(1)) & (D.c > D.c.shift(1))).shift(1).to_numpy(bool)
    T["Williams Aussenstab Gegenschluss"] = (np.where(outd | outu, r0, -1), np.where(outd, 1, np.where(outu, -1, 0)))
    T["3-Tage-Hoch/Tief Ausbruch"] = bruch(rs(D.h, 3), rmn(D.l, 3), r0, e - 30)
    h5, l5 = rs(D.h, 5), rmn(D.l, 5); T["Specialist Trap (5-Tage-Fehlausbruch)"] = zurueck(l5, h5, r0, e - 30)
    wr = pd.Series(talib.WILLR(D.h.to_numpy(), D.l.to_numpy(), D.c.to_numpy(), 10)).shift(1).to_numpy()
    T["Williams %R Extrem -> Gegenrichtung"] = (np.where((wr < -95) | (wr > -5), r0, -1), np.where(wr < -95, 1, np.where(wr > -5, -1, 0)))
    wd = X["datum"].dayofweek.to_numpy(); fri_dn = np.r_[False, (wd[:-1] == 4) & (D.c < D.o).to_numpy()[:-1]]
    T["Montag nach rotem Freitag long"] = (np.where((wd == 0) & fri_dn, r0, -1), np.where((wd == 0) & fri_dn, 1, 0))
    dom = X["datum"].day.to_numpy(); tom = (dom >= 28) | (dom <= 3)
    T["Monatswechsel long"] = (np.where(tom, r0, -1), np.where(tom, 1, 0))
    # ---------------- Connors Kurzfrist
    rsi2 = pd.Series(talib.RSI(D.c.to_numpy(), 2)).shift(1).to_numpy(); sma200 = cs.rolling(200).mean().shift(1).to_numpy(); sma5 = cs.rolling(5).mean().shift(1).to_numpy()
    ueber = pc > sma200; unter = pc < sma200
    T["RSI2 < 10 ueber SMA200 long"] = (np.where((rsi2 < 10) & ueber, r0, -1), np.where((rsi2 < 10) & ueber, 1, 0))
    T["RSI2 > 90 unter SMA200 short"] = (np.where((rsi2 > 90) & unter, r0, -1), np.where((rsi2 > 90) & unter, -1, 0))
    T["RSI2 beidseitig (ohne Trend)"] = (np.where((rsi2 < 10) | (rsi2 > 90), r0, -1), np.where(rsi2 < 10, 1, np.where(rsi2 > 90, -1, 0)))
    d7l = (pc <= rmn(D.c, 7) + 1e-9) & ueber; d7s = (pc >= rs(D.c, 7) - 1e-9) & unter
    T["Double 7s"] = (np.where(d7l | d7s, r0, -1), np.where(d7l, 1, np.where(d7s, -1, 0)))
    ll3 = ((D.l < D.l.shift(1)) & (D.h < D.h.shift(1))).rolling(3).sum().shift(1).to_numpy() == 3; hh3 = ((D.l > D.l.shift(1)) & (D.h > D.h.shift(1))).rolling(3).sum().shift(1).to_numpy() == 3
    T["3 tiefere Tiefs long / 3 hoehere Hochs short"] = (np.where(ll3 | hh3, r0, -1), np.where(ll3, 1, np.where(hh3, -1, 0)))
    crsi = pd.Series(rsi2).rolling(2).sum().to_numpy()
    T["Kumulativer RSI2 < 35 long"] = (np.where((crsi < 35) & ueber, r0, -1), np.where((crsi < 35) & ueber, 1, 0))
    u_, m_, l_ = talib.BBANDS(D.c.to_numpy(), 20); pb = pd.Series((D.c.to_numpy() - l_) / (u_ - l_)); pb3 = (pb < 0.2).rolling(3).sum().shift(1).to_numpy() == 3; pb3s = (pb > 0.8).rolling(3).sum().shift(1).to_numpy() == 3
    T["%b < 0,2 drei Tage"] = (np.where(pb3 | pb3s, r0, -1), np.where(pb3, 1, np.where(pb3s, -1, 0)))
    r3 = ((pd.Series(rsi2).diff() < 0).rolling(3).sum() == 3).to_numpy() & (rsi2 < 10) & ueber
    T["Connors R3"] = (np.where(r3, r0, -1), np.where(r3, 1, 0))
    lbb = pd.Series(l_).shift(1).to_numpy(); ubb = pd.Series(u_).shift(1).to_numpy()
    T["Gap unter Bollinger-Band long"] = (np.where((ro < lbb) | (ro > ubb), r0, -1), np.where(ro < lbb, 1, np.where(ro > ubb, -1, 0)))
    # ---------------- Dalton / Market Profile (Wertbereich aus Vortags-Minuten, 70 % Volumen)
    vah = np.full(S, np.nan); val = np.full(S, np.nan); poc = np.full(S, np.nan); a0 = r0 if X["mk"] == "MNQ" else 0
    for s in range(1, S):
        c_ = C[s - 1, a0:e]; v_ = V[s - 1, a0:e]
        if v_.sum() <= 0: continue
        o_ = np.argsort(c_); cc = c_[o_]; vv = v_[o_]; k = np.searchsorted(np.cumsum(vv), [0.15 * vv.sum(), 0.85 * vv.sum()])
        val[s], vah[s] = cc[min(k[0], len(cc) - 1)], cc[min(k[1], len(cc) - 1)]
        bins = np.linspace(cc[0], cc[-1] + 1e-9, 41); hv, _ = np.histogram(c_, bins, weights=v_); poc[s] = (bins[hv.argmax()] + bins[hv.argmax() + 1]) / 2
    ober = ro > vah; unterv = ro < val
    re_l = erste(C < vah[:, None], r0, r0 + 60); re_s = erste(C > val[:, None], r0, r0 + 60)
    T["80-%-Regel (zurueck in Wertbereich)"] = (np.where(ober, re_l, np.where(unterv, re_s, -1)), np.where(ober & (re_l >= 0), -1, np.where(unterv & (re_s >= 0), 1, 0)))
    hold_o = (L[:, r0:r0 + 30].min(1) > vah); hold_u = (H[:, r0:r0 + 30].max(1) < val)
    T["Eroeffnung ausserhalb Wert akzeptiert"] = (np.where(ober & hold_o | unterv & hold_u, r0 + 30, -1), np.where(ober & hold_o, 1, np.where(unterv & hold_u, -1, 0)))
    m30 = C[:, r0 + 29] - ro; nie_zurueck_l = L[:, r0 + 1:r0 + 30].min(1) >= ro - 0.05 * a; nie_zurueck_s = H[:, r0 + 1:r0 + 30].max(1) <= ro + 0.05 * a
    T["Open Drive (30 Min ohne Ruecklauf)"] = (np.where((m30 > 0.2 * a) & nie_zurueck_l | (m30 < -0.2 * a) & nie_zurueck_s, r0 + 29, -1), np.where((m30 > 0.2 * a) & nie_zurueck_l, 1, np.where((m30 < -0.2 * a) & nie_zurueck_s, -1, 0)))
    m15 = C[:, r0 + 14] - ro; orr_l = erste((C > ro[:, None]) & (m15 < -0.1 * a)[:, None], r0 + 15, r0 + 90); orr_s = erste((C < ro[:, None]) & (m15 > 0.1 * a)[:, None], r0 + 15, r0 + 90)
    T["Open Rejection Reverse"] = (np.where(orr_l >= 0, orr_l, orr_s), np.where(orr_l >= 0, 1, np.where(orr_s >= 0, -1, 0)))
    inr = (ro < ph) & (ro > pl)
    T["Eroeffnung in Vortagesspanne: Extrem faden"] = tuple(np.where(inr, x, y) for x, y in zip(zurueck(pl, ph, r0, e - 30), (-np.ones(S, int), np.zeros(S, int))))
    T["Gap ausserhalb Vortagesspanne mitgehen"] = (np.where(gap_up | gap_dn, r0, -1), np.where(gap_up, 1, np.where(gap_dn, -1, 0)))
    weg = (ro - poc); T["Vortages-POC Magnet"] = (np.where(abs(weg) > 0.3 * a, r0, -1), np.where(weg > 0.3 * a, -1, np.where(weg < -0.3 * a, 1, 0)))
    b2 = erste((runH > bh60[:, None]) & (runL < bl60[:, None]), r0 + 60, e - 30)
    T["Neutraltag: zweite IB-Seite gebrochen -> mit"] = (b2, np.where(b2 >= 0, np.sign(C[np.arange(S), np.maximum(b2, 0)] - (bh60 + bl60) / 2), 0).astype(int))
    poor_h = (pos > 0.95).shift(1).to_numpy(bool); poor_l = (pos < 0.05).shift(1).to_numpy(bool)
    T["Schluss am Extrem -> Fortsetzung"] = (np.where(poor_h | poor_l, r0, -1), np.where(poor_h, 1, np.where(poor_l, -1, 0)))
    # ---------------- Sitzungen / Uhrzeit
    ah, al = box(*X["asia"]); lh, ll_ = box(*X["london"])
    T["Asien-Spanne Ausbruch in London"] = bruch(ah, al, X["asia"][1], X["london"][1])
    T["London-Spanne Ausbruch im Hauptmarkt"] = bruch(lh, ll_, r0, e - 30)
    lret = C[:, X["london"][1] - 1] - O[:, X["london"][0]]
    T["London-Richtung zum Start mitgehen"] = (np.where(lret != 0, r0, -1), np.sign(lret).astype(int))
    T["London-Richtung zum Start faden"] = (np.where(lret != 0, r0, -1), -np.sign(lret).astype(int))
    onr = C[:, r0 - 1] - (pc if X["mk"] == "MNQ" else O[:, 0])
    T["Uebernacht-Richtung mitgehen"] = (np.where(onr != 0, r0, -1), np.sign(onr).astype(int))
    oh, ol = box(*X["on"]); T["Uebernacht-Hoch/Tief erster Test faden"] = zurueck(ol, oh, r0, e - 30)
    T["Uebernacht-Hoch/Tief Ausbruch"] = bruch(oh, ol, r0, e - 30)
    t_ph = erste(H >= ph[:, None], r0, e - 30); t_pl = erste(L <= pl[:, None], r0, e - 30)
    erst = np.where((t_ph >= 0) & ((t_pl < 0) | (t_ph <= t_pl)), t_ph, t_pl)
    T["Vortages-Hoch/Tief erster Test faden"] = (np.where(inr, erst, -1), np.where(inr & (erst >= 0), np.where(erst == t_ph, -1, 1), 0))
    T["Vortages-Hoch/Tief Schluss-Ausbruch"] = bruch(ph, pl, r0, e - 30)
    gap = ro - pc; klein = abs(gap) < 0.5 * a
    T["Kleines Gap schliessen"] = (np.where(klein & (gap != 0), r0, -1), -np.sign(gap).astype(int) * klein)
    T["Grosses Gap (>0,5 ATR) mitgehen"] = (np.where(abs(gap) > 0.5 * a, r0, -1), np.sign(gap).astype(int) * (abs(gap) > 0.5 * a))
    mor = C[:, r0 + 149] - ro                                                # 09:30-12:00
    T["Mittags-Fade (12:00 gegen Vormittag)"] = (np.where(abs(mor) > 0.3 * a, r0 + 150, -1), -np.sign(mor).astype(int))
    mh, ml = box(r0 + 120, r0 + 240); T["Nachmittags-Ausbruch (11:30-13:30-Spanne)"] = bruch(mh, ml, r0 + 240, e - 20)
    T["Power Hour (15:00 mit Tagesrichtung)"] = (np.full(S, min(r0 + 330, e - 61)), np.sign(C[:, min(r0 + 329, e - 62)] - ro).astype(int))
    dm = C[:, r0 + 299] - ro; T["Spaete Umkehr (14:30 Tagesbewegung > 1 ATR faden)"] = (np.where(abs(dm) > a, r0 + 300, -1), -np.sign(dm).astype(int))
    f15 = C[:, r0 + 14] - ro; T["Erste 15 Min faden"] = (np.where(abs(f15) > 0.3 * a, r0 + 15, -1), -np.sign(f15).astype(int))
    f30 = C[:, r0 + 29] - ro; T["10:00-Umkehr"] = (np.where(f30 != 0, r0 + 30, -1), -np.sign(f30).astype(int))
    T["10:00-Fortsetzung"] = (np.where(f30 != 0, r0 + 30, -1), np.sign(f30).astype(int))
    # ---------------- Statistik / Regime
    tp = (H + L + C) / 3; vv = np.where(j >= r0, V + 1e-9, 0); cv = np.cumsum(vv, 1); vwap = np.cumsum(tp * vv, 1) / np.maximum(cv, 1e-9)
    var = np.maximum(np.cumsum(tp * tp * vv, 1) / np.maximum(cv, 1e-9) - vwap ** 2, 0); sd = np.sqrt(var)
    T["VWAP 2-Sigma-Band faden"] = (lambda u, d_: (np.where((u >= 0) & ((d_ < 0) | (u <= d_)), u, d_), np.where((u >= 0) & ((d_ < 0) | (u <= d_)), 1, np.where(d_ >= 0, -1, 0))))(erste(C < vwap - 2 * sd, r0 + 30, e - 30), erste(C > vwap + 2 * sd, r0 + 30, e - 30))
    ab = np.where(j > r0, np.sign(C - vwap), 0); kreuz = (ab != np.roll(ab, 1, 1)) & (ab != 0)
    k1 = erste(kreuz, r0 + 30, e - 30); T["VWAP-Kreuz nach 10:00"] = (k1, np.where(k1 >= 0, ab[np.arange(S), np.maximum(k1, 0)], 0).astype(int))
    oben_h = (L[:, r0:r0 + 60] > vwap[:, r0:r0 + 60]).mean(1) > 0.9; unten_h = (H[:, r0:r0 + 60] < vwap[:, r0:r0 + 60]).mean(1) > 0.9
    pbl = erste(L <= vwap, r0 + 60, e - 60); pbs = erste(H >= vwap, r0 + 60, e - 60)
    T["VWAP-Ruecksetzer im Trend"] = (np.where(oben_h, pbl, np.where(unten_h, pbs, -1)), np.where(oben_h & (pbl >= 0), 1, np.where(unten_h & (pbs >= 0), -1, 0)))
    r5 = np.full((S, M), np.nan); r5[:, 5:] = C[:, 5:] - C[:, :-5]; z5 = r5 / (a[:, None] * 0.1 + 1e-9)
    T["5-Min-Rendite > 2 Sigma faden"] = (lambda u, d_: (np.where((u >= 0) & ((d_ < 0) | (u <= d_)), u, d_), np.where((u >= 0) & ((d_ < 0) | (u <= d_)), 1, np.where(d_ >= 0, -1, 0))))(erste(z5 < -2, r0 + 15, e - 30), erste(z5 > 2, r0 + 15, e - 30))
    ret = cs.pct_change(); vr = (cs.pct_change(5).rolling(60).var() / (5 * ret.rolling(60).var())).shift(1).to_numpy()
    T["Varianz-Verhaeltnis > 1: ORB 30 mitgehen"] = (np.where(vr > 1, T["ORB 30 Min"][0], -1), np.where(vr > 1, T["ORB 30 Min"][1], 0))
    T["Varianz-Verhaeltnis < 1: ORB 30 faden"] = (np.where(vr < 1, T["ORB 30 Min"][0], -1), np.where(vr < 1, -T["ORB 30 Min"][1], 0))
    ac = ret.rolling(20).apply(lambda x: pd.Series(x).autocorr(), raw=True).shift(1).to_numpy(); pdir = np.sign(pc - po)
    T["Autokorrelation > 0: Vortag mitgehen"] = (np.where(ac > 0.1, r0, -1), np.where(ac > 0.1, pdir, 0).astype(int))
    T["Autokorrelation < 0: Vortag faden"] = (np.where(ac < -0.1, r0, -1), np.where(ac < -0.1, -pdir, 0).astype(int))
    slope_t = cs.rolling(20).apply(lambda y: np.polyfit(np.arange(20), y, 1)[0] / (np.std(y - np.polyval(np.polyfit(np.arange(20), y, 1), np.arange(20))) / np.sqrt(20 * 33.25) + 1e-9), raw=True).shift(1).to_numpy()
    T["Regressions-t-Wert > 2: mit Trend"] = (np.where(abs(slope_t) > 2, r0, -1), np.where(abs(slope_t) > 2, np.sign(slope_t), 0).astype(int))
    vk = (tr_ := rng_).rolling(5).mean() / tr_.rolling(20).mean(); vk = vk.shift(1).to_numpy()
    T["Vola-Kontraktion -> ORB 30"] = (np.where(vk < 0.7, T["ORB 30 Min"][0], -1), np.where(vk < 0.7, T["ORB 30 Min"][1], 0))
    T["Vola-Expansion -> ORB 30 faden"] = (np.where(vk > 1.4, T["ORB 30 Min"][0], -1), np.where(vk > 1.4, -T["ORB 30 Min"][1], 0))
    dd = (rs(D.h, 20) - pc) / a; T["Ruecksetzer > 1,5 ATR vom 20T-Hoch kaufen"] = (np.where(dd > 1.5, r0, -1), np.where(dd > 1.5, 1, 0))
    c5 = np.sign(C[:, 5:] - C[:, :-5]); same = np.zeros((S, M), bool)
    d5 = np.zeros((S, M)); d5[:, 5::5] = np.sign(C[:, 5::5] - C[:, :-5:5])[:, :d5[:, 5::5].shape[1]]
    run_u = np.zeros((S, M), int); run_d = np.zeros((S, M), int)
    for jj in range(10, M, 5):
        run_u[:, jj] = np.where(d5[:, jj] > 0, run_u[:, jj - 5] + 1, 0); run_d[:, jj] = np.where(d5[:, jj] < 0, run_d[:, jj - 5] + 1, 0)
    u5 = erste(run_d >= 5, r0 + 25, e - 30); s5 = erste(run_u >= 5, r0 + 25, e - 30)
    T["5 gleiche 5-Min-Kerzen faden"] = (np.where((u5 >= 0) & ((s5 < 0) | (u5 <= s5)), u5, s5), np.where((u5 >= 0) & ((s5 < 0) | (u5 <= s5)), 1, np.where(s5 >= 0, -1, 0)))
    rr5 = np.zeros((S, M)); rr5[:, 5:] = H[:, 5:] - L[:, 5:]  # Naeherung: 1m-Spanne
    big = erste((H - L) > 0.08 * a[:, None], r0 + 5, e - 30)
    T["Spannen-Expansions-Kerze mitgehen"] = (big, np.where(big >= 0, np.sign(C[np.arange(S), np.maximum(big, 0)] - O[np.arange(S), np.maximum(big, 0)]), 0).astype(int))
    hw = D.h.rolling(5).max().shift(1).to_numpy(); lw = D.l.rolling(5).min().shift(1).to_numpy()
    T["Vorwochen-Hoch/Tief Ausbruch"] = bruch(hw, lw, r0, e - 30); T["Vorwochen-Hoch/Tief Fehlausbruch"] = zurueck(lw, hw, r0, e - 30)
    mo = pd.Series(D.o.to_numpy(), index=D.index).groupby([D.index.year, D.index.month]).transform("first").to_numpy()
    T["Kurs vs. Monatseroeffnung"] = (np.where(ro != mo, r0, -1), np.sign(ro - mo).astype(int))
    wk = pd.Series(D.o.to_numpy(), index=D.index).groupby(D.index.to_period("W")).transform("first").to_numpy()
    T["Kurs vs. Wocheneroeffnung"] = (np.where(ro != wk, r0, -1), np.sign(ro - wk).astype(int))
    rund = 100.0 if X["mk"] == "MNQ" else 1000.0; nr_ = np.round(ro / rund) * rund
    T["Runde Zahl erster Test faden"] = zurueck(np.where(nr_ < ro, nr_, -np.inf), np.where(nr_ > ro, nr_, np.inf), r0, e - 30)
    T["Runde Zahl Ausbruch"] = bruch(np.where(nr_ > ro, nr_, ro + rund), np.where(nr_ < ro, nr_, ro - rund), r0, e - 30)
    # ---------------- Kim-Hansen 2026 (Viertelstunde) und Orderfluss-Ungleichgewicht
    q = np.zeros((S, M)); q[:, ::15] = (C - O)[:, ::15]
    imb = (X["B"] - X["SE"]); qi = np.zeros((S, M)); qi[:, ::15] = imb[:, ::15]
    s4 = qi[:, r0 - 240:r0].sum(1) if X["B"].any() else q[:, r0 - 240:r0].sum(1)
    T["Viertelstunden-Eroeffnungs-Ungleichgewicht 4h"] = (np.where(s4 != 0, r0, -1), np.sign(s4).astype(int))
    fq = (C - O)[:, r0]; T["Erste Minute der Eroeffnung mitgehen"] = (np.where(fq != 0, r0, -1), np.sign(fq).astype(int))
    dimb = (X["B"] - X["SE"])[:, r0 - 60:r0].sum(1) if X["B"].any() else np.sign(C - O)[:, r0 - 60:r0].sum(1)
    T["Orderfluss letzte Stunde vor Start"] = (np.where(dimb != 0, r0, -1), np.sign(dimb).astype(int))
    # ---------------- Kalender
    T["Turnaround Tuesday"] = (np.where((wd == 1) & (np.r_[0, (D.c - D.o).to_numpy()[:-1]] < 0), r0, -1), np.where((wd == 1) & (np.r_[0, (D.c - D.o).to_numpy()[:-1]] < 0), 1, 0))
    opx = (wd == 0) & (dom >= 15) & (dom <= 21); T["Verfallswoche Montag long"] = (np.where(opx, r0, -1), np.where(opx, 1, 0))
    T["Freitag Schwaeche short"] = (np.where(wd == 4, r0 + 60, -1), np.where(wd == 4, -1, 0))
    T["Nach Rekordhoch (52W) mitgehen"] = (np.where(pc >= rs(D.c, 250) - 1e-9, r0, -1), np.where(pc >= rs(D.c, 250) - 1e-9, 1, 0))
    T["Nach 52W-Tief short"] = (np.where(pc <= rmn(D.c, 250) + 1e-9, r0, -1), np.where(pc <= rmn(D.c, 250) + 1e-9, -1, 0))
    # ---------------- Mesfin 2026: GMM-Regime London (nur auf LERN-Daten angepasst)
    try:
        from sklearn.mixture import GaussianMixture
        q15 = np.arange(X["london"][0], X["london"][1], 15); F = []
        for k_ in range(1, len(q15)):
            lo_, hi_ = q15[k_ - 1], q15[k_]; r_ = C[:, hi_ - 1] - C[:, lo_ - 1]; rg = H[:, lo_:hi_].max(1) - L[:, lo_:hi_].min(1)
            F.append(np.c_[r_ / (a + 1e-9), rg / (a + 1e-9), (C[:, hi_ - 1] - L[:, lo_:hi_].min(1)) / (rg + 1e-9), np.log1p(V[:, lo_:hi_].sum(1))])
        F = np.stack(F, 1); ok = np.isfinite(F).all((1, 2)); lern = ok & (X["per"] == 0)
        g = GaussianMixture(3, random_state=0).fit(F[lern].reshape(-1, 4)); lab = np.full(F.shape[:2], -1); lab[ok] = g.predict(F[ok].reshape(-1, 4)).reshape(-1, F.shape[1])
        mu = g.means_[:, 0]; bull, bear = mu.argmax(), mu.argmin()
        tr_idx = erste(np.pad((lab[:, 1:] == bull) & (lab[:, :-1] == bear), ((0, 0), (0, M - lab.shape[1] + 1))), 0, M)
        ent_ = np.where(tr_idx >= 0, q15[np.clip(tr_idx + 2, 0, len(q15) - 1)] - 1, -1)
        T["Mesfin London-GMM Baer->Bulle long"] = (ent_, np.where(ent_ >= 0, 1, 0))
    except Exception as ex: print("GMM:", ex)
    return T

FILTER = {}
def filter_tag(X):
    D = X["D"]; c = D.c; pc = c.shift(1)
    ri = lambda s: np.sign(s).shift(1).to_numpy()
    F = {"SMA20-Trend": ri(c - c.rolling(20).mean()), "SMA50-Trend": ri(c - c.rolling(50).mean()), "SMA200-Trend": ri(c - c.rolling(200).mean()),
         "Vortag": ri(c - D.o), "5-Tage-Rendite": ri(c - c.shift(5)), "20-Tage-Rendite": ri(c - c.shift(20)),
         "Ichimoku (Kurs vs. 26T-Mitte)": ri(c - (D.h.rolling(26).max() + D.l.rolling(26).min()) / 2), "RSI14 > 50": ri(pd.Series(__import__("talib").RSI(c.to_numpy(), 14), index=D.index) - 50)}
    vk = ((D.h - D.l).rolling(5).mean() / (D.h - D.l).rolling(20).mean()).shift(1).to_numpy()
    R = {"Vola hoch (ATR5>ATR20)": vk > 1, "Vola niedrig (ATR5<ATR20)": vk < 1, "ATR ueber 1-Jahres-Median": (D.atr / D.atr.rolling(250, min_periods=60).median()).to_numpy() > 1,
         "ATR unter 1-Jahres-Median": (D.atr / D.atr.rolling(250, min_periods=60).median()).to_numpy() < 1}
    return F, R

rows = []; rng = np.random.default_rng(304); PAARE = []
for mk in ("MNQ", "BTC"):
    X = matrizen(mk); T = setups(X); F, R = filter_tag(X); print(mk, len(T), "Setups", f"{time.time() - t0:.0f}s", flush=True)
    for nm, (en, dr) in T.items():
        en = np.asarray(en, np.int64); dr = np.asarray(dr, np.int64); dr = np.where(en >= 0, dr, 0)
        for z in bewerte(X, en, dr, rng): rows.append(dict(Markt=mk, Ebene="1 allein", Setup=nm, Filter="-", **z))
        for fn, f in F.items():
            for modus, m in (("zustimmend", f == dr), ("gegen", f == -dr)):
                for z in bewerte(X, np.where(m, en, -1), np.where(m, dr, 0), rng): rows.append(dict(Markt=mk, Ebene=f"2 Tagesfilter {modus}", Setup=nm, Filter=fn, **z))
        for fn, m in R.items():
            for z in bewerte(X, np.where(m, en, -1), np.where(m, dr, 0), rng): rows.append(dict(Markt=mk, Ebene="2 Regime", Setup=nm, Filter=fn, **z))
    print(mk, "Einzeln+Filter fertig", f"{time.time() - t0:.0f}s", flush=True)
    namen = list(T)
    for a_, b_ in itertools.combinations(namen, 2):
        ea, da = (np.asarray(x, np.int64) for x in T[a_]); eb, db = (np.asarray(x, np.int64) for x in T[b_])
        m = (ea >= 0) & (eb >= 0) & (da == db) & (da != 0)
        if m.sum() < 40: continue
        for z in bewerte(X, np.where(m, np.maximum(ea, eb), -1), np.where(m, da, 0), rng): rows.append(dict(Markt=mk, Ebene="3 Paar", Setup=a_ + " + " + b_, Filter="-", **z))
    print(mk, "Paare fertig", f"{time.time() - t0:.0f}s", flush=True)
Xr = pd.DataFrame(rows); Xr.to_csv("nacht/r304_ergebnisse.csv.gz", index=False)
pd.set_option("display.width", 250); pd.set_option("display.max_rows", 200); pd.set_option("display.max_colwidth", 70)
for mk in ("MNQ", "BTC"):
    Y = bericht(Xr[Xr.Markt == mk], f"{mk}: alle Ebenen")
    m = Y[(Y.Kontrolle == "mit") & Y.besteht & (Y.n_T >= 15)].assign(s=lambda q: np.minimum(q.PF_L, q.PF_P)).sort_values("s", ascending=False)
    print(f"\n  {mk} beste bestandene (min. 15 Trades 2026), sortiert nach min(Lernen, Pruefen):")
    print(m.head(30)[["Ebene", "Setup", "Filter", "Ausstieg", "N", "PF_L", "PF_P", "PF_T", "n_T", "Summe"]].to_string(index=False))
    a1 = Y[(Y.Ebene == "1 allein") & (Y.Kontrolle == "mit")]
    print(f"\n  {mk} Einzel-Setups bestanden (irgendein Ausstieg):", a1.groupby("Setup").besteht.any().sum(), "von", a1.Setup.nunique())
