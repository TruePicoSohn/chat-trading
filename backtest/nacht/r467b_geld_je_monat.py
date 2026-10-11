# Runde 467b: Geld je Monat (Durchschnitt / bester / schlechtester Monat, 1 MNQ) fuer die MNQ-Bestenliste:
# Hochzonen-Dip (Kernregel r456), NFP-Fade (r462, X5 H120 Stop 2), Sitzungsplan (Trades aus r252).
import sys, re; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd

def zeig(name, s):
    s = s.sort_index(); alle = pd.period_range(s.index.min(), s.index.max(), freq="M").strftime("%Y-%m"); s = s.reindex(alle, fill_value=0.0)
    print(f"{name:38s} Monate {len(s):3d} | Schnitt {s.mean():+8,.0f} $ | bester {s.max():+8,.0f} $ ({s.idxmax()}) | schlechtester {s.min():+8,.0f} $ ({s.idxmin()}) "
          f"| Plus-Monate {(s > 0).mean():.0%} | Summe {s.sum():+,.0f} $", flush=True)

# --- Sitzungsplan (r252, je Baustein 1 Kontrakt; Plan-Groessen L x2, P x2)
d = pd.read_pickle("nacht/r252_trades.pkl")["NEU"]; gr = {"L": 2, "P": 2}
plan1 = []; plan = []
for k, v in (d.items() if len(sys.argv) < 2 else []):
    s = pd.Series([x[3] for x in v], index=[x[0][:7] for x in v]).groupby(level=0).sum()
    zeig(f"Sitzungsplan Baustein {k} (1 Kt)", s); plan1.append(s); plan.append(s * gr.get(k, 1))
if plan1: zeig("Sitzungsplan alle 7 (je 1 Kt)", pd.concat(plan1, axis=1).fillna(0).sum(axis=1))
if plan: zeig("Sitzungsplan Plan-Groessen (L2 P2 Rest 1)", pd.concat(plan, axis=1).fillna(0).sum(axis=1))

# --- NFP-Fade (r462)
_q462 = open("nacht/r462_nfp_fade_jahre.py").read(); exec(_q462[:_q462.rindex('\nif __name__')])
_m = _q462[_q462.rindex('\nif __name__'):]
_body = _m[_m.index("    B, t, DATEN"):_m.index("    fr = sorted")]
exec("\n".join(l[4:] for l in _body.splitlines()))
e = lauf(sorted(NFP), 5, 120, 2.0, 0.05)
zeig("NFP-Fade X5 H120 Stop2 (1 MNQ)", pd.Series([x for _, x in e], index=[dd[:7] for dd, _ in e]).groupby(level=0).sum())

# --- Hochzonen-Dip (Kernregel r456)
_s = open("nacht/r456_bester_wenig_jahre.py").read(); exec(_s[:_s.rindex('\nif __name__')])
B, t, DATEN = lade5(); G.update(vorbereiten2(B, t)); n = G["names"]; fi = {k: i for i, k in enumerate(n)}
print("DATEN-Beispiel:", DATEN[0])
mon = np.array([re.search(r"(\d{4})-?(\d{2})", str(x)).group(0)[:4] + "-" + re.search(r"(\d{4})-?(\d{2})", str(x)).group(2) for x in DATEN])[G["tag"]]
ind = dict(conds=[(fi["nacht_hoch_ab"], -1, 10), (fi["vortag_hoch_ab"], -1, 28), (fi["vol_verh"], -1, 73), (fi["r5"], -1, 13)],
           d=1, s=0, lk=0, v=0, st=STOP.index(4.0), zi=ZIEL.index(8.0), ze=ZEIT.index(240))
s = {}
for mo in sorted(set(mon)):
    idx = np.flatnonzero(mon == mo); s[mo] = handel(ind, idx[0], idx[-1] + 1).sum()
zeig("Hochzonen-Dip Kernregel (1 MNQ)", pd.Series(s))
print("FERTIG")
