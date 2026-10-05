# Runde 449: Krypto-Vorlauf (r431) auf 5 JAHREN echter MNQ-Daten (2021-09..2026-09) - r431 zeigte auf 9 Monaten PF1 1,25 vs. Zufall 1,10, aber nichts in Teil 2.
#   Gleiche 1.440 Varianten (BTC/ETH/SOL/Mittel x k x Schwelle x Modus x Sitzung x Ausstieg), 3-Teil-Split der 5 Jahre, Zufall: Krypto um 47 bzw. 6 Tage versetzt.
import sys; _s = open("nacht/r431_krypto_vorlauf.py").read(); exec(_s[:_s.rindex('\nif __name__')])
_s5 = open("nacht/r448_genetik_5jahre.py").read(); exec(_s5[_s5.index("def lade5"):_s5.rindex("\nif __name__")])
if __name__ == "__main__":
    pd.set_option("display.width", 250); B, t, DATEN = lade5(); MZ = mnq_z(B)
    KZ = {a: krypto(a, t) for a in ("btc", "eth", "sol")}; print("Abdeckung:", {a: f"{np.isfinite(KZ[a][1]).mean():.0%}" for a in KZ}, flush=True)
    Z1 = {f"{a.upper()} 1-Min": KZ[a][1] for a in KZ}; Z1["MNQ selbst 1-Min"] = MZ[1]
    print(korrelation(B, Z1).round(4).to_string(index=False), flush=True)
    R, top = suche(B, KZ, MZ, "ECHT 5 Jahre"); R.to_csv("nacht/r449_krypto_5j.csv", index=False)
    if len(top): print(top.round(2).to_string(index=False), flush=True)
    for vs in (47, 6): suche(B, {a: krypto(a, t, vs * 86400) for a in ("btc", "eth", "sol")}, MZ, f"ZUFALL (Krypto {vs} Tage versetzt)")
