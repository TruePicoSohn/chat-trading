# Runde 354: KANDIDATEN-UEBERSICHT mit den Standard-Kennzahlen (metriken.py): Winrate, Profitfaktor, laengste Gewinn-/Verlustserie, Trades/Tag, PnL/Tag, schlechtester Tag, Rueckgang.
# A) MNQ 1m 5 Jahre: Plan heute, Funded L1 P1, jeder Baustein, NFP/F/BR, Plan+NFP, Ziel 20 + Wiedereinstieg (fair, r347b). Netting wie konto_ex (Gegenposition ausgelassen).
# B) Absorption 2-Min auf MNQ-Ticks 09/2025-09/2026 (1 Lot 1:3, Haelfte+Ziel, Runner +1R; 500t zum Vergleich). C) BTC Ichimoku Long+Chop 1D (Binance Spot, 100 EUR).
import sys; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
from metriken import kennzahlen
src = open("nacht/r341.py").read(); exec(src.split("namen = list(ROWS)")[0])
def angenommen(rows):
    TR = sorted(rows, key=lambda r: (r[1], r[2])); out = []; offen = []; tag = None
    for r in TR:
        if r[1] != tag: tag = r[1]; offen = []
        offen = [o for o in offen if o[1] > r[2]]
        if any(o[0] != r[4] for o in offen): continue
        offen.append((r[4], r[3])); out.append((r[1], r[5]))
    return out
ALLE = list(TAGE_); rows = []
def add(name, rr):
    a = angenommen(rr); z = kennzahlen([u for _, u in a], [t for t, _ in a], ALLE, name); rows.append(z); print(z, flush=True)
alt = ["L", "P", "C", "B", "W", "N3", "I"]
add("MNQ Plan heute (L2 P2 C1 B1 W1 N3 I1)", sum((ROWS[k] for k in alt), []))
add("MNQ Plan Funded (L1 P1, Rest gleich)", sum(((ROWS_F[k] if k in ROWS_F else ROWS[k]) for k in alt), []))
for k in alt + ["NFP", "F", "BR"]: add(f"MNQ Baustein {k} allein", ROWS[k])
add("MNQ Plan + NFP", sum((ROWS[k] for k in alt + ["NFP"]), []))
s347 = open("nacht/r347b.py").read(); exec("def nachspiel(" + s347.split("def nachspiel(")[1].split("def rows_var(")[0])
QS = {"L": 2, "P": 2, "C": 1, "B": 1, "W": 1, "N3": 1, "I": 1}
add("MNQ Plan mit Ziel 20 + Wiedereinstieg", [x for k in alt for r in ROWS[k] for x in nachspiel(r, QS[k], 20, 999)])
# ---- B) Absorption auf Ticks
exec(open("nacht/r346b.py").read().split("FEN = {")[0])
from footprint import kerzen, kerzen_t
exec("def auftraege_t(" + open("nacht/r346c.py").read().split("def auftraege_t(")[1].split("NT = (")[0])
exec("@numba.njit\ndef handel_runner(" + open("nacht/r348c.py").read().split("def handel_runner(")[1].split("PL = {")[0])
VAR = {"Absorption 2-Min, 1 MNQ 1:3": ("Min", 2, 3.0, 3.0, 0, True), "Absorption 2-Min, 2 MNQ Haelfte 1,5R + Ziel 3R": ("Min", 2, 1.5, 3.0, 0, False),
       "Absorption 2-Min, 2 MNQ Ziel 3R + Runner (Stop +1R)": ("Min", 2, 3.0, 0.0, 2, False), "Absorption 500t, 1 MNQ 1:3": ("Tick", 500, 3.0, 3.0, 0, True)}
TR = {k: [] for k in VAR}; TT_ = []
for tag, f in zip(TAGE, FILES):
    x = pd.read_parquet(f, columns=["price", "size", "side", "t"])
    t930 = int(pd.Timestamp(f"{tag} 09:30", tz="America/New_York").tz_convert("UTC").value // 1_000_000)
    if (x.t >= t930).sum() < 1000: continue
    TT_.append(tag); cache = {}
    for nm, (typ, n, z1, z2, mo, halb) in VAR.items():
        if (typ, n) not in cache:
            if typ == "Min": K_, ts, px = kerzen(x, n, t930); ab = np.ones(len(K_["O"]), bool)
            else: K_, ts, px = kerzen_t(x, n); ab = K_["start"] >= t930
            sg = [(k, d) for k, d in signale2(K_, 0.05, "B") if ab[k] and k + 1 < len(K_["O"])]
            cache[(typ, n)] = (ts, px, (auftraege(K_, sg, 1, n) if typ == "Min" else auftraege_t(K_, sg, 1)) if sg else None)
        ts, px, a_ = cache[(typ, n)]
        if a_ is None: continue
        r_ = handel_runner(ts, px, a_[0], a_[1], a_[2], a_[3], z1, z2, mo, a_[4], t930 + 90 * 60000, 1.24)
        if halb: r_ = r_ / 2
        TR[nm] += [(tag, u * 2) for u in r_]
for nm, l in TR.items():
    z = kennzahlen([u for _, u in l], [t for t, _ in l], TT_, nm); rows.append(z); print(z, flush=True)
# ---- C) BTC Ichimoku Long + Chop (100 EUR, 1x, 0,1 % je Seite)
b = pd.read_parquet("daten/btc_binance_1m_247.parquet"); b.index = pd.to_datetime(b.t, unit="s", utc=True)
xb = b.resample("1D").agg(o=("o", "first"), h=("h", "max"), l=("l", "min"), c=("c", "last")).dropna(); h, l, c = xb.h.to_numpy(), xb.l.to_numpy(), xb.c.to_numpy()
tk = (pd.Series(h).rolling(9).max() + pd.Series(l).rolling(9).min()).to_numpy() / 2; kj = (pd.Series(h).rolling(26).max() + pd.Series(l).rolling(26).min()).to_numpy() / 2
sa = pd.Series((tk + kj) / 2).shift(26).to_numpy(); sb = ((pd.Series(h).rolling(52).max() + pd.Series(l).rolling(52).min()) / 2).shift(26).to_numpy()
tr = np.maximum(h - l, np.maximum(abs(h - np.r_[c[0], c[:-1]]), abs(l - np.r_[c[0], c[:-1]])))
chop = 100 * np.log10(pd.Series(tr).rolling(14).sum().to_numpy() / (pd.Series(h).rolling(14).max() - pd.Series(l).rolling(14).min()).to_numpy()) / np.log10(14)
pos = ((c > np.fmax(sa, sb)) & (tk > kj) & (chop < 50)).astype(int); bt = []; ein = None
for i in range(1, len(c)):
    if pos[i - 1] == 1 and ein is None: ein = c[i - 1]; e_i = i
    if ein is not None and (pos[i - 1] == 0 or i == len(c) - 1):
        bt.append((xb.index[i].tz_localize(None), (c[i - 1] / ein - 1 - 0.002) * 100)); ein = None
z = kennzahlen([u for _, u in bt], [t for t, _ in bt], xb.index.tz_localize(None).normalize(), "BTC Ichimoku Long + Chop 1D (je 100 EUR, in EUR)"); rows.append(z); print(z, flush=True)
R = pd.DataFrame(rows); R.to_csv("nacht/r354_kandidaten.csv", index=False); pd.set_option("display.width", 330); pd.set_option("display.max_colwidth", 60); print(R.to_string(index=False))
