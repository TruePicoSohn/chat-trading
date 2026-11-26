# r613: ATAS-Bot Kern-Bot F5 (atas/KernBotF5) gegen den Python-Backtest pruefen - nur Software-Test (nur 2021-heute).
# 1) MNQ-Minuten (rueckgerechnet) ab 2021-01-01 als CSV, 2) C#-Bot in der deterministischen Simulation (test/Program.cs) mit "nur eine Position" und
# Gebuehr 1,74 $ je Seite (= 1,74 Pkt je Rundturn wie im Backtest, fuer die Tagessperre), 3) Fuellungen zu Trades zusammensetzen,
# 4) Trade fuer Trade mit r606 (BASIS, eine=True) vergleichen ab 2021-02-01 (ATR-Vorlauf). Erwartet: A identisch; B bis auf 1 Tick
# (Bot steigt wie Pine 1 Tick HINTER dem Level ein, Backtest am Level; Stop/Ziel sind beide gleich weit entfernt) -> nur Zeitausstiege -0,25 Pkt.
import sys, subprocess, warnings; sys.path.insert(0, "nacht"); warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
exec(open("nacht/r606_verbessern_ab2021.py").read().rsplit('if __name__ == "__main__":', 1)[0])
SP = "/tmp/claude-0/-home-user-chat-trading/753563d0-4c33-5f8a-8539-feba54a2882c/scratchpad/"; TZ = "America/New_York"

K = pd.read_parquet("daten/mnq_1m_db.parquet", columns=["t", "o_adj", "h_adj", "l_adj", "c_adj"]).sort_values("t")
K = K[K.t >= int(pd.Timestamp("2021-01-01", tz=TZ).timestamp())]
K.to_csv(SP + "mnq_1m_2021.csv", index=False, header=["t", "o", "h", "l", "c"], float_format="%.6f")
r = subprocess.run(["dotnet", "run", "-c", "Release", "--project", "../atas/KernBotF5/test/Sim.csproj", "--", SP + "mnq_1m_2021.csv", SP + "kern_fills.csv", "1", "1.74"],
                   capture_output=True, text=True); print(r.stdout.strip(), r.stderr.strip()[-2000:])

F = pd.read_csv(SP + "kern_fills.csv"); F["t"] = pd.to_datetime(F.t_utc).dt.tz_localize("UTC").dt.tz_convert(TZ)
F["q"] = np.where(F.richtung == "Kauf", F.menge, -F.menge); z = []; offen = None
for f in F.itertuples():
    vor = f.pos_nach - f.q
    if vor == 0: offen = dict(t=f.t, bot=f.kommentar.split()[0].replace("Kern", ""), d=int(np.sign(f.q)), e=f.preis, menge=abs(f.q), aus=[], grund=[])
    else: offen["aus"].append((abs(f.q), f.preis)); offen["grund"].append(f.kommentar)
    if f.pos_nach == 0 and offen is not None:
        px = sum(a * b for a, b in offen["aus"]) / sum(a for a, _ in offen["aus"]); offen["x"] = px; offen["pkt"] = offen["d"] * (px - offen["e"]); offen["t_aus"] = f.t; z.append(offen); offen = None
E = pd.DataFrame(z); E["datum"] = E.t.dt.date; E["grund"] = E.grund.map(lambda g: " / ".join(sorted(set(g))))
assert ((E.menge == 3)).all(), "Bot-Trade nicht mit 3 Kontrakten"

# Python-Backtest (BASIS, eine=True), angenommene Trades MIT Richtung/Zeiten (Regeln wie g2["regeln"])
P = dict(BASIS, eine=True); T = kandidaten(P, 2021, 2026); acc = []
for tag, G in T.sort_values(["tag", "j_ein"]).groupby("tag"):
    of = []; an = []; n = 0
    for x in G.itertuples():
        of = [o for o in of if o.j_aus > x.j_ein]; geschl = sum(u for ja, u in an if ja <= x.j_ein)
        if geschl <= -P["limit"] or n >= P["maxT"] or of: continue
        u = x.pkt * 2 * 3; acc.append(dict(tag=tag, bot=x.bot, d=x.d, pkt_brutto=x.pkt + KOST, j_ein=x.j_ein, j_aus=x.j_aus)); of.append(x); an.append((x.j_aus, u)); n += 1
B = pd.DataFrame(acc); B["datum"] = (pd.Timestamp("2000-01-01") + pd.to_timedelta(B.tag, unit="D")).dt.date
ab = pd.Timestamp("2021-02-01").date(); E = E[E.datum >= ab]; B = B[B.datum >= ab]
M = E.merge(B, on=["datum", "bot", "d"], how="outer", indicator=True, suffixes=("_bot", "_py"))
gl = M[M._merge == "both"].copy(); gl["diff"] = gl.pkt - gl.pkt_brutto
print(f"\nTrades ab 2021-02-01: ATAS-Bot {len(E)}, Python {len(B)}, gleich (Tag+Bot+Richtung) {len(gl)}, nur Bot {int((M._merge == 'left_only').sum())}, nur Python {int((M._merge == 'right_only').sum())}")
for bot in ("A", "B"):
    g = gl[gl.bot == bot]; print(f"  {bot}: {len(g)} gleiche Trades | Pkt-Abweichung: identisch (|d|<0,01) {int((g['diff'].abs() < 0.01).sum())}, "
                                   f"genau -0,25 {int(np.isclose(g['diff'], -0.25).sum())}, sonst {int(((g['diff'].abs() >= 0.01) & ~np.isclose(g['diff'], -0.25)).sum())} | Summe Abweichung {g['diff'].sum():+.2f} Pkt")
ab_ = gl[(gl["diff"].abs() >= 0.01) & ~np.isclose(gl["diff"], -0.25)]
print("\nGroessere Abweichungen (erste 15):"); print(ab_[["datum", "bot", "d", "e", "x", "pkt", "pkt_brutto", "diff", "grund"]].head(15).to_string(index=False))
print("\nNur im Bot (erste 15):"); print(M[M._merge == "left_only"][["datum", "bot", "d", "e", "x", "pkt", "grund"]].head(15).to_string(index=False))
print("\nNur im Python-Backtest (erste 15):"); print(M[M._merge == "right_only"][["datum", "bot", "d", "pkt_brutto"]].head(15).to_string(index=False))
usd_bot = ((E.pkt - KOST) * 2 * 3).sum(); usd_py = ((B.pkt_brutto - KOST) * 2 * 3).sum(); mon = (pd.Timestamp("2026-11-23") - pd.Timestamp("2021-02-01")).days / 30.44
print(f"\nErgebnis 3 MNQ, Kosten 1,74 Pkt: ATAS-Bot {usd_bot:,.0f} $ ({usd_bot / mon:,.0f} $/Monat) | Python {usd_py:,.0f} $ ({usd_py / mon:,.0f} $/Monat)")
M.to_csv("nacht/r613_atas_vergleich.csv", index=False)
