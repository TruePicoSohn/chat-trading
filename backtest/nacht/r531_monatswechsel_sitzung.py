# Runde 531: Monatswechsel-Effekt als MFFU-taugliche EINZEL-SITZUNG (CME-Sitzung 18:00-17:00 NY): Kauf erste Sekunde nach 18:00 (Sitzungsbeginn), Verkauf 16:50.
# Rendite je Sitzung nach Position im Monat (Sitzung 1 = erster Handelstag des Monats; -1 = letzter). Gold 2013-26 (HistData) + Binance-Gold 12/2025-11/2026 zur Kontrolle.
# Kosten 0,35 $/oz. Ausgabe: $/oz je Sitzungsposition, Jahre plus fuer Sitzung 1/2/3, Vergleich mit allen anderen Sitzungen.
import numpy as np, pandas as pd
QU = [f"XAUH{j}" for j in (13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26)]
def sitzungen(q):
    k = pd.read_parquet(f"daten/hf/{q}_1s.parquet", columns=["c"]); ny = pd.to_datetime(k.index.to_numpy(), unit="s", utc=True).tz_convert("America/New_York")
    mi = (ny.hour * 60 + ny.minute).to_numpy(); tag = (ny + pd.Timedelta(hours=6)).strftime("%Y-%m-%d").to_numpy()
    df = pd.DataFrame({"tag": tag, "mi": mi, "c": k.c.to_numpy()})
    auf = df[(df.mi >= 1080) | (df.mi < 1020)].groupby("tag").c.first(); zu = df[(df.mi < 1010) | (df.mi >= 1080)]
    zu = zu[zu.mi < 1010].groupby("tag").c.last()
    return pd.concat([auf.rename("auf"), zu.rename("zu")], axis=1).dropna()
S = pd.concat([sitzungen(q) for q in QU]); S = S[~S.index.duplicated(keep="last")].sort_index(); S.index = pd.to_datetime(S.index); S = S[S.index.dayofweek < 5]
S["r"] = S.zu - S.auf - 0.35; per = S.index.to_period("M"); S["pos"] = S.groupby(per).cumcount() + 1; S["rpos"] = -(S.groupby(per).cumcount(ascending=False) + 1)
pf = lambda r: r[r > 0].sum() / -r[r < 0].sum() if (r < 0).any() else np.nan
print(f"{len(S)} Sitzungen {S.index[0]:%Y-%m}..{S.index[-1]:%Y-%m}; alle Sitzungen: Schnitt {S.r.mean():+.2f} $/oz, PF {pf(S.r.to_numpy()):.2f}")
for p in (1, 2, 3, 4, 5):
    g = S[S.pos == p]; j = g.groupby(g.index.year).r.sum()
    print(f"  Sitzung {p} des Monats: {len(g)} x, Schnitt {g.r.mean():+.2f} $/oz, Treffer {(g.r > 0).mean():.0%}, PF {pf(g.r.to_numpy()):.2f}, Jahre plus {(j > 0).sum()}/{len(j)}")
for p in (-1, -2):
    g = S[S.rpos == p]; j = g.groupby(g.index.year).r.sum()
    print(f"  Sitzung {p} (Monatsende): {len(g)} x, Schnitt {g.r.mean():+.2f} $/oz, Treffer {(g.r > 0).mean():.0%}, PF {pf(g.r.to_numpy()):.2f}, Jahre plus {(j > 0).sum()}/{len(j)}")
rest = S[(S.pos > 3) & (S.rpos < -1)]; print(f"  alle uebrigen Sitzungen: Schnitt {rest.r.mean():+.2f} $/oz, PF {pf(rest.r.to_numpy()):.2f}")
g = S[S.pos <= 2]; j = g.groupby(g.index.year).r.sum()
print("  Sitzung 1+2 je Jahr ($/oz):", " ".join(f"{y}:{v:+.0f}" for y, v in j.items()))
rng = np.random.default_rng(531); z = [S.r.sample(len(S[S.pos == 1]), random_state=int(rng.integers(1e9))).mean() for _ in range(2000)]
print(f"  Rang Sitzung 1 gegen Zufalls-Sitzungen: {np.mean(np.array(z) < S[S.pos == 1].r.mean()):.0%}")
B = sitzungen("XAU"); B.index = pd.to_datetime(B.index); B = B[B.index.dayofweek < 5]; B["r"] = B.zu - B.auf - 0.35; pb = B.index.to_period("M"); B["pos"] = B.groupby(pb).cumcount() + 1
print(f"Binance-Gold 12/2025-11/2026: Sitzung 1: {B[B.pos == 1].r.round(1).tolist()} | Schnitt {B[B.pos == 1].r.mean():+.2f} vs. alle {B.r.mean():+.2f} $/oz")
