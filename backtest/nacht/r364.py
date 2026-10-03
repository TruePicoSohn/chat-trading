# Runde 364: NEURECHNUNG MIT ECHTEN LUCID-GEBUEHREN. Lucid: MNQ 0,50 $ je Seite = 1,00 $ Runde (support.lucidtrading.com), bisher angenommen 2,48 $ Runde.
# Differenz 1,48 $ je Kontrakt und Runde wird zurueckaddiert. Schlupf bleibt (1 Tick je Seite bei Markt/Stop). Kandidaten wie r354 + Renko-6-System (r363-Zahlen umgerechnet).
import sys; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
from metriken import kennzahlen
exec(open("nacht/r354.py").read().split("# ---- B) Absorption auf Ticks")[0].replace("rows.append(z); print(z, flush=True)", "rows.append(z)"))
DIFF = 1.48
QS2 = {"L": 2, "P": 2, "C": 1, "B": 1, "W": 1, "N3": 1, "I": 1, "NFP": 1, "F": 1, "BR": 1}
def neu(rr, funded=False):
    out = []
    for r in rr:
        q = QS2.get(r[0], 1)
        if funded and r[0] in ("L", "P"): q = 1
        out.append(r[:5] + (r[5] + DIFF * q, r[6]))
    return out
rows2 = []
def add2(name, rr, rr_alt):
    a = angenommen(rr); b = angenommen(rr_alt)
    z_alt = kennzahlen([u for _, u in b], [t for t, _ in b], ALLE); z = kennzahlen([u for _, u in a], [t for t, _ in a], ALLE, name)
    z["PnL_je_Tag_alt(2,48$)"] = z_alt["PnL_je_Tag"]; z["PF_alt"] = z_alt["Profitfaktor"]; z["Winrate_alt"] = z_alt["Winrate"]; rows2.append(z)
plan = sum((ROWS[k] for k in alt), []); planF = sum(((ROWS_F[k] if k in ROWS_F else ROWS[k]) for k in alt), [])
add2("MNQ Plan heute", neu(plan), plan); add2("MNQ Plan Funded L1 P1", neu(planF, True), planF); add2("MNQ Plan + NFP", neu(plan + ROWS["NFP"]), plan + ROWS["NFP"])
z20 = [x for k in alt for r in ROWS[k] for x in nachspiel(r, QS[k], 20, 999)]
add2("MNQ Plan mit Ziel 20 + Wiedereinstieg", neu(z20), z20)
R = pd.DataFrame(rows2); pd.set_option("display.width", 350)
print(R[["Strategie", "Trades_je_Tag", "Winrate_alt", "Winrate", "PF_alt", "Profitfaktor", "PnL_je_Tag_alt(2,48$)", "PnL_je_Tag", "max_Verlustserie", "schlechtester_Tag", "max_Rueckgang"]].to_string(index=False))
R.to_csv("nacht/r364_lucid_gebuehren.csv", index=False)
# Renko 6 (r363): PF bei Kosten 1,0 Pkt (0,50 $ Gebuehr/Seite + 1 Tick Schlupf/Seite) und 0,5 Pkt (nur Gebuehr, Limit-Fuellung)
import glob
g = pd.read_csv("nacht/r363b_ideal.csv"); print("\nRenko-System r363b: Brutto je Trade -> PF bei Lucid-Kosten (1,0 Pkt mit Schlupf / 0,5 Pkt ohne Schlupf)")
for _, r in g.iterrows():
    br = r.Brutto_Pkt; w = float(r.Winrate_vor_Kosten.rstrip("%")) / 100; G_, V_ = r.Gewinner, r.Verlierer
    for c in (1.0, 0.5):
        pos = w * max(G_ - c, 0); neg = w * max(c - G_, 0) + (1 - w) * (-V_ + c); r[f"PF_{c}"] = round(pos / max(neg, 1e-9), 2)
    if r.Renko == 6: print(f"  {r.Sitzung:13s} Renko {r.Renko} Umkehr {r.Umkehr} {r.Fuellung:25s} brutto {br:+.2f} Pkt | PF bei 1,0 Pkt {r['PF_1.0']:.2f} | bei 0,5 Pkt {r['PF_0.5']:.2f}")
