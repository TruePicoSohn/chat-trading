# r677 B: Vorab nacht/r677_vorab.json (Commit f79fed7). Regeln mit >= 125 Trades/Jahr aus den bestaetigten Mechanismen:
# B1 GNF mit kleinerer Schwelle (Gold 2009-26), B2 BTC-Grundregel mit kleinerer Schwelle (BTC und ETH), B3 Anteil Handelstage V2 / GNF / V2+GNF (2021-26).
import sys, io, contextlib, warnings; warnings.filterwarnings("ignore"); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd
pf_ = lambda x: x[x > 0].sum() / max(-x[x < 0].sum(), 1e-12) if len(x) else np.nan
BL_G = [("2009-12", 2009, 2012), ("2013-16", 2013, 2016), ("2017-20", 2017, 2020), ("2021-23", 2021, 2023), ("2024-26", 2024, 2026)]
TAG0 = pd.Timestamp("2000-01-01")

if __name__ == "__main__":
    pd.set_option("display.width", 250); pd.set_option("display.max_columns", 30); rng = np.random.default_rng(6772)
    # ---------- B1 Gold
    G = pd.read_parquet("nacht/r677_gnf_alle.parquet"); jahre = (G.tag.max() - G.tag.min()) / 365.25; z = []
    for k in (0.0, 0.25, 0.5, 0.75):
        g = G[G.q > k]; net = g.mit.values; j = g.jahr.values; bl = [float(net[(j >= a) & (j <= b)].sum()) for _, a, b in BL_G]
        p95 = float(np.quantile([pf_(np.where(rng.random(len(net)) < 0.5, g.mit.values, g.gegen.values)) for _ in range(200)], 0.95)); js = pd.Series(net).groupby(j).sum()
        tj = len(net) / jahre; p = pf_(net); ok = tj >= 125 and p >= 1.15 and sum(b > 0 for b in bl) >= 4 and p > p95
        z.append(dict(k=k, Trades_Jahr=round(tj), Anteil_Tage=f"{100 * len(net) / len(G):.0f} %", PF=round(p, 3), Bl_pos=sum(b > 0 for b in bl), Bl=[round(b) for b in bl],
                      P95=round(p95, 3), Jahre_plus=f"{(js > 0).sum()}/{len(js)}", usd_MGC_Jahr=round(10 * net.sum() / jahre), Treffer=f"{100 * (net > 0).mean():.0f} %", zaehlt=ok))
    B1 = pd.DataFrame(z); print("B1 GOLD - GNF mit kleinerer Schwelle (2009-03..2026-11, Kosten 0,42 $/oz):"); print(B1.to_string(index=False))
    print("  Jahre k=0,25 ($/oz):", " ".join(f"{j}:{v:+.0f}" for j, v in pd.Series(G[G.q > 0.25].mit.values).groupby(G[G.q > 0.25].jahr.values).sum().items()), flush=True)
    # ---------- B2 Krypto (Code r674)
    m74 = {"__name__": "modul"}; exec(open("nacht/r674_btc_verbessern.py").read().rsplit('if __name__ == "__main__":', 1)[0], m74)
    MK = {s: m74["markt"](s) for s in ("BTC", "ETH")}; z = []
    for k in (0.0, 0.25, 0.5, 1.0):
        oks = []
        for s, M in MK.items():
            kz = m74["kz"](M, m74["lauf"](M, k=k)); tj = kz["N"] / ((M["T"].jahr.max() - 2018) + 10 / 12 + 1); ok = tj >= 125 and kz["PF"] >= 1.15 and kz["Bl_pos"] >= 4
            oks.append(ok); z.append(dict(Markt=s, k=k, Trades_Jahr=round(tj), PF=kz["PF"], Bl_pos=kz["Bl_pos"], Bl_pct=kz["Bl_pct"], Jahre_plus=kz["Jahre_plus"], Bp=kz["Bp"], ok=ok))
        for r_ in z[-2:]: r_["zaehlt_beide"] = all(oks)
    B2 = pd.DataFrame(z); print("\nB2 KRYPTO - BTC-Grundregel mit kleinerer Schwelle (2018-2026, Kosten 0,08 %):"); print(B2.to_string(index=False), flush=True)
    # ---------- B3 Handelstage
    m67 = {"__name__": "modul"}
    with contextlib.redirect_stdout(io.StringIO()): exec(open("nacht/r667_v2_minuten_2010_2024.py").read().rsplit('if __name__ == "__main__":', 1)[0], m67)
    Dmin = m67["lade"]("daten/mnq_1m_db.parquet"); V2y, X = m67["tagesreihe"](Dmin, dict(m67["F5"], aRange=True, aZiel=2.0), (2021, 2026), False)
    kal = V2y.index.values; v2 = set(X.tag.astype(int)); g75 = set(G[G.q > 0.75].tag.astype(int)); g25 = set(G[G.q > 0.25].tag.astype(int)); n = len(kal)
    anteil = lambda s: f"{100 * len(s & set(kal.astype(int))) / n:.0f} %"
    print(f"\nB3 Anteil Handelstage 2021-01..2026-11 ({n} MNQ-Handelstage): V2 {anteil(v2)} | GNF 0,75 {anteil(g75)} | GNF 0,25 {anteil(g25)} | V2+GNF 0,75 {anteil(v2 | g75)} | V2+GNF 0,25 {anteil(v2 | g25)}")
    print(f"   V2 Trades {len(X)} ({len(X) / (n / 252):.0f}/Jahr), PF {pf_(X.usd.values):.2f}")
    B1.to_csv("nacht/r677b_gold.csv", index=False); B2.to_csv("nacht/r677b_krypto.csv", index=False)
