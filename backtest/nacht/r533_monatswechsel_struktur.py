# Runde 533: Struktur des Gold-Monatswechsels (2009-2026, 18 Jahre Ticks): Einstieg am Schluss von Tag -3/-2/-1 (relativ zum Monatsende), Ausstieg Tag +1..+4;
# Rendite je Monat des Jahres; Long/Short-Vergleich (Short am Monatsende?). Kosten 0,35 $ + 4 %/Jahr Finanzierung. Zeigt, ob der Effekt an der Monatsgrenze sitzt.
import numpy as np, pandas as pd
qs = [f"XAUH{j:02d}" for j in range(9, 27)]; teile = []
for q in qs:
    k = pd.read_parquet(f"daten/hf/{q}_1s.parquet", columns=["c"]); ny = pd.to_datetime(k.index.to_numpy(), unit="s", utc=True).tz_convert("America/New_York")
    tag = (ny + pd.Timedelta(hours=7)).strftime("%Y-%m-%d"); teile.append(pd.Series(k.c.to_numpy(), index=tag).groupby(level=0).last())
C = pd.concat(teile); C = C[~C.index.duplicated(keep="last")].sort_index(); C.index = pd.to_datetime(C.index); C = C[C.index.day_of_week < 5]
per = C.index.to_period("M"); erst = np.flatnonzero(np.r_[True, per[1:] != per[:-1]])[1:]
def rend(e, a):
    ok = (e >= 0) & (a < len(C)); e, a = e[ok], a[ok]
    return (C.iloc[a].to_numpy() - C.iloc[e].to_numpy() - 0.35) / C.iloc[e].to_numpy() - 0.04 / 365 * (C.index[a] - C.index[e]).days.to_numpy(), C.index[e]
print(f"{len(C)} Tage {C.index[0]:%Y-%m}..{C.index[-1]:%Y-%m}, {len(erst)} Monatswechsel")
print("Mittlere Rendite % je Einstieg (Schluss Tag -3/-2/-1 vor dem 1. Handelstag) x Ausstieg (Schluss Tag +1..+4):")
for ein_off in (3, 2, 1):
    z = []
    for aus_off in (0, 1, 2, 3):
        r, _ = rend(erst - ein_off, erst + aus_off); z.append(f"+{aus_off + 1}: {r.mean() * 100:+.3f} ({(r > 0).mean():.0%})")
    print(f"  Einstieg Tag -{ein_off}: " + " | ".join(z))
r, d = rend(erst - 1, erst); m = pd.Series(r * 100, index=d.month + 1).groupby(level=0).agg(["mean", "count"])
m.index = [(i - 1) % 12 + 1 for i in m.index]
print("Tag-1-Rendite nach Monat (neuer Monat):", " ".join(f"{int(i)}:{v:+.2f}" for i, v in m.sort_index()["mean"].items()))
r2, d2 = rend(erst - 3, erst - 1)
print(f"Monatsende Tag -3 -> -1 (2 Tage vor dem Wechsel): Mittel {r2.mean() * 100:+.3f} %, Treffer {(r2 > 0).mean():.0%} (Short waere {-r2.mean() * 100 - 0.035:+.3f} % abzgl. Kosten)")
