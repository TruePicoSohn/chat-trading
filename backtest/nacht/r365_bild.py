# Runde 365: VISUELLE KONTROLLE der Renko-Trenderkennung (Nutzer-Verdacht: jede rote Kerze = Trendwechsel). Zeichnet Renko-6-Steine, erkannte Hochs/Tiefs,
# Trendzustand (Hintergrund gruen/rot), Einstiege/Ausstiege mit Ergebnis. Variante A: Hoch/Tief bei jedem Farbwechsel (wie r360). Variante B: Zickzack >= Z Steine.
import sys, os; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
exec(open("nacht/r360.py").read().split("@numba.njit\ndef system(")[0])
def lauf(px, ts, box_t, rev, zz, t_ende):
    box = box_t * TK; I, D, WL, WH = steine(px, box, rev)
    rows = []; sh = sl_ = np.nan; trend = 0; prev = 0; topg = -1e18; botr = 1e18; hoch = -1e18; tief = 1e18
    pos = 0; e = 0; stp = 0; ein_k = -1; trades = []; j = 0; lvl = px[0]
    for i in range(len(px)):
        p = px[i]
        if pos != 0 and ((pos == 1 and p <= stp) or (pos == -1 and p >= stp)):
            trades.append((ein_k, len(rows) - 1, pos, e, stp, (stp - e) * pos, "Stop")); pos = 0
        if ts[i] >= t_ende: break
        while j < len(I) and I[j] == i:
            d = D[j]
            close = lvl + d * box if (prev == d or prev == 0 or rev == 1) else lvl + d * box  # Darstellung
            if rev == 2 and prev != 0 and d != prev: lvl = lvl + d * box                     # Umkehrstein beginnt einen Stein weiter
            o_ = lvl; c_ = lvl + d * box; lvl = c_
            if zz == 1:
                if prev == 1 and d == -1: sh = topg
                if prev == -1 and d == 1: sl_ = botr
                if d == 1: topg = c_ if prev != 1 else max(topg, c_)
                else: botr = c_ if prev != -1 else min(botr, c_)
            else:
                hoch = max(hoch, c_); tief = min(tief, c_)
                if c_ <= hoch - zz * box and (np.isnan(sh) or hoch != sh): sh = hoch; tief = c_
                if c_ >= tief + zz * box and (np.isnan(sl_) or tief != sl_): sl_ = tief; hoch = c_
            if d == 1 and not np.isnan(sh) and c_ > sh: trend = 1
            if d == -1 and not np.isnan(sl_) and c_ < sl_: trend = -1
            rows.append((o_, c_, d, WL[j], WH[j], trend, sh, sl_))
            if pos != 0 and d == -pos:
                trades.append((ein_k, len(rows) - 1, pos, e, p, (p - e) * pos, "Gegenkerze")); pos = 0
            if pos == 0 and prev == -d and prev != 0 and d == trend:
                pos = d; e = p; stp = (WL[j] - TK) if d == 1 else (WH[j] + TK); ein_k = len(rows) - 1
            prev = d; j += 1
    return pd.DataFrame(rows, columns=["o", "c", "d", "wl", "wh", "trend", "sh", "sl"]), trades
def bild(tag, box_t=6, rev=2, zz=1, n_max=400, datei=None):
    x = pd.read_parquet(f"daten/ticks_MNQ/trades/{tag}.parquet", columns=["price", "t"])
    t930 = int(pd.Timestamp(f"{tag} 09:30", tz="America/New_York").tz_convert("UTC").value // 1_000_000); x = x[(x.t >= t930) & (x.t < t930 + 150 * 60000)]
    B, T_ = lauf(x.price.to_numpy(float), x.t.to_numpy(np.int64), box_t, rev, zz, t930 + 149 * 60000)
    B = B.iloc[:n_max]; T_ = [t for t in T_ if t[1] < n_max]
    fig, ax = plt.subplots(figsize=(22, 8), dpi=80); fig.patch.set_facecolor("#13161c"); ax.set_facecolor("#13161c")
    for k, r in B.iterrows():
        if r.trend != 0: ax.axvspan(k - 0.5, k + 0.5, color=("#1f4d2e" if r.trend == 1 else "#4d1f24"), alpha=0.35, lw=0)
        ax.plot([k, k], [r.wl, r.wh], color="#888", lw=0.6)
        ax.add_patch(plt.Rectangle((k - 0.4, min(r.o, r.c)), 0.8, abs(r.c - r.o), color=("#26a69a" if r.d == 1 else "#ef5350")))
    ax.plot(B.index, B.sh, color="#b388ff", lw=1, drawstyle="steps-post", label="letztes Hoch (Struktur)"); ax.plot(B.index, B.sl, color="#ffd54f", lw=1, drawstyle="steps-post", label="letztes Tief (Struktur)")
    gew = 0; anz = 0
    for (a, b_, d, e, x_, g, grund) in T_:
        col = "#00e676" if g > 0 else "#ff1744"; ax.annotate("", xy=(a, e), xytext=(a, e - d * 2.5), arrowprops=dict(color=col, width=1.5, headwidth=6))
        ax.plot([a, b_], [e, x_], color=col, lw=1.2); gew += g; anz += 1
    wins = sum(1 for t in T_ if t[5] > 0)
    ax.set_title(f"{tag} NY 09:30-12:00 | Renko {box_t} Ticks, Umkehr {rev} | Struktur: {'Hoch/Tief bei jedem Farbwechsel' if zz == 1 else f'Zickzack >= {zz} Steine'} | erste {len(B)} Steine | "
                 f"Trades {anz}, Gewinner {wins}, brutto {gew:+.1f} Pkt", color="white", fontsize=12)
    ax.tick_params(colors="white"); ax.legend(loc="upper left", facecolor="#222", labelcolor="white"); ax.set_xlim(-1, len(B)); ax.grid(color="#333", lw=0.3)
    ax.set_xlabel("Stein-Nummer (Renko hat keine Zeitachse)", color="white"); ax.set_ylabel("Preis", color="white")
    fig.tight_layout(); fig.savefig(datei, facecolor=fig.get_facecolor()); plt.close(fig)
    wechsel = (np.diff(B.trend.to_numpy()) != 0).sum()
    return anz, wins, gew, wechsel
os.makedirs("/home/user/chat-trading/backtest/nacht/bilder", exist_ok=True)
for tag in ("2026-03-10", "2026-06-17"):
    for zz in (1, 5):
        f = f"nacht/bilder/r365_{tag}_zz{zz}.png"; print(tag, zz, bild(tag, 6, 2, zz, 220, f), f)
