# Bild: Marktstruktur (HH/HL/LH/LL, BOS, CHoCH) auf Renko, nach denselben Regeln wie die Maschine (Zickzack >= zz Steine).
import sys; sys.argv = ["x"]
exec(open("nacht/r370.py").read().split("\nif __name__ == ")[0].split("BOX = (")[0])
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
def struktur_bild(sn, tag, box_t, zz, datei):
    for tg, px, ts, sz, sg, ts0, te, vor in tage(sn):
        if tg == tag: break
    box = box_t * TK; I, D, WL, WH = steine(px, box, 2); C = np.round(px[I] / box) * box
    fig, ax = plt.subplots(figsize=(17, 7), facecolor="#131722"); ax.set_facecolor("#131722")
    for k in range(len(I)):
        o = C[k] - D[k] * box; col = "#26a69a" if D[k] == 1 else "#ef5350"
        ax.add_patch(plt.Rectangle((k - 0.4, min(o, C[k])), 0.8, box, color=col))
    hoch = -1e18; tief = 1e18; ih = it = 0; sh = sl = None; trend = 0; letzte_h = letzte_t = None; gebrochen_h = gebrochen_t = -1
    for k in range(len(I)):
        p = C[k]
        if p > hoch: hoch, ih = p, k
        if p < tief: tief, it = p, k
        if p <= hoch - zz * box and (sh is None or ih != sh[0]):
            lab = "H" if letzte_h is None else ("HH" if hoch > letzte_h else "LH"); letzte_h = hoch; sh = (ih, hoch)
            ax.annotate(lab, (ih, hoch + box), color="#f5c542", ha="center", fontsize=9, fontweight="bold"); tief, it = p, k
        if p >= tief + zz * box and (sl is None or it != sl[0]):
            lab = "L" if letzte_t is None else ("HL" if tief > letzte_t else "LL"); letzte_t = tief; sl = (it, tief)
            ax.annotate(lab, (it, tief - 2.2 * box), color="#7fd3ff", ha="center", fontsize=9, fontweight="bold"); hoch, ih = p, k
        # CHoCH = erster Bruch GEGEN den Trend (Trendwechsel); BOS = Bruch IN Trendrichtung (Fortsetzung). Jeder Swing wird nur einmal gebrochen.
        if sh and D[k] == 1 and p > sh[1] and sh[0] != gebrochen_h:
            gebrochen_h = sh[0]; art = "BOS ↑" if trend == 1 else ("CHoCH ↑" if trend == -1 else None); trend = 1
            if art: ax.annotate(art, (k, p), xytext=(k, p + 5 * box), color="#ffffff" if art.startswith("BOS") else "#ff9f43", fontsize=8, ha="center", fontweight="bold", arrowprops=dict(arrowstyle="-", color="#888"))
        if sl and D[k] == -1 and p < sl[1] and sl[0] != gebrochen_t:
            gebrochen_t = sl[0]; art = "BOS ↓" if trend == -1 else ("CHoCH ↓" if trend == 1 else None); trend = -1
            if art: ax.annotate(art, (k, p), xytext=(k, p - 5 * box), color="#ffffff" if art.startswith("BOS") else "#ff9f43", fontsize=8, ha="center", fontweight="bold", arrowprops=dict(arrowstyle="-", color="#888"))
    z = pd.to_datetime(ts[I], unit="ms", utc=True).tz_convert("America/New_York"); st = max(1, len(I) // 10)
    ax.set_xticks(range(0, len(I), st)); ax.set_xticklabels([t.strftime("%H:%M") for t in z[::st]], color="#ccc", fontsize=8)
    ax.tick_params(colors="#ccc", labelsize=8); ax.grid(color="#2a2e39", lw=0.5); ax.yaxis.tick_right(); ax.set_xlim(-1, len(I)); ax.set_ylim(C.min() - 4 * box, C.max() + 4 * box)
    ax.set_title(f"MNQ {sn} {tag} – Renko {box_t} ({box:g} Pkt), Swing = {zz} Steine Gegenbewegung | gelb HH/LH, blau HL/LL, weiss BOS = Fortsetzung, orange CHoCH = Trendwechsel", color="#eee", fontsize=10)
    plt.tight_layout(); plt.savefig(datei, dpi=105, facecolor="#131722"); print(datei, len(I), "Steine")
struktur_bild("London", "2026-09-22", 40, 3, "nacht/bilder/r382_struktur_london_R40.png")
