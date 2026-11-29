#!/usr/bin/env python3
# r776 (Nutzerfrage, beschreibende Nachrechnung): "Wenn es per ATR deutlich in eine Richtung laeuft -> schnell rein, bis 30 Min halten, danach direkt wieder rein."
# Signal: Bewegung der letzten N Minuten > k x ATR(1 Min, 30) x Wurzel(N) -> Einstieg naechste Minute in Richtung, Ausstieg nach h Minuten;
# wieder rein, sobald man flat ist und das Signal noch gilt. Nur innerhalb des Tages. Kosten: MNQ 0,75 Pkt, Gold 0,30 $/oz je Runde.
import numpy as np, pandas as pd
LOG = []
def p(*a):
    s = " ".join(str(x) for x in a); print(s, flush=True); LOG.append(s)

def lauf(tag, mi, o, c, rng_, N, k, h, kost, ab, bis, fade=False):
    atr = pd.Series(rng_).rolling(30).mean().shift(1).values
    mv = np.full(len(c), np.nan); mv[N:] = c[N:] - c[:-N]
    ok_sig = np.abs(mv) > k * atr * np.sqrt(N)
    res = []; i = N + 30; n = len(c)
    while i < n - h - 1:
        if mi[i] < ab or mi[i] > bis - h or tag[i + h + 1] != tag[i] or not ok_sig[i] or tag[i - N] != tag[i]:
            i += 1; continue
        d = np.sign(mv[i]) * (-1 if fade else 1)
        g = d * (c[i + h] - o[i + 1])
        res.append((tag[i], g - kost, g)); i = i + h          # nach dem Ausstieg (Minute i+h) sofort wieder pruefen -> "direkt wieder rein"
    return pd.DataFrame(res, columns=["tag", "netto", "brutto"])

def bericht(name, D, kost, einheit, ab, bis):
    for nm, fade in (("mit der Richtung", False), ("gegen (Vergleich)", True)):
        p(f"\n{name} - {nm}:  N  k   h | Trades/Tag | brutto je Trade | netto je Trade | PF netto 2021-23 / 2024-26 | Treffer")
        for N in (5, 15):
            for k in (1.5, 2.5):
                for h in (5, 15, 30):
                    R = lauf(*D, N, k, h, kost, ab, bis, fade=fade)
                    if len(R) < 50: continue
                    y = pd.to_datetime(R.tag, unit="D").dt.year
                    def pf(x): return x[x > 0].sum() / -x[x < 0].sum()
                    a, b = R[y <= 2023].netto, R[y >= 2024].netto
                    p(f"   {N:2d} {k:3.1f} {h:3d} | {len(R) / R.tag.nunique():9.1f}  | {R.brutto.mean():+8.2f} {einheit}  | {R.netto.mean():+8.2f} {einheit} |   {pf(a):.2f} / {pf(b):.2f}             | {100 * (R.netto > 0).mean():.0f} %")

# MNQ 1 Min, RTH 09:30-16:00 NY, rueckwaerts angepasste Preise
d = pd.read_parquet("daten/mnq_1m_db.parquet", columns=["t", "o_adj", "h_adj", "l_adj", "c_adj"]).sort_values("t").drop_duplicates("t")
z = pd.to_datetime(d.t, unit="s", utc=True).dt.tz_convert("America/New_York")
d = d[(z.dt.year >= 2021).values]; z = z[(z.dt.year >= 2021).values]
tag = ((z.dt.tz_localize(None).dt.normalize() - pd.Timestamp("1970-01-01")) // pd.Timedelta(days=1)).values; mi = (z.dt.hour * 60 + z.dt.minute).values
p(f"MNQ: {len(d):,} Minuten {z.iloc[0].date()} - {z.iloc[-1].date()}")
bericht("MNQ (Kosten 0,75 Pkt)", (tag, mi, d.o_adj.values, d.c_adj.values, (d.h_adj - d.l_adj).values), 0.75, "Pkt", 570, 959)
D = None
# Gold 1 Min (HistData, Zeit korrigiert, 2021-2026), nur Schlusskurse -> Einstieg = Schluss der Signal-Minute + 1 Min (Naeherung), 08:00-17:00 NY
g = pd.read_parquet("/tmp/claude-0/-home-user-chat-trading/753563d0-4c33-5f8a-8539-feba54a2882c/scratchpad/gold1m.parquet", columns=["c"])
zg = g.index.tz_convert("America/New_York"); cg = g.c.values.astype(float)
tg = ((zg.tz_localize(None).normalize() - pd.Timestamp("1970-01-01")) // pd.Timedelta(days=1)); mg = zg.hour * 60 + zg.minute
og = np.r_[cg[0], cg[:-1]]; rg = np.abs(np.diff(cg, prepend=cg[0]))
p(f"\nGold: {len(g):,} Minuten {zg[0].date()} - {zg[-1].date()}")
bericht("GOLD (Kosten 0,30 $/oz)", (np.asarray(tg), np.asarray(mg), og, cg, rg), 0.30, "$", 480, 1020)
open("nacht/r776_log.txt", "w").write("\n".join(LOG) + "\n")
