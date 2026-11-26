# r638: Malaysian SnR R&M optimieren - NUR TICKS. Vorab: nacht/r638_vorab.json. Motor = r586 (unveraendert; Einstiegszeit nur im Speicher ergaenzt wie r637).
# 30 Varianten (3 Setups x 5 Stop/Ziel x 2 Level-Filter) auf dem 5-Min-Chart, Auswahl im Jahr 12/2024-11/2025, einmaliger Test 12/2025-11/2026.
import sys, io, contextlib, warnings; warnings.filterwarnings("ignore"); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd
from concurrent.futures import ProcessPoolExecutor
G = {}

def init():
    src = open("nacht/r586_msnr_rand_mitte.py").read().rsplit('if __name__ == "__main__":', 1)[0]
    alt = 'pos = dict(d=o["d"], fill=fill, sl=sl, tp=tp, sid=ids[q], info=o["info"])'
    assert src.count(alt) == 1
    src = src.replace(alt, 'pos = dict(d=o["d"], fill=fill, sl=sl, tp=tp, sid=ids[q], info=dict(o["info"], ts=int(t[kk]) // 10**9))')
    g = {"__name__": "modul"}
    with contextlib.redirect_stdout(io.StringIO()): exec(src, g)
    D = g["I"].lade_daten("daten/mnq_1m_db.parquet"); R = pd.read_parquet("daten/mnq_1m_db.parquet", columns=["t", "inst", "c", "c_adj"])
    D["T"] = R.t.to_numpy(np.int64); D["INST"] = R.inst.to_numpy(np.int64); D["ADJ"] = (R.c_adj - R.c).to_numpy(); G.update(g=g, D=D)

def varianten():
    SETUP = {"Rev": dict(useRev=True, useCont=False), "Cont": dict(useRev=False, useCont=True), "beide": dict(useRev=True, useCont=True)}
    SZ = {"S1 SL100 Rev2R ContExt": dict(slMode="FIX", slTicks=100, revTp="RR", rr=2.0, contTp="EXT"),
          "S2 SL40 Rev2R Cont2R": dict(slMode="FIX", slTicks=40, revTp="RR", rr=2.0, contTp="RR"),
          "S3 SL200 Rev2R ContExt": dict(slMode="FIX", slTicks=200, revTp="RR", rr=2.0, contTp="EXT"),
          "S4 SLExtrem Rev2R ContExt": dict(slMode="EXT", slTicks=100, revTp="RR", rr=2.0, contTp="EXT"),
          "S5 SL100 RevMitte Cont2R": dict(slMode="FIX", slTicks=100, revTp="MID", rr=2.0, contTp="RR")}
    LV = {"alle": dict(tradeUnfresh=True), "fresh": dict(tradeUnfresh=False)}
    return [(s, z, l, {**SETUP[s], **SZ[z], **LV[l]}) for s in SETUP for z in SZ for l in LV]

def rechne(v):
    s, z, l, ae = v; g = G["g"]; P = dict(g["BASIS"], **ae)
    Tr = pd.DataFrame(g["lauf"](G["D"], P, tf=5))
    return s, z, l, Tr

def kennz(Tr, v, b):
    if len(Tr) == 0: return dict(N=0, PF=np.nan, usd=0)
    T = Tr[(Tr.ts >= pd.Timestamp(v, tz="America/New_York").timestamp()) & (Tr.ts < pd.Timestamp(b, tz="America/New_York").timestamp())]
    x = T.pnl.to_numpy() * 2.0
    if len(x) < 5: return dict(N=len(x), PF=np.nan, usd=round(x.sum()))
    return dict(N=len(x), PF=round(x[x > 0].sum() / max(-x[x < 0].sum(), 1e-9), 2), usd=round(x.sum()), Treffer=round(100 * (x > 0).mean()))

if __name__ == "__main__":
    pd.set_option("display.width", 250); pd.set_option("display.max_columns", 30)
    V = varianten()
    with ProcessPoolExecutor(4, initializer=init) as ex: ERG = list(ex.map(rechne, V))
    z = []
    for s, zz, l, Tr in ERG:
        a = kennz(Tr, "2024-11-25", "2025-12-01"); b = kennz(Tr, "2025-12-01", "2026-11-25")
        z.append(dict(Setup=s, StopZiel=zz, Level=l, J1_N=a["N"], J1_PF=a["PF"], J1_usd=a["usd"], J2_N=b["N"], J2_PF=b["PF"], J2_usd=b["usd"]))
        Tr.to_csv(f"nacht/r638_trades_{s}_{zz.split()[0]}_{l}.csv", index=False)
    E = pd.DataFrame(z); E.to_csv("nacht/r638_raster.csv", index=False)
    print("Auswahljahr (J1) und Testjahr (J2), je 1 MNQ:"); print(E.drop(columns=["J2_N", "J2_PF", "J2_usd"]).sort_values("J1_PF", ascending=False).to_string(index=False))
    E["nachbar_ok"] = [E[(E.Setup == r.Setup) & (E.StopZiel == r.StopZiel) & (E.Level != r.Level)].J1_PF.iloc[0] > 1 for r in E.itertuples()]
    K = E[(E.J1_N >= 60) & (E.J1_PF >= 1.15) & E.nachbar_ok].sort_values("J1_PF", ascending=False)
    print(f"\nKandidaten (J1: N >= 60, PF >= 1,15, Nachbar PF > 1): {len(K)}")
    if len(K):
        w = K.iloc[0]; brauch = w.J2_PF >= 1.15 and w.J2_usd > 0
        print(f"GEWAEHLT: {w.Setup} | {w.StopZiel} | {w.Level}\n  Auswahljahr: N {w.J1_N}, PF {w.J1_PF}, {w.J1_usd:+,} $\n  TESTJAHR:    N {w.J2_N}, PF {w.J2_PF}, {w.J2_usd:+,} $\n"
              f"  URTEIL: {'BRAUCHBAR' if brauch else 'NICHT brauchbar'}")
    st = E[(E.Setup == "beide") & (E.StopZiel.str.startswith("S1")) & (E.Level == "alle")].iloc[0]
    print(f"\nVergleich Standard (beide, S1, alle): J1 PF {st.J1_PF} ({st.J1_usd:+,} $), J2 PF {st.J2_PF} ({st.J2_usd:+,} $)")
    print(f"Anteil Varianten mit J2 PF > 1: {(E.J2_PF > 1).mean() * 100:.0f} %; Rangkorrelation J1/J2: {E.J1_PF.corr(E.J2_PF, method='spearman'):.2f}")
    print("\nAlle Varianten im Testjahr (nur Information):"); print(E.sort_values("J2_PF", ascending=False)[["Setup", "StopZiel", "Level", "J1_PF", "J2_N", "J2_PF", "J2_usd"]].to_string(index=False))
