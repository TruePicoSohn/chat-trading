# r820: (1) Breakeven-Varianten fuer den Kern-Bot V2, (2) Lot-Groessen fest/dynamisch fuer Lucid 50K Flex. Vorab nacht/r820_vorab.json (Commit c0bf2a0).
# Aufruf: cd backtest && python3 nacht/r820_be_lots.py
import sys, io, contextlib, warnings; sys.path.insert(0, "nacht"); warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
K = {"__name__": "modul"}
with contextlib.redirect_stdout(io.StringIO()):
    exec(open("nacht/r803_ict_kern.py").read().rsplit('if __name__ == "__main__":', 1)[0].replace("@numba.njit(cache=True)", "@numba.njit"), K)
g, pfad, ORIG = K["g"], K["pfad"], K["ausstieg"]; LOG = []
def p(*a): s = " ".join(str(x) for x in a); print(s, flush=True); LOG.append(s)

def mach_be(trig, off):
    """wie r600-ausstieg (gleiche Pfad-/Luecken-Regeln), zusaetzlich: erreicht der Kurs Einstieg + trig*R, wandert der Stop auf Einstieg + off*R."""
    def ausstieg_be(j_ein, e, d, sl, tp, j_ende, pfad_ein=None):
        O, H, L, C, TK = g["O"], g["H"], g["L"], g["C"], g["TK"]; R = abs(e - sl); bp = e + d * trig * R; ns = e + d * off * R; zug = False
        for k in range(j_ein, j_ende + 1):
            if k == j_ende: return (O[k] - d * TK - e) * d, k
            if k == j_ein and pfad_ein is not None: pp = pfad_ein
            else:
                pp = pfad(O[k], H[k], L[k], C[k])
                if k > j_ein:
                    if (d == 1 and O[k] <= sl) or (d == -1 and O[k] >= sl): return (O[k] - d * TK - e) * d, k
                    if not np.isnan(tp) and ((d == 1 and O[k] >= tp) or (d == -1 and O[k] <= tp)): return (O[k] - e) * d, k
                    if not zug and ((d == 1 and O[k] >= bp) or (d == -1 and O[k] <= bp)): zug = True; sl = ns
            a = pp[0]
            for b in pp[1:]:
                if d == 1:
                    if b < a and b <= sl: return (sl - TK - e), k
                    if not np.isnan(tp) and b > a and b >= tp: return (tp - e), k
                    if not zug and b > a and b >= bp: zug = True; sl = ns
                else:
                    if b > a and b >= sl: return (e - sl - TK), k
                    if not np.isnan(tp) and b < a and b <= tp: return (e - tp), k
                    if not zug and b < a and b <= bp: zug = True; sl = ns
                a = b
        return np.nan, j_ende
    return ausstieg_be

VAR = {"BASIS": None, "BE05": (0.5, 0.0), "BE10": (1.0, 0.0), "BE10p": (1.0, 0.1), "BE15": (1.5, 0.0), "BE15p": (1.5, 0.5), "BE10h": (1.0, 0.5)}
PER = {"lernen": ("daten/nq_1m_db.parquet", True, (2010, 2018)), "pruefen": ("daten/mnq_1m_db.parquet", False, (2019, 2026))}
ERG = {}; YS = {}
p("r820 - Teil 1 Breakeven | Kern-Bot V2, 3 MNQ, Sperre 600 $, Kosten 1,74 Pkt")
for per, (pfad_d, skal, (j0, j1)) in PER.items():
    D = K["lade"](pfad_d); m_ = D["JAHR"] <= j1; D = K["vorbereiten"]({k: v[m_] for k, v in D.items()})
    jt = pd.Series(D["JAHR"], index=D["TAG"]).groupby(level=0).first()
    kal = np.array(sorted(int(t) for t in np.unique(D["TAG"][D["MI"] == 600]) if j0 <= jt.get(t, 0) <= j1)); p(f"\n=== {per.upper()} {j0}-{j1}")
    for nm, v in VAR.items():
        K["ausstieg"] = ORIG if v is None else mach_be(*v)
        T = K["kand"](D, K["BASIS"], skal); T = T[T.tag.isin(kal)].reset_index(drop=True); y, o = K["tagesreihe"](T, kal); k = K["kennz"](y, o)
        YS[(per, nm)] = y; pb = K["boot_p"](YS[(per, "BASIS")], y) if nm != "BASIS" else np.nan; ERG.setdefault(nm, {})[per] = dict(k, p=pb)
        tq = np.mean(o[o != 0] > 0)
        p(f"  {nm:6s} Sharpe {k['sharpe']:5.2f} | {k['mon']:+6,} $/M | PF {k['pf']:.2f} | Treffer {tq:.0%} | Trades {k['n']} | DD {k['dd']:7,} | Tag {k['schlecht']:7,}" + (f" | p {pb:.3f}" if nm != "BASIS" else ""))
K["ausstieg"] = ORIG
R = pd.DataFrame([dict(id=nm, sh_L=ERG[nm]["lernen"]["sharpe"], sh_P=ERG[nm]["pruefen"]["sharpe"], mon_P=ERG[nm]["pruefen"]["mon"], p=ERG[nm]["pruefen"]["p"]) for nm in VAR if nm != "BASIS"])
m = len(R); o_ = np.argsort(R.p.values); adj = np.empty(m); run = 1.0
for rank in range(m - 1, -1, -1):
    i = o_[rank]; run = min(run, R.p.values[i] * m / (rank + 1)); adj[i] = run
R["p_bh"] = adj; R["besser_beide"] = (R.sh_L > ERG["BASIS"]["lernen"]["sharpe"]) & (R.sh_P > ERG["BASIS"]["pruefen"]["sharpe"]); R["bestanden"] = R.besser_beide & (R.p_bh <= 0.10)
p("\nURTEIL Breakeven:"); p(R.round(3).to_string(index=False)); p("BESTANDEN:", list(R.id[R.bestanden]) or "keine")

# ---- Teil 2 Lots (Lucid 50K Flex Eval)
rng = np.random.default_rng(820); NS = 10000; BLK = 10; TAGE = 120
def pfade(y):
    st = rng.integers(0, len(y) - BLK, size=(NS, TAGE // BLK + 1)); return y[(st[:, :, None] + np.arange(BLK)).reshape(NS, -1)[:, :TAGE]]
def eval_lucid(Q1, regel):
    """Q1: Tagesergebnisse je 1 Lot (Pfade x Tage). regel(E_vorher, puffer) -> Lots. Gibt bestanden, weg, Tage-Median, Rueckgang mittel/95 % zurueck."""
    n, T_ = Q1.shape; E = np.zeros(n); peak = np.zeros(n); fertig = np.zeros(n, bool); best = np.zeros(n, bool); weg = np.zeros(n, bool); tage = np.full(n, np.nan); mdd = np.zeros(n)
    for t in range(T_):
        grenze = np.minimum(peak, 2000) - 2000; puffer = E - grenze; lots = np.where(fertig, 0, regel(E, puffer))
        E = E + np.minimum(Q1[:, t] * lots, 1150); peak = np.maximum(peak, np.maximum(E, 0)); mdd = np.maximum(mdd, peak - E)
        grenze = np.minimum(peak, 2000) - 2000
        neu_w = ~fertig & (E <= grenze); neu_b = ~fertig & ~neu_w & (E >= 3000)
        weg |= neu_w; best |= neu_b; tage[neu_b] = t + 1; fertig |= neu_w | neu_b
    return best.mean(), weg.mean(), np.nanmedian(tage), mdd.mean(), np.percentile(mdd, 95)
T819 = pd.read_parquet("nacht/r819_tage.parquet"); jahr = (pd.Timestamp("2000-01-01") + pd.to_timedelta(T819.index, unit="D")).year; z = jahr >= 2019
REIHEN = {"Kern-Bot (je Lot 1 MNQ)": YS[("pruefen", "BASIS")].to_numpy() / 3.0, "Verbund (je Lot 1 MNQ je Baustein)": T819.VERBUND[z].to_numpy()}
REGELN = {f"fest {L}": (lambda L: (lambda E, P: np.full(len(E), float(L))))(L) for L in range(1, 7)}
REGELN["D1 +1 Lot je 1.000 $ Gewinn"] = lambda E, P: np.clip(1 + np.floor(np.maximum(E, 0) / 1000), 1, 6)
REGELN["D2 Lots = Puffer / 650"] = lambda E, P: np.clip(np.floor(P / 650), 1, 6)
p("\nr820 - Teil 2 Lots | Lucid 50K Flex Eval (Ziel +3.000, Grenze 2.000 nachlaufend, Tagesgewinn max. 1.150 $, 120 Tage, 10.000 Pfade, Daten 2019-26)")
for rn, y in REIHEN.items():
    Q1 = pfade(y); p(f"\n  {rn}: Tagesschnitt {y.mean():+.1f} $ je Lot, Tages-SD {y.std():.0f} $")
    for nm, rg in REGELN.items():
        b, w, t, md, m95 = eval_lucid(Q1, rg)
        p(f"    {nm:28s} bestanden {b:4.0%} | Konto weg {w:4.0%} | Tage bis bestanden {t:4.0f} | Rueckgang im Pfad Schnitt {md:5,.0f} $ / 95 % {m95:5,.0f} $")
open("nacht/r820_log.txt", "w").write("\n".join(LOG) + "\n")
