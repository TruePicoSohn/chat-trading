# Runde 475: Eroeffnungs-/Nachrichten-Impulse fuer 30 s - 5 min auf 1-Sekunden-Daten aus Ticks.
# Zu festen NY-Uhrzeiten (02:00, 03:00, 08:20, 08:30, 09:30, 10:00, 14:00): Richtung der ersten w Sekunden (10/30/60) -> ab w+1 s
# h Sekunden halten (30/60/120/300), mit oder gegen die Richtung. Nur wenn die erste Bewegung >= 0,5 x Kosten (sonst kein Trade).
# Lernen bis 2026-06-30, Test ab 2026-07-01. Kosten wie r470.
import sys, numpy as np, pandas as pd
sys.path.insert(0, "nacht")
from r470_hf_signale import raster, KOSTEN
GRENZE = pd.Timestamp("2026-07-01").date(); rows = []
for a in sys.argv[1:]:
    s0, c, hi, lo, vb, vs, mb, ms, luecke = raster(a); k = KOSTEN[a]
    ny = pd.to_datetime(np.arange(len(c)) + s0, unit="s", utc=True).tz_convert("America/New_York")
    hm = ny.hour.to_numpy() * 3600 + ny.minute.to_numpy() * 60 + ny.second.to_numpy(); wd = ny.day_of_week.to_numpy(); datum = ny.date
    for uhr in ("02:00", "03:00", "08:20", "08:30", "09:30", "10:00", "14:00"):
        sek = int(uhr[:2]) * 3600 + int(uhr[3:]) * 60
        idx0 = np.flatnonzero((hm == sek) & (wd < 5))
        for w in (10, 30, 60):
            for h in (30, 60, 120, 300):
                i0 = idx0[idx0 + w + h + 2 < len(c)]
                i0 = i0[~luecke[i0 + w] & ~luecke[i0 + w + h + 1]]
                erst = c[i0 + w] - c[i0 - 1]; ok = np.abs(erst) >= 0.5 * k; i0, erst = i0[ok], erst[ok]
                if len(i0) < 30: continue
                r = (c[i0 + w + 1 + h] - c[i0 + w + 1]) * np.sign(erst); L = np.array([d < GRENZE for d in datum[i0]])
                for modus, sg in (("mit", 1), ("gegen", -1)):
                    rr = r * sg / k
                    rows.append({"asset": a, "uhr": uhr, "w_s": w, "h_s": h, "modus": modus, "n_L": int(L.sum()), "n_T": int((~L).sum()),
                                 "edge_L": rr[L].mean() - 1, "edge_T": rr[~L].mean() - 1, "treffer_T": (rr[~L] > 1).mean()})
    print(a, "fertig", flush=True)
e = pd.DataFrame(rows); e.to_csv("nacht/r475_eroeffnung.csv", index=False)
print(f"{len(e)} Varianten | netto Lernen > 0 UND netto Test > 0: {((e.edge_L > 0) & (e.edge_T > 0)).sum()} (bei Zufall ~25 % zu erwarten = {len(e) // 4})")
print("(edge = Netto-Ertrag je Trade in Vielfachen der Kosten)")
print(e[(e.edge_L > 0.5) & (e.edge_T > 0.5)].sort_values("edge_T", ascending=False).head(20).round(2).to_string(index=False))
