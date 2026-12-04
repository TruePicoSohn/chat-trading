# r807b: Abgleich ATAS-Sim (KernBotIBS, BAbstand 0 vs. 0,25; test/ mit dotnet run, mnq_2j.csv) gegen Python r804-H1 -> 72/72 gleich (04.12.2026).
# Sim: cd atas/KernBotIBS/test && dotnet run -c Release -- mnq_2j.csv h1_0.csv 1 0.62 BAbstand=0   (und BAbstand=0.25)
import numpy as np, pandas as pd
exec(open("nacht/r804a_kontext_analyse.py").read().rsplit('if __name__ == "__main__":', 1)[0])
def ein(f):
    F = pd.read_csv(f, parse_dates=["t_utc"]); F = F[F.kommentar.str.contains("KernB Einstieg")]
    ny = F.t_utc.dt.tz_localize("UTC").dt.tz_convert("America/New_York"); return set(zip(ny.dt.strftime("%Y-%m-%d"), np.where(F.richtung == "Kauf", 1, -1)))
a, b = ein("/tmp/claude-0/-home-user-chat-trading/753563d0-4c33-5f8a-8539-feba54a2882c/scratchpad/h1_0.csv"), ein("/tmp/claude-0/-home-user-chat-trading/753563d0-4c33-5f8a-8539-feba54a2882c/scratchpad/h1_0.25.csv"); weg = a - b; neu = b - a
D = lade("daten/mnq_1m_db.parquet"); D = vorbereiten(D)
T = kand(D, BASIS, False); T = T[T.bot == "B"]
T["ds"] = (pd.Timestamp("2000-01-01") + pd.to_timedelta(T.tag, "D")).dt.strftime("%Y-%m-%d"); T["ab"] = T.d * (T.kurs - (T.o930 - T.gap)) / T.atr
py = {(r.ds, r.d): r.ab for r in T.itertuples()}
print(f"C#: B-Einstiege ohne Filter {len(a)}, mit 0,25 {len(b)}, weggefallen {len(weg)}, neu {len(neu)}")
ok = [k for k in weg if k in py and py[k] < 0.25]; falsch = [ (k, round(py.get(k, np.nan), 3)) for k in weg if not (k in py and py[k] < 0.25)]
print(f"weggefallen und laut Python nah (<0,25): {len(ok)} | nicht erklaert: {falsch[:10]}")
behalten_nah = [(k, round(py[k], 3)) for k in b if k in py and py[k] < 0.25]
print(f"behalten obwohl Python nah: {len(behalten_nah)} {behalten_nah[:10]}")
