# Runde 241b: BTC-Kandidaten aus r241 nach Nachrichtentagen (NFP/CPI/FOMC aus kalender.py) getrennt, Kosten 6 Bp.
import sys; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
src = open("nacht/r241.py").read().split("for kosten in")[0]; exec(src)
from kalender import NEWS
NEWSs = {str(d)[:10] for d in NEWS}
NYT = pd.to_datetime(T, unit="s", utc=True).tz_convert("America/New_York").strftime("%Y-%m-%d").to_numpy()
def split(name, res):
    a = np.array(res); idx = a[:, 0].astype(int); r = a[:, 1]; nw = np.array([NYT[i] in NEWSs for i in idx])
    for lab, m in (("Nachrichtentag", nw), ("ohne Nachricht", ~nw)):
        print(f"  {name:40s} {lab:15s} N {m.sum():4d} Ø {r[m].mean()*1e4:+6.1f} Bp PF {pf(r[m]):.2f}")
split("K Kapitulations-Kauf Z<=-4", halten(zk <= -4, 60, 6))
sigH = (C < vw - 2 * sd) & (RSI < 30) & (LSR < LQ20) & (FR < FM)
split("H verbesserte Hoss", list(lauf(O, H, L, C, sigH, 0.006, 0.035, 360, 0.00027, 0.0005)))
