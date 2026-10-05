# Runde 424: Pruefung der in r423 gefundenen, lesbaren Regel "RUHIGER BRUCH": CHoCH nur handeln, wenn das Orderflow-Delta der letzten Minute
#   (in Trade-Richtung, normiert auf Volumen) klein ist (kein Schub/Panik), optional + ruhige letzte 15 Min (Spanne). Feste Schwellen, alle Boxen, Lernen Jan-Jun / Test Jul-Sep.
import sys; _s = open("nacht/r423_csv_analyse.py").read(); exec(_s[:_s.index("def main():")])
def main():
    Z = pd.Timestamp("2026-01-02"); A = {k: [] for k in ("px", "am", "vw", "cd", "cv", "op")}; cdo = 0.0; cvo = 0.0
    for f in sorted(glob.glob(P + "trades_london/*.parquet")):
        tg_ = os.path.basename(f)[:10]; r = lade_tag_ml(tg_)
        if r is None: continue
        px_, mi_, vw_, cd_, cv_, op_ = r; d0 = (pd.Timestamp(tg_) - Z).days
        A["px"].append(px_); A["am"].append(mi_ + d0 * 1440); A["vw"].append(vw_); A["cd"].append(cd_ + cdo); A["cv"].append(cv_ + cvo); A["op"].append(np.full(len(px_), op_, np.float32))
        cdo += float(cd_[-1]); cvo += float(cv_[-1])
    g = globals(); g["px"] = np.concatenate(A["px"]); g["am"] = np.concatenate(A["am"]); g["vw"] = np.concatenate(A["vw"]); g["cd"] = np.concatenate(A["cd"]).astype(np.float64)
    g["cv"] = np.concatenate(A["cv"]).astype(np.float64); g["op"] = np.concatenate(A["op"]); del A; g["Z"] = Z
    src = open("nacht/r421_meta_ml.py").read(); i0 = src.index("    def merkmale"); i1 = src.index("    ERG = []"); exec("\n".join(l[4:] for l in src[i0:i1].splitlines()), g)
    rows = []
    for box, L in ((3.0, 5), (4.0, 5), (5.0, 5), (6.0, 7), (8.0, 5), (10.0, 5)):
        r, isig, dr, sw, seit, tempo = signale(px, am, box, L); ok = ~np.isnan(r); r, isig, dr, sw, seit, tempo = r[ok], isig[ok], dr[ok], sw[ok], seit[ok], tempo[ok]
        X = g["merkmale"](isig, dr, sw, seit, tempo, box); y = r * 2 - 1.0; mon = np.array([(Z + pd.Timedelta(minutes=int(x))).strftime("%Y-%m") for x in am[isig]])
        tr = mon <= "2026-06"; te = ~tr; nTL = len(set((am[isig[tr]] // 1440).tolist())); nTT = len(set((am[isig[te]] // 1440).tolist()))
        for nm, sel in (("alle CHoCH", np.ones(len(y), bool)), ("ruhig: delta1 <= 0,05", X.delta1.values <= 0.05), ("ruhig: delta1 <= 0,10", X.delta1.values <= 0.10),
                        ("Schub: delta1 > 0,10", X.delta1.values > 0.10), ("ruhig: delta1 <= 0,10 + Spanne15 <= Median", (X.delta1.values <= 0.10) & (X.spanne15.values <= np.median(X.spanne15.values[tr])))):
            rows.append(dict(Box=box, L=L, Regel=nm, Lernen_Tag=round((sel & tr).sum() / nTL, 1), PF_L=round(pf(y[sel & tr]), 2), Test_Tag=round((sel & te).sum() / nTT, 1),
                             PF_T=round(pf(y[sel & te]), 2), WR_T=f"{(y[sel & te] > 0).mean():.0%}", PnL_T_Tag=round(y[sel & te].sum() / nTT, 1)))
            print(rows[-1], flush=True)
    R = pd.DataFrame(rows); R.to_csv("nacht/r424_ruhiger_bruch.csv", index=False); pd.set_option("display.width", 250); print(); print(R.to_string(index=False))
main()
