# Runde 430 (Nutzer: "such nach allem, keine Regeln - du sagst wo es lang geht"): UHRZEIT-LANDKARTE. Gibt es Zeitfenster am Tag (auch je Wochentag),
#   in denen MNQ wiederkehrend in eine Richtung laeuft? Handel: Markt zur Eroeffnung des Fensters +1 Tick, Ausstieg Markt zum Fensterende -1 Tick, 0,5 Pkt Gebuehr.
#   Optional Stop k x ATR (Stop +1 Tick). Auswahl NUR in Teil 1 (55 %% der Tage, t-Wert >= 2), Bestaetigung Teil 2 (20 %%), Endtest Teil 3 (25 %%).
#   Zufalls-Eichung: Vorzeichen jedes Tages zufaellig gespiegelt (zerstoert wiederkehrende Richtung, erhaelt Schwankung).
import sys, itertools; _s = open("nacht/r428_grosssuche.py").read(); exec(_s[:_s.rindex('\nif __name__')])
import glob as _g
DATEN = sorted(_g.glob("daten/ticks_MNQ/trades_london/*.parquet"))
def fenster_handel(B, a, b, d, stop_atr, atr):
    # alle Tage: Einstieg Eroeffnung erster Kerze mit tod >= a, Ausstieg Schluss letzter Kerze mit tod < b; Stop aus ATR vor Einstieg
    tod = B["tod"]; tag = B["tag"]; m = (tod >= a) & (tod < b); idx = np.flatnonzero(m)
    if len(idx) == 0: return np.zeros(0), np.zeros(0, np.int64)
    t = tag[idx]; g = np.r_[0, np.flatnonzero(np.diff(t)) + 1, len(idx)]; out = []; tg = []
    for s_, e_ in zip(g[:-1], g[1:]):
        ii = idx[s_:e_]
        if len(ii) < (b - a) * 0.6: continue
        e = B["O"][ii[0]] + d * TK; x = None
        if stop_atr > 0:
            sd = stop_atr * atr[ii[0] - 1] if ii[0] > 0 else 0
            if sd > 0:
                st = e - d * sd; Lw = B["L"][ii]; Hw = B["H"][ii]; hit = np.flatnonzero((Lw <= st) if d == 1 else (Hw >= st))
                if len(hit): j = ii[hit[0]]; x = (min(B["O"][j], st) if d == 1 else max(B["O"][j], st)) - d * TK
        if x is None: x = B["C"][ii[-1]] - d * TK
        out.append((x - e) * d - 0.5); tg.append(t[s_])
    return np.array(out), np.array(tg, np.int64)
def karte(B, name, flip_rng=None):
    tag = B["tag"].astype(np.int64); tage = np.unique(tag); nT = len(tage); g1 = tage[int(nT * 0.55)]; g2 = tage[int(nT * 0.75)]
    wt = np.array([pd.Timestamp(os.path.basename(DATEN[k])[:10]).dayofweek for k in range(len(DATEN))])
    tr_ = np.maximum(B["H"] - B["L"], 0.25); atr = np.nan_to_num(rolling_tag(tr_, 14, "mean", tag), nan=1.0)
    Bx = B
    if flip_rng is not None:                                       # Zufall: jeden Tag gespiegelt oder nicht -> Kurse um den Tagesanfang spiegeln
        sg = flip_rng.choice([-1.0, 1.0], size=tag.max() + 1)[tag]; ref = pd.Series(B["O"]).groupby(tag).transform("first").to_numpy()
        Bx = dict(B); Hn = ref + sg * (B["H"] - ref); Ln = ref + sg * (B["L"] - ref)
        Bx["O"] = ref + sg * (B["O"] - ref); Bx["C"] = ref + sg * (B["C"] - ref); Bx["H"] = np.maximum(Hn, Ln); Bx["L"] = np.minimum(Hn, Ln)
    rows = []; zahl = 0
    for laenge in (5, 15, 30, 60):
        for a in range(-360, 1020 - laenge + 1, 5 if laenge <= 15 else 15):
            for sa in (0.0, 3.0):
                for wtag in (-1, 0, 1, 2, 3, 4):
                    zahl += 1
                    r, t = fenster_handel(Bx, a, a + laenge, 1, sa, atr)
                    if wtag >= 0: keep = wt[t] == wtag; r = r[keep]; t = t[keep]
                    if len(r) < 10: continue
                    r1 = r[t < g1]
                    if len(r1) < 8: continue
                    # Long-Netto r; Short-Netto = -(r + 0.5) - 0.5 - 4*TK*... (Einstieg/Ausstieg Schlupf je Seite) -> exakt neu rechnen ist teuer; Short separat rechnen nur wenn Long klar negativ
                    for d in (1, -1):
                        if d == -1:
                            r_, t_ = fenster_handel(Bx, a, a + laenge, -1, sa, atr)
                            if wtag >= 0: keep = wt[t_] == wtag; r_ = r_[keep]; t_ = t_[keep]
                        else: r_, t_ = r, t
                        a1 = r_[t_ < g1]; m1 = a1.mean(); s1 = a1.std(ddof=1) / np.sqrt(len(a1)) + 1e-9
                        if m1 / s1 < 2.0: continue
                        a2 = r_[(t_ >= g1) & (t_ < g2)]; a3 = r_[t_ >= g2]
                        rows.append((laenge, a, sa, wtag, d, len(a1), m1 / s1, pf(a1), pf(a2), a2.mean() if len(a2) else 0, pf(a3), a3.mean() if len(a3) else 0, len(a3)))
    R = pd.DataFrame(rows, columns=["Laenge", "Start_tod", "Stop_ATR", "Wochentag", "Richt", "n1", "t1", "PF1", "PF2", "Mittel2", "PF3", "Mittel3", "n3"])
    best = R[(R.PF2 > 1.2) & (R.Mittel2 > 0)].sort_values("t1", ascending=False) if len(R) else R
    print(f"  {name}: {zahl} Fenster x Richtung | Teil 1 t>=2: {len(R)} | Teil 2 bestaetigt: {len(best)}"
          + (f" | Endtest: Median PF3 {best.PF3.median():.2f}, Anteil PF3>1 {(best.PF3 > 1).mean():.0%}, PF3>=4: {(best.PF3 >= 4).sum()} | Summe Mittel3 je Trade {best.Mittel3.mean():.2f} Pkt" if len(best) else ""), flush=True)
    return R, best
if __name__ == "__main__":
    B = balken(); pd.set_option("display.width", 250)
    R, best = karte(B, "MNQ ECHT"); R.to_csv("nacht/r430_fenster.csv", index=False)
    if len(best):
        x = best.head(25).copy(); x["Start"] = x.Start_tod.map(lambda m: f"{(m // 60) % 24:02d}:{m % 60:02d} NY"); print(x.round(2).to_string(index=False), flush=True)
    for z in range(3): karte(B, f"ZUFALL {z + 1} (Tage zufaellig gespiegelt)", np.random.default_rng(300 + z))
