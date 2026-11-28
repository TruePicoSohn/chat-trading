# r710: ATAS-Bot VAAbsorption (Tick-Simulation) gegen Python r699 Nutzer-Variante (1 Min, Haelfte POC + Runner) - Trade fuer Trade.
import pandas as pd, numpy as np
S = "/tmp/claude-0/-home-user-chat-trading/753563d0-4c33-5f8a-8539-feba54a2882c/scratchpad/r710/"
P = pd.read_csv(S + "python_trades.csv"); P["zeit"] = pd.to_datetime(P.t, unit="ns"); P["sek"] = P.zeit.dt.floor("s")
rows = []
for blk in ("2025-03", "2026-02"):
    F = pd.read_csv(S + f"fills_{blk}.csv"); F["zeit"] = pd.to_datetime(F.t_utc)
    for i in F.index[F.kommentar == "VAAbs Einstieg"]:
        e = F.loc[i]; d = 1 if e.richtung == "Kauf" else -1; aus = []; j = i + 1
        while j < len(F) and F.loc[j].kommentar != "VAAbs Einstieg": aus.append(F.loc[j]); j += 1
        pts = sum(d * (a.preis - e.preis) * a.menge for a in aus) / e.menge
        stop = [a.preis - (d * -0.25) for a in aus if a.kommentar == "VAAbs Stop"]        # Stop-Fuellung = Stop - 1 Tick
        rows.append(dict(zeit=e.zeit, d=d, ein=e.preis, pts_bot=round(pts, 2), aus="/".join(a.kommentar.replace("VAAbs ", "") for a in aus)))
B = pd.DataFrame(rows); B["sek"] = B.zeit.dt.floor("s")
M = P.merge(B, on="sek", how="outer", suffixes=("_py", "_bot"), indicator=True)
pd.set_option("display.width", 220)
print(M[["sek", "tag", "d_py", "d_bot", "R", "pts", "pts_bot", "aus", "_merge"]].to_string(index=False))
both = M[M._merge == "both"]
print(f"\nPython {len(P)} Trades, Bot {len(B)} Trades, gleiche Sekunde {len(both)}, gleiche Richtung {(both.d_py == both.d_bot).sum()}, "
      f"Punkte gleich (+-0,01) {(abs(both.pts - both.pts_bot) < 0.01).sum()}")
