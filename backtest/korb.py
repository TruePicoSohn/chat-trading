"""Gold-Trendkorb so, wie das Pine-Skript ihn handelt: 10 Signale auf 60m, Zielposition =
round(netto/10 * Budget/(ATR*Punktwert)), nur neu berechnet wenn sich das Netto-Signal aendert,
flat 16:10-18:00 New York, ganze Kontrakte, Gebuehr 0,62 $/Seite, 1 Tick Schlupf je Kontraktwechsel."""
import sys; sys.path.insert(0, "/tmp/claude-0/-home-user-chat-trading/753563d0-4c33-5f8a-8539-feba54a2882c/scratchpad/mgc")
import numpy as np, pandas as pd, lib, buch, guide, neu
mk = buch.Markt("MGC"); k = mk.K[60]; kh = lib.kerzen(mk.d, 240)
c = k["c"].to_numpy()
sig = {
  "golden": np.sign(buch.sma(c, 50) - buch.sma(c, 200)),
  "zweiMA": np.sign(buch.sma(c, 10) - buch.sma(c, 50)),
  "kanal":  buch.s_kanal(k, 50, "ausbruch"),
  "macd":   guide.s_macd(k),
  "ens4h":  neu.mit_htf_trend(neu.ensemble(k, 4), k, kh),
}
S = np.nan_to_num(np.vstack(list(sig.values())))
netto = S.sum(0) + np.clip(S, 0, None).sum(0)          # 5x beide + 5x nur Long
atr = k["atr"].to_numpy()
def lauf(budget, maxkt=30):
    i = mk.idx[60]; p_netto = np.where(i >= 0, netto[np.clip(i, 0, None)], 0); p_atr = np.where(i >= 0, atr[np.clip(i, 0, None)], np.nan)
    ziel = np.zeros(len(mk.t)); cur = 0; letzt = None
    for j in range(len(mk.t)):
        if not mk.frei[j]: cur = 0; letzt = None; ziel[j] = 0; continue
        if p_netto[j] != letzt and not np.isnan(p_atr[j]):
            q = budget / (p_atr[j] * mk.pv)
            cur = int(np.clip(np.round(p_netto[j] / 10 * q), -maxkt, maxkt)); letzt = p_netto[j]
        ziel[j] = cur
    pos = np.concatenate([[0], ziel[:-1]])            # Position waehrend Minute j (Auftrag zur Eroeffnung)
    wechsel = np.abs(np.diff(np.concatenate([[0], ziel])))
    pnl = pos * np.diff(np.concatenate([mk.o, [mk.c[-1]]]), prepend=0)[:len(pos)] * 0
    # Gewinn: Position von Minute j gehalten von Eroeffnung j bis Eroeffnung j+1
    diffo = np.diff(np.concatenate([mk.o, [mk.c[-1]]]))
    pnl = ziel * diffo * mk.pv - wechsel * (0.62 + mk.tick * mk.pv)
    s = pd.Series(pnl, index=pd.to_datetime(mk.t, unit="s"))
    tag = s.resample("D").sum(); mon = s.resample("ME").sum()
    eq = tag.cumsum(); dd = (eq.cummax() - eq).max()
    return mon, tag, dd, wechsel.sum() / 60
for b in (100, 200, 300, 500, 1000):
    mon, tag, dd, kt = lauf(b)
    print(f"Budget {b:5d} $/ATR: {mon.mean():+7.0f} $/Monat | {(mon>0).mean():.0%} Monate + | max. DD {dd:7.0f} $ | "
          f"Kontraktwechsel/Monat {kt:.0f} | " + " ".join(f"{y}:{v:+.0f}" for y, v in mon.groupby(mon.index.year).sum().items()))
mon, tag, dd, _ = lauf(300); tag.to_pickle(lib.HIER + "korb_tag_300.pkl")
