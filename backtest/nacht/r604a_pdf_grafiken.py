# r604a: Grafiken fuer das PDF-Handbuch Kern-Bot Fassung 5 (nur Tickdaten): (1) Beispieltag 17.11.2026 mit Levels, Einstiegen, Stops, Zielen; (2) Kapitalkurve + Monate.
import sys, warnings; sys.path.insert(0, "nacht"); warnings.filterwarnings("ignore")
import numpy as np, pandas as pd, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
AUS = "/tmp/claude-0/-home-user-chat-trading/753563d0-4c33-5f8a-8539-feba54a2882c/scratchpad/pdf/"; import os; os.makedirs(AUS, exist_ok=True)
g = {"__name__": "modul"}; exec(open("nacht/r602_verbessern.py").read().rsplit('if __name__ == "__main__":', 1)[0], g)
O, H, L, C, MI, TAG = (g[k] for k in ("O", "H", "L", "C", "MI", "TAG"))
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9})

# ---------- (1) Beispieltag 17.11.2026
tag = (pd.Timestamp("2026-11-17") - pd.Timestamp("2000-01-01")).days; vt = tag - 1
ii = np.flatnonzero(TAG == tag); r = ii[(MI[ii] >= 570) & (MI[ii] < 960)]; iv = np.flatnonzero(TAG == vt); rv = iv[(MI[iv] >= 570) & (MI[iv] < 960)]
vH, vL = H[rv].max(), L[rv].min()
sp = [];
for t in np.unique(TAG[TAG < tag])[-40:]:
    jj = np.flatnonzero(TAG == t); rr = jj[(MI[jj] >= 570) & (MI[jj] < 960)]
    if len(rr): sp.append(H[rr].max() - L[rr].min())
atr = np.mean(sp[-14:]); w = ii[(MI[ii] >= 540) & (MI[ii] <= 690)]
j930 = r[0]; j944 = ii[MI[ii] == 584][0]; mv = C[j944] - O[j930]
fig, ax = plt.subplots(figsize=(8.2, 4.2), dpi=180)
x = MI[w] - 570
for k in w:
    col = "#2e7d32" if C[k] >= O[k] else "#c62828"
    ax.vlines(MI[k] - 570, L[k], H[k], color=col, lw=0.6); ax.vlines(MI[k] - 570, min(O[k], C[k]), max(O[k], C[k]), color=col, lw=2.0)
ax.axhline(vL, color="#1565c0", lw=1.2, ls="--"); ax.text(x[0] + 1, vL + 12, f"Vortagestief {vL:,.2f}".replace(",", "."), color="#1565c0", fontsize=8)
ax.axhline(O[j930], color="gray", lw=0.8, ls=":"); ax.text(119, O[j930] + 10, f"Eröffnung 09:30  {O[j930]:,.2f}".replace(",", "."), color="gray", fontsize=8, ha="right")
ax.axvline(0, color="gray", lw=0.6); ax.axvline(15, color="#6a1b9a", lw=0.8, ls=":")
ax.annotate(f"A: 09:30-09:45 {mv:+.0f} Pkt\n(Schwelle 0,15 x ATR = {0.15 * atr:.0f})", xy=(15, C[j944]), xytext=(60, C[j944] + 60), fontsize=8, color="#6a1b9a",
            arrowprops=dict(arrowstyle="->", color="#6a1b9a"))
jb = ii[(MI[ii] >= 570) & (L[ii] <= vL)][0]; RB = min(max(0.3 * atr, 4), 150); eB = vL - 0.25
ax.plot([MI[jb] - 570], [eB], marker="v", color="#1565c0", ms=8); ax.text(MI[jb] - 570 + 1, eB - 45, f"B short {MI[jb] // 60:02d}:{MI[jb] % 60:02d}", color="#1565c0", fontsize=8)
ax.hlines(eB + RB, MI[jb] - 570, 70, color="#c62828", lw=1, ls="--"); ax.text(71, eB + RB, "Stop A und B (ca. +150)", color="#c62828", fontsize=7, va="center")
ax.hlines(eB - 2 * RB, MI[jb] - 570, 70, color="#2e7d32", lw=1, ls="--"); ax.text(-28, eB - 2 * RB + 12, "Ziel A und B (2R = ca. 300)", color="#2e7d32", fontsize=7)
eA = O[j944 + 1]; RA = 0.25 * atr; slA = C[j944] + RA; tpA = C[j944] - 2 * RA
ax.plot([15], [eA], marker="v", color="#6a1b9a", ms=8); ax.text(17, eA - 50, "A short 09:45", color="#6a1b9a", fontsize=8)
hit = ii[(MI[ii] > 585) & (L[ii] <= tpA)]
if len(hit): ax.plot([MI[hit[0]] - 570], [tpA], marker="*", color="#2e7d32", ms=11); ax.text(MI[hit[0]] - 570 + 3, tpA + 15, f"Ziele erreicht {MI[hit[0]] // 60:02d}:{MI[hit[0]] % 60:02d}", color="#2e7d32", fontsize=8)
ticks = list(range(-30, 121, 15)); ax.set_xticks(ticks); ax.set_xticklabels([f"{(570 + t) // 60:02d}:{(570 + t) % 60:02d}" for t in ticks])
ax.set_xlim(-30, 120); ax.set_ylabel("Kurs (Punkte)"); ax.set_title(f"Beispiel Dienstag 17.11.2026, MNQ 1-Min (aus Ticks), ATR {atr:.0f} Punkte", fontsize=10)
ax.grid(alpha=0.25); fig.tight_layout(); fig.savefig(AUS + "beispiel_17_11.png"); plt.close(fig)
print(f"17.11.: ATR {atr:.1f}, Bewegung {mv:+.1f}, vL {vL}, B-Einstieg {MI[jb]}, A-Einstieg {eA}, Ziel A {tpA:.2f}, Stop A {slA:.2f}")

# ---------- (2) Kapitalkurve + Monate (Fassung 5, 3 MNQ je Bot, nur Ticks)
kal = np.array(sorted(set(int(t) for t in np.unique(TAG[MI == 600]) if t >= (pd.Timestamp("2024-12-01") - pd.Timestamp("2000-01-01")).days)))
varianten = (("Fassung 5 (3 MNQ je Bot)", dict(eine=False, bBis=720, limit=600.0), "#1565c0"), ("Fassung 4 (vorher)", {}, "#9e9e9e"))
fig, (a1, a2) = plt.subplots(2, 1, figsize=(8.2, 5.6), dpi=180, gridspec_kw=dict(height_ratios=[1.3, 1]))
for nm, ae, col in varianten:
    P = dict(g["BASIS"], **ae); X = g["regeln"](g["kandidaten"](P), P); y = X.groupby("tag").usd.sum().reindex(kal, fill_value=0.0)
    d = pd.Timestamp("2000-01-01") + pd.to_timedelta(kal, unit="D"); a1.plot(d, y.cumsum().values, color=col, lw=1.6 if "5" in nm else 1.1, label=nm)
    if "5" in nm:
        m = pd.Series(y.values, index=d).groupby(d.strftime("%Y-%m")).sum()
        a2.bar(range(len(m)), m.values, color=["#2e7d32" if v >= 0 else "#c62828" for v in m.values])
        a2.set_xticks(range(0, len(m), 2)); a2.set_xticklabels([s[5:] + "/" + s[2:4] for s in m.index[::2]], rotation=0, fontsize=7)
        print("Monate:", len(m), "positiv", int((m > 0).sum()), "Mittel", round(m.mean()), "min", round(m.min()), "max", round(m.max()))
a1.set_title("Kapitalkurve (Summe in $, strenge Kosten, nur Tickdaten 12/2024 - 11/2026)", fontsize=10); a1.legend(loc="upper left", fontsize=8); a1.grid(alpha=0.25)
a2.set_title("Ergebnis je Monat, Fassung 5 (3 MNQ je Bot)", fontsize=10); a2.axhline(0, color="black", lw=0.6); a2.grid(alpha=0.25, axis="y")
fig.tight_layout(); fig.savefig(AUS + "kapitalkurve.png"); plt.close(fig); print("Grafiken gespeichert in", AUS)
