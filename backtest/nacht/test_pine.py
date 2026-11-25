# Pruefprogramm fuer den Pine-Nachbau r585 (V3 Noise-Area, VB 85, V1 ORB). Aufruf: python3 nacht/test_pine.py
# Q1 V3: unabhaengige zweite Umsetzung (pandas, anderer Rechenweg) muss dieselben Trades liefern (Tag, Einstiegs-Minute, Richtung, Ausstiegs-Minute), MNQ 2024.
# Q2 Abschneide-Test INNERHALB des Tages (Schnitt 13:00 NY an 4 Tagen): alle Einstiege vor dem Schnitt identisch (V3, VB 85, V1).
# Q3 Gegenprobe: eine absichtlich zukunftsbehaftete V3-Variante (Band aus dem HEUTIGEN Tagesschluss) muss von Q2 erkannt werden.
import sys, os, warnings; sys.path.insert(0, "nacht"); warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
g = {"__name__": "modul"}; exec(open("nacht/r585_pine_vb85_3in1.py").read().split('ZR = ((')[0], g)
fehler = 0; SCR = "/tmp/claude-0/-home-user-chat-trading/753563d0-4c33-5f8a-8539-feba54a2882c/scratchpad/"
def melde(ok, txt):
    global fehler
    print(f"  {'OK    ' if ok else 'FEHLER'} {txt}", flush=True); fehler += 0 if ok else 1
class Rec:
    """Ausfuehrungs-Attrappe: merkt sich nur Einstieg/Richtung/Ausstieg."""
    def __init__(s): pass
    def handel(s, j, d, sl_abst=None, tp_abst=None, sl_abs=None, tp_abs=None, ende=None):
        return dict(pnl_tv=0.0, pnl_streng=0.0, aus_minute=ende if ende is not None else j, art=3, j=j, d=d)

D = g["laden"]("daten/mnq_1m_db.parquet")
print("Q1 V3 gegen unabhaengige pandas-Umsetzung (MNQ 2024)")
E1 = [(e["tag"], e["j"], e["d"], e["aus_minute"]) for e in g["v3_noise"](D, Rec(), (2024, 2024))]
F = pd.DataFrame({"i": np.arange(len(D["C"])), "tag": D["TAG"], "mi": D["MI"], "o": D["O"], "h": D["H"], "l": D["L"], "c": D["C"], "cr": D["CROH"], "adj": D["ADJ"],
                  "v": D["V"], "wt": D["WT"], "jahr": D["JAHR"]})
R_ = F[(F.mi >= 570) & (F.mi < 960)].copy()
gut = R_.groupby("tag").agg(n=("i", "size"), mi0=("mi", "first")); gut = gut[gut.mi0 == 570].index
R_ = R_[R_.tag.isin(gut)].copy()
R_["hlc3v"] = (R_.h + R_.l + R_.c) / 3 * R_.v; R_["cpv"] = R_.groupby("tag").hlc3v.cumsum(); R_["cv"] = R_.groupby("tag").v.cumsum(); R_["vwap"] = R_.cpv / R_.cv
tagi = R_.groupby("tag").agg(o=("o", "first"), o_r=("o", "first"), adj0=("adj", "first"), c_last=("c", "last"), i_last=("i", "last"))
tagi["o_r"] = tagi.o - tagi.adj0; tagi["vc"] = tagi.c_last.shift(1)
chk = R_[R_.mi.isin([m - 1 for m in range(600, 990, 30)])].copy(); chk["k"] = (chk.mi + 1 - 600) // 30
chk = chk.join(tagi[["o", "o_r", "vc"]].rename(columns={"o": "d_o", "o_r": "d_o_r", "vc": "d_vc"}), on="tag"); chk["move"] = (chk.cr / chk.d_o_r - 1).abs()
piv = chk.pivot_table(index="tag", columns="k", values="move"); sig = piv.rolling(14, min_periods=5).mean().shift(1)    # Mittel der 14 Vortage (je Uhrzeit)
# rolling ueber TAGE mit Luecken je Spalte: wie Pine/Original nur vorhandene Werte der letzten 14 Tage -> Original nimmt hist[-14:] (Tage), min 5 Werte
sig2 = piv.copy() * np.nan
for k in piv.columns:
    s = piv[k]
    sig2[k] = [s.iloc[max(0, q - 14):q].dropna().mean() if s.iloc[max(0, q - 14):q].notna().sum() >= 5 else np.nan for q in range(len(s))]
E2 = []
for tag, Gc in chk[chk.k <= 11].groupby("tag"):
    dt = pd.Timestamp("2000-01-01") + pd.Timedelta(days=int(tag))
    if dt.year != 2024 or Gc.wt.iloc[0] >= 5 or g["feiertag"](dt) or not np.isfinite(tagi.at[tag, "vc"]): continue
    o, vc = tagi.at[tag, "o"], tagi.at[tag, "vc"]; pos = 0; ein = None
    fe = F.index[(F.tag == tag) & (F.mi >= 960)]; ende = int(fe[0]) if len(fe) else int(F.index[F.tag == tag][-1])
    for _, r in Gc.sort_values("k").iterrows():
        s_ = sig2.at[tag, r.k]
        if not np.isfinite(s_): continue
        up, lo = max(o, vc) * (1 + s_), min(o, vc) * (1 - s_); sL, sS = max(up, r.vwap), min(lo, r.vwap); jn = int(r.i) + 1
        if pos == 1 and r.c < sL:
            E2.append((int(tag), ein, 1, jn)); pos = 0
            if r.c < lo: pos, ein = -1, jn
        elif pos == -1 and r.c > sS:
            E2.append((int(tag), ein, -1, jn)); pos = 0
            if r.c > up: pos, ein = 1, jn
        elif pos == 0:
            if r.c > up: pos, ein = 1, jn
            elif r.c < lo: pos, ein = -1, jn
    if pos != 0: E2.append((int(tag), ein, pos, ende))
E1s, E2s = set(E1), set(E2)
melde(E1s == E2s, f"V3 Trades: Original {len(E1s)}, unabhaengig {len(E2s)}, gemeinsam {len(E1s & E2s)}" + ("" if E1s == E2s else f" | nur Original {sorted(E1s - E2s)[:3]} | nur unabh. {sorted(E2s - E1s)[:3]}"))

print("Q2/Q3 Abschneide-Test innerhalb des Tages (13:00 NY) + Gegenprobe")
K = pd.read_parquet("daten/mnq_1m_db.parquet"); pt = SCR + "pine_schnitt.parquet"; DB = g["tagesbalken"](D)
def _v3_heute(D_, X, jahre):
    """absichtlich FALSCH: behaelt einen Einstieg nur, wenn der Kurs am letzten verfuegbaren RTH-Datenpunkt des Tages (Zukunft!) in Trade-Richtung ueber dem Einstieg liegt."""
    E = g["v3_noise"](D_, X, jahre); TAG = D_["TAG"]; MI = D_["MI"]; out = []
    for e in E:
        m = np.flatnonzero((TAG == e["tag"]) & (MI >= 570) & (MI < 960))
        if e["j"] < len(D_["O"]) and (D_["C"][m[-1]] - D_["O"][e["j"]]) * e["d"] > 0: out.append(e)
    return out
abw = {"V3": 0, "VB85": 0, "V1": 0, "boese": 0}; n_vgl = {"V3": 0, "VB85": 0, "V1": 0, "boese": 0}
TAGE = ("2024-03-12", "2024-06-18", "2024-10-09", "2025-01-15", "2025-04-23", "2025-08-20", "2025-11-05", "2026-02-24", "2026-05-13", "2026-08-12")
for tg in TAGE:
    cu = pd.Timestamp(f"{tg} 13:00", tz="America/New_York").tz_convert("UTC"); cu = int((cu - pd.Timestamp("1970-01-01", tz="UTC")).total_seconds())
    K[K.t < cu].to_parquet(pt); Dc = g["laden"](pt); n_c = len(Dc["C"]); DBc = g["tagesbalken"](Dc); jahr = int(tg[:4])
    for nm, fn in (("V3", lambda D_, DB_: g["v3_noise"](D_, Rec(), (jahr, jahr))), ("VB85", lambda D_, DB_: g["vb85"](D_, Rec(), DB_, (jahr, jahr))),
                   ("V1", lambda D_, DB_: g["v1_orb"](D_, Rec(), (jahr, jahr))), ("boese", lambda D_, DB_: _v3_heute(D_, Rec(), (jahr, jahr)))):
        a = sorted((e["j"], e["d"]) for e in fn(D, DB) if e["j"] < n_c - 1); b = sorted((e["j"], e["d"]) for e in fn(Dc, DBc) if e["j"] < n_c - 1)
        abw[nm] += 0 if a == b else 1; n_vgl[nm] += len([x for x in a if D["TAG"][x[0]] == (pd.Timestamp(tg) - pd.Timestamp("2000-01-01")).days])
melde(abw["V3"] == 0, f"V3: Einstiege vor dem Schnitt identisch an {len(TAGE)} Tagen (Abweichungen: {abw['V3']}, Einstiege am Schnitttag verglichen: {n_vgl['V3']})")
melde(abw["VB85"] == 0, f"VB 85: identisch (Abweichungen: {abw['VB85']}, am Schnitttag: {n_vgl['VB85']})")
melde(abw["V1"] == 0, f"V1 ORB: identisch (Abweichungen: {abw['V1']}, am Schnitttag: {n_vgl['V1']})")
melde(abw["boese"] >= 1, f"Gegenprobe (Einstieg nur, wenn spaeterer Tageskurs passt) erkannt an {abw['boese']}/{len(TAGE)} Tagen")
os.remove(pt); print(f"\nERGEBNIS: {fehler} Fehler")
