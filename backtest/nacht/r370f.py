# Runde 370f: Nacht-Paket v2 – NUR Lern-Entscheidungen: Asien R24 Sw5 1 Tick Z3 + London R24 Sw5 Retr 0,382 Z4 (beste Lern-Regeln je Sitzung, Ruecksetzer-Kauf).
# Psychologie-Filter "ruhiger Ruecksetzer": Tempo (Steine je 5 min) <= Lern-Median bzw. -60%-Quantil der Sitzung (im Lernen gepoolt: ruhig PF 1,21, hektisch 0,90).
import sys; sys.argv = ["x"]
src = open("nacht/r370e.py").read(); exec(src.split("# ---------- 1) Rollfehler")[0])
WAHL = {"Asien": ("24", 5, (0, 0.0), 3, 0), "London": ("24", 5, (1, 0.382), 4, 0)}
K = []; LU = []
for q in (None, 0.5, 0.6):
    S = {}; info = []
    for sn, c in WAHL.items():
        ci = DAT[sn]["cfg"].index(c); A = teil(sn, ci); nL = DAT[sn]["nL"]
        if q is not None:
            th = np.quantile(A[A[:, 1] < nL][:, 6 + MERK.index("tempo")], q); A = A[A[:, 6 + MERK.index("tempo")] <= th]; info.append(f"{sn} Tempo <= {th:.0f}")
        for r in A:
            d = pd.Timestamp(DAT[sn]["tage"][int(r[1])]) + (pd.offsets.BDay(1) if sn == "Asien" else pd.Timedelta(0)); S.setdefault(d, []).append((r[5], (r[2] - 0.5) * 2))
    alle = sorted(pd.Timestamp(t) for t in DAT["London"]["tage"]); grenze = alle[int(len(alle) * 2 / 3)]
    tr = [(d, v) for d in alle for _, v in sorted(S.get(d, []))]; nm = "Nacht v2 " + ("ohne Filter" if q is None else f"ruhig (Tempo-Quantil {q}): " + ", ".join(info))
    for teilname, sel in (("LERNEN", lambda d: d < grenze), ("TEST", lambda d: d >= grenze), ("GESAMT", lambda d: True)):
        K.append(kennzahlen([v for d, v in tr if sel(d)], [d for d, v in tr if sel(d)], [d for d in alle if sel(d)], f"{nm} | {teilname}"))
    pe = np.array([sum(v for _, v in S.get(d, [])) for d in alle]); te_ = np.array([min(0, np.cumsum([0] + [v for _, v in sorted(S.get(d, []))]).min()) for d in alle])
    print(nm, "Monate:", pd.Series(pe, index=alle).resample("ME").sum().round().astype(int).tolist())
    for m in (1, 2): z_ = lucid(None, pe * m, te_ * m, m); z_["Strategie"] = nm[:40]; LU.append(z_)
print(pd.DataFrame(K).to_string(index=False)); print(); print(pd.DataFrame(LU).to_string(index=False))
