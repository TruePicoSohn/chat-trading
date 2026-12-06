# r853: wie r824, zusaetzlich Teil ORB (Kommentar "ORB5"). Aufruf: python3 -I r853_mt5_orb.py <bericht.xlsx> <trades.csv>
# Liest einen MT5-Strategietesterbericht (xlsx), ordnet jeden Ausstieg seinem Einstieg zu (Hedging-Buch) und summiert je Bot-Teil.
import sys, openpyxl, pandas as pd, numpy as np, warnings; warnings.filterwarnings("ignore")
rows = [list(r) for r in openpyxl.load_workbook(sys.argv[1], read_only=True, data_only=True).worksheets[0].iter_rows(values_only=True)]
k = [i for i, r in enumerate(rows) if r[0] == "Trades"][0]
T = pd.DataFrame([r[:13] for r in rows[k + 2:] if r[2] and r[2] != "balance" and r[4] in ("in", "out")],
                 columns=["zeit", "nr", "sym", "typ", "ri", "vol", "px", "auftrag", "komm", "swap", "gew", "konto", "kom"])
T["zeit"] = pd.to_datetime(T.zeit, format="%Y.%m.%d %H:%M:%S"); T["vol"] = T.vol.astype(float)
def teil(c):
    c = c if isinstance(c, str) else ""
    if c.startswith("Kern"): return "Kern"
    if c.startswith("V3"): return "V3"
    if c.startswith("FVG"): return "FVG"
    if c.startswith("ORB"): return "ORB"
    if c[:1] == "D" and c[1:3].isdigit(): return "R9"
    return None
# SL/TP je Einstieg aus der Orders-Tabelle (Auftrag -> sl, tp)
ko = [i for i, r in enumerate(rows) if r[0] == "Orders"][0]
O = {r[1]: (r[7], r[8]) for r in rows[ko + 2:k] if r[1] is not None}                # Spalten: 6 Preis, 7 SL, 8 TP
offen = []; erg = []
for r in T.itertuples():
    if r.ri == "in":
        sl, tp = O.get(r.auftrag, (None, None)); offen.append(dict(teil=teil(r.kom), d=1 if r.typ == "buy" else -1, vol=r.vol, sl=sl, tp=tp, t=r.zeit, kom=r.kom, px=r.px)); continue
    d = -1 if r.typ == "buy" else 1                                    # Ausstieg Kauf = Short-Position
    kand = [p for p in offen if p["d"] == d and abs(p["vol"] - r.vol) < 1e-9]
    c = r.kom if isinstance(r.kom, str) else ""; wahl = None
    if c[:3] in ("sl ", "tp "):
        q = float(c[3:]); wahl = next((p for p in kand if abs(float((p["sl"] if c[:2] == "sl" else p["tp"]) or -1) - q) < 0.02), None)
        if wahl is None: print("WARNUNG kein SL/TP-Treffer", r.zeit, c)
    if wahl is None and kand:
        m = r.zeit.minute; pref = ["V3"] if m in (29, 59) or (r.zeit.hour == 23 and m <= 1) else ["Kern", "FVG", "R9", "V3"]
        if r.zeit.hour == 22 and m == 58 or r.zeit.hour == 19 and m == 58: pref = ["R9"]
        wahl = next((p for t_ in pref for p in kand if p["teil"] == t_), kand[0])
    if wahl is None: wahl = dict(teil="?", t=r.zeit, kom="?")
    else: offen.remove(wahl)
    erg.append(dict(teil=wahl["teil"], ein=wahl["t"], aus=r.zeit, gew=r.gew + r.komm + r.swap, swap=r.swap, kom_ein=wahl["kom"], kom_aus=c, d=wahl.get("d"), px_ein=wahl.get("px"), px_aus=r.px, sl=wahl.get("sl")))
E = pd.DataFrame(erg); E.to_csv(sys.argv[2], index=False)
pf = lambda x: x[x > 0].sum() / -x[x < 0].sum()
print(f"Trades {len(E)}, nicht zugeordnet {(E.teil == '?').sum()}, offen am Ende {len(offen)}, Swap gesamt {T.swap.astype(float).sum():.0f}")
print(E.groupby("teil").gew.agg(["count", "sum", lambda x: (x > 0).mean(), pf]).rename(columns={"<lambda_0>": "treffer", "<lambda_1>": "PF"}).round(2).to_string())
