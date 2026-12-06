# r864 (Pruefung, keine Auswahl): MT5-Test BTC-Plan-EA 2026 (Vantage, Teil1 + Long20 + Teil2 + TREND) gegen Python r855/r856.
# Aufruf: cd backtest/nacht && python3 -I r864_mt5_btc.py ../mt5_berichte/2026-12-06_FTMO_BTC_2026_neuer_Bot_1.22_pf.xlsx
import sys, openpyxl, pandas as pd, numpy as np, warnings; warnings.filterwarnings("ignore")
LOG = []
def q(s=""): print(s, flush=True); LOG.append(s)
pf = lambda x: x[x > 0].sum() / max(-x[x < 0].sum(), 1e-9)
rows = [list(r) for r in openpyxl.load_workbook(sys.argv[1], read_only=True, data_only=True).worksheets[0].iter_rows(values_only=True)]
k = [i for i, r in enumerate(rows) if r[0] == "Trades"][0]
T = pd.DataFrame([r[:13] for r in rows[k + 2:] if r[2] and r[3] in ("buy", "sell") and r[4] in ("in", "out")],
                 columns=["zeit", "nr", "sym", "typ", "ri", "vol", "px", "auftrag", "komm", "swap", "gew", "konto", "kom"])
T["zeit"] = pd.to_datetime(T.zeit, format="%Y.%m.%d %H:%M:%S"); T["vol"] = T.vol.astype(float)
teil = lambda c: "TREND" if "TREND" in c else "T1" if "Teil1" in c else "T2" if "Teil2" in c else "?"
offen, E = [], []
for r in T.itertuples():
    c = r.kom if isinstance(r.kom, str) else ""
    if r.ri == "in": offen.append(dict(teil=teil(c), d=1 if r.typ == "buy" else -1, vol=r.vol, t=r.zeit, px=r.px, konto=r.konto)); continue
    d = -1 if r.typ == "buy" else 1; kand = [p for p in offen if p["d"] == d and abs(p["vol"] - r.vol) < 1e-9]
    # Ausstiegs-Zuordnung: sl -> Teil1 (nur Teil1 hat Stop); 03:00 Server -> Teil1-Long (20:00 NY); 23:00 -> Teil2 vor Teil1; sonst TREND
    pref = ["T1"] if c.startswith("sl") else ["T1"] if r.zeit.hour == 3 else ["T2", "T1"] if r.zeit.hour == 23 else ["TREND"]
    w = next((p for t_ in pref for p in kand if p["teil"] == t_), kand[0] if kand else None)
    if w is None: q(f"WARNUNG kein Einstieg zu {r.zeit}"); continue
    offen.remove(w); E.append(dict(teil=w["teil"], d=w["d"], ein=w["t"], aus=r.zeit, gew=r.gew + r.komm + r.swap, swap=r.swap, konto=w["konto"], px_ein=w["px"], px_aus=r.px))
E = pd.DataFrame(E); E["R"] = E.gew / (0.00625 * E.konto)
q(f"r864 - MT5 BTC-Plan-EA 2026 (Vantage, bis 27.11.): {len(E)} Trades, offen am Ende {len(offen)}, Summe {E.gew.sum():+,.0f} EUR, PF {pf(E.gew):.2f}, Swap {E.swap.sum():+,.0f}")
q(E.groupby("teil").gew.agg(["count", "sum", lambda x: (x > 0).mean(), pf]).set_axis(["n", "Summe", "Treffer", "PF"], axis=1).round(2).to_string())
# --- Python r855 (US-Vormittag) bis Datenende
R = pd.read_parquet("r855_R.parquet"); R = R[R.index >= "2026-01-01"]; ende = R.index.max()
E["tag"] = (E.ein - pd.Timedelta(hours=7)).dt.normalize()          # Einstieg 18:00 Server = 11:00 NY, gleicher Kalendertag
for nm, sp in (("T1", "T1|L20"), ("T2", "T2|Basis")):
    m = E[(E.teil == nm) & (E.tag <= ende)].set_index("tag"); p = R[sp].dropna()
    beide = m.index.intersection(p.index); nur_m = m.index.difference(p.index); nur_p = p.index.difference(m.index)
    x = pd.DataFrame({"mt5": m.R.reindex(beide), "py": p.reindex(beide)})
    gl = (np.sign(x.mt5) == np.sign(x.py)).mean()
    q(f"\n  {nm} bis {ende.date()}: MT5 {len(m)} Trades, Python {len(p)} | gleiche Tage {len(beide)} | nur MT5 {len(nur_m)} {list(nur_m.date)} | nur Python {len(nur_p)} {list(nur_p.date)}")
    q(f"     gleiche Tage: Summe MT5 {x.mt5.sum():+.1f} R / Python {x.py.sum():+.1f} R | PF {pf(x.mt5):.2f} / {pf(x.py):.2f} | Korr. {x.mt5.corr(x.py):.2f} | Vorzeichen gleich {gl:.0%}")
    rich = (m.d.reindex(beide) == np.sign(R.loc[beide, "T1|Basis"].fillna(0)).replace(0, np.nan)).mean() if False else None
    ab = (x.mt5 - x.py).abs().sort_values(ascending=False).head(4)
    q("     groesste Abweichungen: " + ", ".join(f"{t.date()} MT5 {x.mt5[t]:+.2f} Py {x.py[t]:+.2f}" for t in ab.index))
# --- Python r856 TREND (Ausstiegstag-Index, % vom Kurs)
S = pd.read_parquet("r856_serien.parquet")["T1"].dropna(); S = S[S.index >= "2026-01-01"]
mt = E[E.teil == "TREND"]
q(f"\n  TREND: MT5 {len(mt)} Trades, Summe {mt.gew.sum():+,.0f} EUR | Python {len(S)} abgeschlossene Trades 2026 bis {ende.date()}, Summe {100 * S.sum():+.1f} % vom Kurs (x 20 % Nennwert = {20000 * S.sum():+,.0f} $)")
for r in mt.itertuples(): q(f"     MT5 {r.ein:%Y-%m-%d} -> {r.aus:%Y-%m-%d} {100 * (r.px_aus / r.px_ein - 1):+6.1f} % Kurs | {r.gew:+8,.0f} EUR")
for t, v in S.items(): q(f"     Py  Ausstieg {t.date()} {100 * v:+6.1f} % (nach Kosten)")
ok = E[E.aus <= ende + pd.Timedelta(days=1)]; spaet = E[E.ein > ende + pd.Timedelta(days=1)]
q(f"\n  MT5 bis Python-Datenende: {ok.gew.sum():+,.0f} EUR (PF {pf(ok.gew):.2f}) | danach (30.10.-27.11.) {spaet.gew.sum():+,.0f} EUR in {len(spaet)} Trades")
E.to_csv("r864_mt5_trades.csv", index=False); open("r864_log.txt", "w").write("\n".join(LOG) + "\n")
