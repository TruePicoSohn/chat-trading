# Runde 345: RISIKO PRO TRADE (Nutzerwunsch). Statt fester Kontrakte (L2 P2 Rest 1): Kontrakte = abrunden(Risiko $ / (Stop-Abstand Pkt x 2 $)), max. 20 MNQ.
# Stop-Abstand je Trade wird beim Erzeugen mitgeschrieben (pfad/pfad_trail-Aufrufe 1:1 zu den Trade-Zeilen). Varianten: mind. 1 Kontrakt oder Trade auslassen.
# Bewertung wie r341/r342 + Spalten Zeitraum, Trades je Tag, PnL je Tag. Lucid: Eval-Risiko x Funded-Risiko.
import sys; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
src = open("nacht/r341.py").read(); exec(src.split("# ---- neue Bausteine")[0])
_pf, _pt = pfad, pfad_trail                                                  # vor r285 sichern (r285 hat eigenes pfad)
exec(open("nacht/r285.py").read().split("R = [pfad")[0].replace('exec(open("nacht/r240.py").read().split("P_ = PAR[")[0])', ""))
s342 = open("nacht/r342.py").read(); exec(s342[s342.index("def lucid_t(re, rf):"):s342.index("def bewerte(")])
REC = []
def pfad(dt, i, dr, stop_abst, *a, **k): REC.append(float(stop_abst)); return _pf(dt, i, dr, stop_abst, *a, **k)
def pfad_trail(dt, i, dr, dist, *a, **k): REC.append(float(dist)); return _pt(dt, i, dr, dist, *a, **k)
QO = {"L": 2, "P": 2, "C": 1, "B": 1, "W": 1, "N3": 1, "I": 1}
def roh(s):
    REC.clear()
    if s in ("P", "L"): rr = trades(s, SP if s == "P" else SL, QO[s], 0, 0, s)
    elif s == "C": rr = trades("C", SC, 1, 0, 0, "C")
    elif s == "B": rr = gen_B(1)
    elif s == "I": rr = gen_I(1)
    elif s == "W": rr = lib("W", "Kerze Three White Soldiers / Black Crows 1m", "Vorboerse", "R:15m-EMA20", "zeit", "gegen")
    else: rr = lib("N3", "Kerze Three White Soldiers / Black Crows 3m", "NY-Nachmittag", "B:ruhiger Vortag", "trail", "mit")
    assert len(rr) == len(REC), (s, len(rr), len(REC))
    out = [(s,) + tuple(x[1:]) + (dd,) for x, dd in zip(rr, REC)]
    if s in ("B", "C"): out = [x for x in out if x[1] not in NW]
    return out
RAW = {s: roh(s) for s in QO}
for s in QO:
    a = [x[:7] for x in RAW[s]]; assert all(abs(u[5] - v[5]) < 1e-6 for u, v in zip(a, ROWS[s])) and len(a) == len(ROWS[s]), s
print("Kontrolle: Trade-Zeilen mit Stop-Abstand = Original (alle Bausteine)", {s: (len(v), round(np.median([x[7] for x in v]), 1)) for s, v in RAW.items()}, flush=True)
def groesse(R, mind1, funded=False):
    out = []
    for s, rr in RAW.items():
        for x in rr:
            if R is None: c = (1 if (funded and s in ("L", "P")) else QO[s])
            else:
                c = min(int(R // (x[7] * 2.0)), 20)
                if c < 1:
                    if not mind1: continue
                    c = 1
            f = c / QO[s]; out.append(x[:5] + (x[5] * f, x[6] * f))
    return out
TA = np.array(TAGE_); per = np.where(TA < "2024-01-01", 0, np.where(TA < "2026-01-01", 1, 2)); pf = lambda v: v[v > 0].sum() / max(-v[v < 0].sum(), 1e-9)
def kz(name, rows_):
    pp, tt_, _ = konto_ex(rows_); lp = pp[per < 2]; tp_ = pp[per == 2]; eq = np.cumsum(pp)
    return dict(Variante=name, Zeitraum=f"{TAGE_[0][:7]}-{TAGE_[-1][:7]}", Trades=len(rows_), Trades_je_Tag=round(len(rows_) / len(TAGE_), 2), PnL_je_Tag=round(pp.mean()), PF_L=round(pf(pp[per == 0]), 2), PF_P=round(pf(pp[per == 1]), 2), PF_T=round(pf(tp_), 2),
                Sharpe_21_25=round(lp.mean() / (lp.std() + 1e-9) * np.sqrt(252), 2), Sharpe_2026=round(tp_.mean() / (tp_.std() + 1e-9) * np.sqrt(252), 2), Summe=round(pp.sum()), maxDD=round((eq - np.maximum.accumulate(eq)).min()), schl_Tag=round(tt_.min()))
rows = [kz("Heute: feste Kontrakte L2 P2 Rest 1", groesse(None, True))]
for R in (60, 100, 150, 200, 300, 400):
    for m1 in (True, False): rows.append(kz(f"Risiko {R} $ je Trade ({'mind. 1' if m1 else 'sonst auslassen'})", groesse(R, m1)))
A = pd.DataFrame(rows); pd.set_option("display.width", 320); print(A.to_string(index=False), flush=True)
L_ = []
for ev, fu in [(None, None)] + [(e, f) for e in (100, 150, 200, 300, 400) for f in (60, 100, 150, 200)]:
    re = groesse(ev, True); rf = groesse(fu, True, funded=True)
    z = dict(Eval=("heute" if ev is None else f"{ev} $"), Funded=("heute L1 P1" if fu is None else f"{fu} $")); z.update(lucid_t(re, rf)); L_.append(z); print(z, flush=True)
B = pd.DataFrame(L_); print(B.to_string(index=False)); A.to_csv("nacht/r345_risiko.csv", index=False); B.to_csv("nacht/r345_lucid.csv", index=False)
