# r750 (Vorab nacht/r750_vorab.json): Skalierung bis 4 Mio. $ mit den besten CFD-Bots (Index + Gold + BTC klein, r748b) und den heute gelesenen Anbieterregeln.
import sys, io, contextlib, pickle, warnings; warnings.filterwarnings("ignore"); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd
from multiprocessing import Pool
S = "/tmp/claude-0/-home-user-chat-trading/753563d0-4c33-5f8a-8539-feba54a2882c/scratchpad/"
ANB = {"FTMO": dict(z1=0.10, z2=0.05, tage=4, geb=590.0, erst=True, tag=0.05, ges=0.10, anteil=0.8, f=1.0, ag=0.0),
       "The5ers": dict(z1=0.10, z2=0.05, tage=3, geb=545.0, erst=False, tag=0.05, ges=0.10, anteil=0.8, f=1.0, ag=0.0),
       "Blue Guardian": dict(z1=0.08, z2=0.04, tage=3, geb=500.0, erst=False, tag=0.04, ges=0.08, anteil=0.85, f=0.5, ag=0.03)}
STUFEN = [[("FTMO", 1)], [("FTMO", 4)], [("FTMO", 4), ("The5ers", 1), ("Blue Guardian", 4)]]
for k in range(1, 9):
    nm = f"Weiterer Anbieter {chr(64 + k)}"; ANB[nm] = dict(z1=0.10, z2=0.05, tage=4, geb=600.0, erst=False, tag=0.05, ges=0.10, anteil=0.8, f=1.0, ag=0.0); STUFEN.append(STUFEN[-1] + [(nm, 4)])
ZIEL = 4_000_000.0

class Konto:
    def __init__(s, firma): s.fi = firma; s.a = ANB[firma]; s.neu()
    def neu(s): s.groesse = 100000.0; s.ph = 1; s.bal = 100000.0; s.ntage = 0; s.letzte = None; s.erst = True; s.fenster = None; s.anteil = s.a["anteil"]; s.t = {}
    def schritt(s, tg, kt):
        if not tg: return 0.0, 0.0, False
        f = s.groesse / 100000.0 * s.a["f"]; start_tag = s.bal; s.ntage += 1; boden_ges = s.groesse * (1 - s.a["ges"])
        if s.ph == 3 and s.letzte is None: s.letzte = kt; s.fenster = dict(t0=kt, gew=0.0, ausz=0)
        for u, rk in tg:
            boden = max(boden_ges, start_tag - s.a["tag"] * s.groesse)
            if s.bal - rk * f < boden or s.bal + u * f < boden: s.neu(); return 0.0, 0.0, True
            s.bal += u * f
            if s.ph == 3: s.fenster["gew"] += u * f
        if s.ph == 1 and s.bal - s.groesse >= s.a["z1"] * s.groesse and s.ntage >= s.a["tage"]: s.ph = 2; s.bal = s.groesse; s.ntage = 0; s.t.setdefault("p1", kt)
        elif s.ph == 2 and s.bal - s.groesse >= s.a["z2"] * s.groesse and s.ntage >= s.a["tage"]:
            s.ph = 3; s.bal = s.groesse; s.ntage = 0; s.letzte = None; s.erst = True; s.t.setdefault("p3", kt)
        elif s.ph == 3 and kt - s.letzte >= 14 and s.bal > s.groesse * 1.1:
            x = s.bal - s.groesse * 1.1; s.bal -= x; s.letzte = kt; er = s.a["geb"] if (s.erst and s.a["erst"]) else 0.0; s.erst = False; s.fenster["ausz"] += 1
            s.t.setdefault("a1", kt); return s.anteil * x * (1 - s.a["ag"]), er, False
        return 0.0, 0.0, False

def flotte(tage, kal, plan):
    konten = [Konto("FTMO")]; kasse = -590.0; stufe = 0; geplatzt = 0; ziele = {4e5: None, 1e6: None, 2e6: None, 4e6: None}; erstes = konten[0]
    V = np.zeros((len(tage), 4))
    for n, tg in enumerate(tage):
        ein = 0.0; g = 0.0; ereignis = False
        for k in konten:
            a, e, pl = k.schritt(tg, kal[n])
            if a > 0: ereignis = True
            ein += a + e
            if pl: geplatzt += 1; g += k.a["geb"]
            if k.fi == "FTMO" and k.ph == 3 and k.fenster is not None and kal[n] - k.fenster["t0"] >= 120:
                ftmo_ges = sum(x.groesse for x in konten if x.fi == "FTMO")
                if k.fenster["gew"] >= 0.10 * k.groesse and k.fenster["ausz"] >= 2 and k.bal > k.groesse and ftmo_ges + 0.25 * k.groesse <= 2e6:
                    zuw = 0.25 * k.groesse; k.groesse += zuw; k.bal += zuw; k.anteil = 0.9
                k.fenster = dict(t0=kal[n], gew=0.0, ausz=0)
        kasse += ein - g
        if ereignis and stufe < len(STUFEN) - 1 and sum(k.groesse for k in konten) < ZIEL:
            soll = [f for f, m in STUFEN[stufe + 1] for _ in range(m)]; ist = [k.fi for k in konten]; neu = []
            for f in dict.fromkeys(soll): neu += [f] * (soll.count(f) - ist.count(f))
            kosten = sum(ANB[f]["geb"] for f in neu)
            if plan == "investor" or kasse - kosten >= 0:
                stufe += 1; konten += [Konto(f) for f in neu]; kasse -= kosten; g += kosten
        funded = sum(k.groesse for k in konten if k.ph == 3)
        for z in ziele:
            if ziele[z] is None and funded >= z: ziele[z] = n
        V[n] = (kasse, len(konten), funded, ein - g)
    return dict(V=V, netto=kasse, investor=max(0.0, -V[:, 0].min()), geplatzt=geplatzt, ziele=ziele, konten=len(konten),
                ftmo=sum(k.groesse for k in konten if k.fi == "FTMO"), erstes=dict(erstes.t))

def pfad(tage, n, rng, bl=20):
    st = rng.integers(0, len(tage) - bl, int(np.ceil(n / bl))); return [tage[s + i] for s in st for i in range(bl)][:n]

def job(arg):
    bn, tage, plan, n_tage, n_pfade, seed = arg; rng = np.random.default_rng(seed); kal = np.arange(n_tage) * 7.0 / 5.0; R = []
    for _ in range(n_pfade):
        r = flotte(pfad(tage, n_tage, rng), kal, plan); V = r["V"]
        R.append(dict(netto=r["netto"], investor=r["investor"], geplatzt=r["geplatzt"], ziele=r["ziele"], konten=r["konten"], ftmo=r["ftmo"], erstes=r["erstes"],
                      kasse=V[::21, 0].copy(), funded=V[::21, 2].copy(), mon=np.array([V[i * 21:(i + 1) * 21, 3].sum() for i in range(n_tage // 21)])))
    return (bn, plan), R

if __name__ == "__main__":
    g = {"__name__": "modul"}; src = open("nacht/r748b_ftmo_krypto_klein.py").read()
    with contextlib.redirect_stdout(io.StringIO()): exec(src[:src.index('VAR = {"A ')], g)
    tg = g["var"](1250, 625, 0); KAL = g["KAL"]
    j24 = (pd.Timestamp("2024-01-01") - pd.Timestamp("2000-01-01")).days; tg24 = [d for d, t in zip(tg, KAL) if t >= j24]
    BASEN = {"Langzeit 2021-2026": tg, "letzte Jahre 2024-2026": tg24}
    jobs = [(bn, t, plan, 1008, 100, 7500 + 10 * i + j) for i, (bn, t) in enumerate(BASEN.items()) for plan in ("selbst", "investor") for j in range(4)]
    with Pool(4) as pool: teile = pool.map(job, jobs)
    MC = {}
    for key, R in teile: MC.setdefault(key, []).extend(R)
    zeilen = []
    for (bn, plan), R in MC.items():
        ks = np.array([r["kasse"] for r in R]); inv = np.array([r["investor"] for r in R]); mon = np.array([r["mon"] for r in R]); z = {}
        for ziel in (4e5, 1e6, 2e6, 4e6):
            t = [r["ziele"][ziel] for r in R]; ok = np.array([x for x in t if x is not None]); z[ziel] = (100 * len(ok) / len(R), np.median(ok) / 21 if len(ok) else np.nan)
        e1 = {k: [r["erstes"].get(k) for r in R] for k in ("p1", "p3", "a1")}
        med = lambda L: (np.median([x for x in L if x is not None]) / 30.44, np.quantile([x for x in L if x is not None], .75) / 30.44)
        zeilen.append(dict(Basis=bn, Plan=plan, **{f"bis {int(k/1e3)}k Anteil": v[0] for k, v in z.items()}, **{f"bis {int(k/1e3)}k Monat": v[1] for k, v in z.items()},
                           Kasse12=np.median(ks[:, 11]), Kasse24=np.median(ks[:, 23]), Kasse36=np.median(ks[:, 35]), Kasse48=np.median(ks[:, 47]), Kasse48_5=np.quantile(ks[:, 47], .05),
                           Investor=np.median(inv), Investor95=np.quantile(inv, .95), Monat_letzte6=np.median(mon[:, -6:].mean(axis=1)), Monat_letzte6_5=np.quantile(mon[:, -6:].mean(axis=1), .05),
                           Kontoverluste=np.median([r["geplatzt"] for r in R]), Konten=np.median([r["konten"] for r in R]), FTMO_Ende=np.median([r["ftmo"] for r in R]),
                           P1=med(e1["p1"])[0], P3=med(e1["p3"])[0], P3_75=med(e1["p3"])[1], A1=med(e1["a1"])[0], A1_75=med(e1["a1"])[1]))
        print(f"{bn} / {plan}: " + ", ".join(f"{int(k/1e3)}k in {v[1]:.1f} M. ({v[0]:.0f} %)" for k, v in z.items()) +
              f" | Kasse 12/24/36/48 {np.median(ks[:, 11]):,.0f} / {np.median(ks[:, 23]):,.0f} / {np.median(ks[:, 35]):,.0f} / {np.median(ks[:, 47]):,.0f} (5 % {np.quantile(ks[:, 47], .05):,.0f})"
              f" | Startgeld {np.median(inv):,.0f} (95 % {np.quantile(inv, .95):,.0f}) | Endausbau {np.median(mon[:, -6:].mean(axis=1)):,.0f} $/Monat | Kontoverluste {np.median([r['geplatzt'] for r in R]):.0f}"
              f" | 1. Konto: P1 {zeilen[-1]['P1']:.1f}, frei {zeilen[-1]['P3']:.1f}, 1. Ausz. {zeilen[-1]['A1']:.1f} Mon.", flush=True)
    Z = pd.DataFrame(zeilen); Z.to_csv("nacht/r750_skalierung.csv", index=False)
    pickle.dump(dict(mc=MC, tab=Z, stufen=STUFEN, anb=ANB), open(S + "r750_ergebnis.pkl", "wb")); print("gespeichert")
