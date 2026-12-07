# r974: Abgleich ATAS-Sim KernBotIBS v6 (ORB 5 Min nur EFF-Tage, Kern A 3/1 nach Vor-Eroeffnung) gegen Python r972/r973.
# Sim (atas/KernBotIBS/test, Minuten-CSV mit Volumen aus daten/mnq_1m_db.parquet, *_adj auf 0,25 gerundet):
#   dotnet bin/Release/net8.0/Sim.dll mnq_v6.csv v6_orb.csv 1 0.62 AAktiv=false BAktiv=false IbsAktiv=false TagesDeckel=0 NotAusGemeinsam=0 DeckelGemeinsam=false TagessperrePunkte=0
#   dotnet bin/Release/net8.0/Sim.dll mnq_v6.csv v6_voll.csv 1 0.62 IbsAktiv=false TagesDeckel=0 NotAusGemeinsam=0 DeckelGemeinsam=false
# Aufruf: cd backtest && python3 nacht/r974_atas_v6_abgleich.py <scratchpad-ordner>
import sys, numpy as np, pandas as pd, numba
exec(open("nacht/r804a_kontext_analyse.py").read().rsplit('if __name__ == "__main__":', 1)[0])
s70 = open("nacht/r870_orb_weiter.py").read(); exec(s70[s70.index("@numba.njit(cache=True)\ndef walk"):s70.index("def weiter(")].replace("@numba.njit(cache=True)", "@numba.njit"))
SP = sys.argv[1]; LOG = []
def q(s=""): print(s, flush=True); LOG.append(s)
D = vorbereiten(lade("daten/mnq_1m_db.parquet")); O_, H_, L_, C_, MI, TAG = (D[k] for k in ("O", "H", "L", "C", "MI", "TAG"))
EP = pd.Timestamp("2000-01-01")
P = pd.read_parquet("daten/mnq_1m_db.parquet", columns=["t", "v", "o", "c"]); ny = pd.to_datetime(P.t.to_numpy(), unit="s").tz_localize("UTC").tz_convert("America/New_York").tz_localize(None)
mm = ny.hour * 60 + ny.minute; s5 = (mm >= 570) & (mm < 575); g5 = P[s5].groupby(ny[s5].normalize()).agg(v=("v", "sum"), o=("o", "first"), c=("c", "last"), n_=("v", "size")); g5 = g5[g5.n_ >= 4]
eff = (g5.c - g5.o).abs() / g5.v; effr = eff / eff.rolling(20, min_periods=15).mean().shift(1)
u, st = np.unique(TAG, return_index=True); en = np.r_[st[1:], len(TAG)]; sp = []; Z = []
for tg, a, b in zip(u, st, en):                                     # wie r972, zusaetzlich Richtung/Einstieg/Ausstieg
    ii = np.arange(a, b); r = ii[(MI[ii] >= 570) & (MI[ii] < 960)]
    if len(r) < 300: continue
    w = r[MI[r] < 575]; e5 = r[MI[r] == 575]; ex = r[MI[r] == 955]
    if len(w) >= 4 and len(e5) and len(ex) and MI[w[0]] == 570 and len(sp) >= 14:
        A = float(np.mean(sp[-14:])); body = C_[w[-1]] - O_[w[0]]
        if abs(body) > 0.05 * A:
            d = 1 if body > 0 else -1; e = O_[e5[0]]; R = 0.1 * A
            x, _, _, art = walk(O_, H_, L_, C_, e5[0], 1, d, e, e - d * R, e + d * 10 * R, ex[0])
            Z.append(dict(ds=(EP + pd.Timedelta(days=int(tg))).strftime("%Y-%m-%d"), d=d, pkt=d * (x - e), art=art, eff=effr.get(EP + pd.Timedelta(days=int(tg)), np.nan)))
    sp.append(H_[r].max() - L_[r].min())
OR = pd.DataFrame(Z); OR = OR[OR.eff > 1].set_index("ds")
# ---------- Sim ORB
F = pd.read_csv(f"{SP}/v6_orb.csv", parse_dates=["t_utc"]); F["ds"] = F.t_utc.dt.tz_localize("UTC").dt.tz_convert("America/New_York").dt.strftime("%Y-%m-%d")
F["q"] = np.where(F.richtung == "Kauf", 1, -1) * F.menge
E = F[F.kommentar == "ORB Einstieg"].set_index("ds"); X = F[F.kommentar != "ORB Einstieg"].groupby("ds").agg(px=("preis", "last"), k=("kommentar", "last"))
S = pd.DataFrame({"d": np.sign(E.q), "e": E.preis}).join(X); S["pkt"] = S.d * (S.px - S.e)
gem = OR.index.intersection(S.index); nurPy = OR.index.difference(S.index); nurCs = S.index.difference(OR.index)
q(f"r974 - ORB-Teil (nur EFF-Tage) C#-Sim gegen Python, MNQ {OR.index.min()} - {OR.index.max()}")
q(f"  Python {len(OR)} Trades | C# {len(S)} | gemeinsam {len(gem)} | nur Python {len(nurPy)} | nur C# {len(nurCs)}")
q(f"  Richtung gleich {(OR.loc[gem, 'd'] == S.loc[gem, 'd']).mean():.1%} | Punkte je Trade: Python {OR.loc[gem, 'pkt'].mean():+.2f}, C# {S.loc[gem, 'pkt'].mean():+.2f} | |Diff| <= 1 Pkt: {((OR.loc[gem, 'pkt'] - S.loc[gem, 'pkt']).abs() <= 1).mean():.1%}")
q(f"  Summe Punkte gemeinsam: Python {OR.loc[gem, 'pkt'].sum():+,.0f} | C# {S.loc[gem, 'pkt'].sum():+,.0f} || alle: Python {OR.pkt.sum():+,.0f} | C# {S.pkt.sum():+,.0f}")
q(f"  Beispiele nur Python: {list(nurPy[:8])} | nur C#: {list(nurCs[:8])}")
gr = (OR.loc[gem, "pkt"] - S.loc[gem, "pkt"]).abs().sort_values(ascending=False)
q(f"  groesste Abweichungen: {[(k, round(OR.loc[k, 'pkt'], 1), round(S.loc[k, 'pkt'], 1)) for k in gr.index[:6]]}")
# ---------- Sim voll: Kern-A-Groesse nach Vor-Eroeffnung
V = pd.read_csv(f"{SP}/v6_voll.csv", parse_dates=["t_utc"]); V["ds"] = V.t_utc.dt.tz_localize("UTC").dt.tz_convert("America/New_York").dt.strftime("%Y-%m-%d")
KA = V[V.kommentar == "KernA Einstieg"].set_index("ds"); KA["d"] = np.where(KA.richtung == "Kauf", 1, -1)
o900 = pd.Series(O_[MI == 540], index=TAG[MI == 540]).groupby(level=0).first(); o930 = pd.Series(O_[MI == 570], index=TAG[MI == 570]).groupby(level=0).first()
o900.index = [(EP + pd.Timedelta(days=int(t))).strftime("%Y-%m-%d") for t in o900.index]; o930.index = [(EP + pd.Timedelta(days=int(t))).strftime("%Y-%m-%d") for t in o930.index]
soll = np.where(np.sign(o930.reindex(KA.index) - o900.reindex(KA.index)).to_numpy() == KA.d.to_numpy(), 3, 1)
q(f"\n  Kern A (voll, v6-Standard): {len(KA)} Einstiege | Menge wie Python-Regel (3 wenn 09:00->09:30 in Signalrichtung, sonst 1): {(KA.menge.to_numpy() == soll).mean():.1%} | 3er {int((KA.menge == 3).sum())}, 1er {int((KA.menge == 1).sum())}")
KB = V[V.kommentar == "KernB Einstieg"]; OV = V[V.kommentar == "ORB Einstieg"]
q(f"  Kern B: {len(KB)} Einstiege, Mengen {sorted(KB.menge.unique().tolist())} | ORB im Vollauf: {len(OV)} Einstiege (ORB-Lauf allein {len(S)})")
pv = V.groupby("ds").pos_nach.last(); q(f"  Position am Tagesende != 0: {int((pv != 0).sum())} Tage | gleichzeitig gegenlaeufig (Kern und ORB): {int(((V.pos_nach.shift(1).fillna(0) * V.pos_nach) < 0).sum())} Vorzeichenwechsel in einer Fuellung")
open("nacht/r974_log.txt", "w").write("\n".join(LOG) + "\n")
