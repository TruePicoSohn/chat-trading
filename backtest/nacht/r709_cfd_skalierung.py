# r709: Investor-Kalkulation nur statische CFD-Konten (Vorab nacht/r709_vorab.json): 1x FTMO 100K -> 400K FTMO -> The5ers -> Hola Prime -> weiterer Anbieter, Ziel 2 Mio. funded.
import sys, pickle, warnings; warnings.filterwarnings("ignore"); sys.argv = [sys.argv[0]]
import numpy as np, pandas as pd
from multiprocessing import Pool
_m = {"__name__": "modul"}; exec(open("nacht/r708_rentabilitaet.py").read().split('\nif __name__ == "__main__":')[0], _m)
basis_A, basis_BC, pfad = _m["basis_A"], _m["basis_BC"], _m["pfad"]
OUT = "/tmp/claude-0/-home-user-chat-trading/753563d0-4c33-5f8a-8539-feba54a2882c/scratchpad/r709_ergebnis.pkl"

ANBIETER = {   # name: (ziel1, ziel2, min_tage, gebuehr, erstattung, max_konten)
    "FTMO": (10000.0, 5000.0, 4, 590.0, True, 4),
    "The5ers": (8000.0, 5000.0, 3, 545.0, False, 4),
    "Hola Prime": (8000.0, 5000.0, 3, 679.0, False, 8),
    "Weiterer Anbieter": (10000.0, 5000.0, 4, 600.0, False, 4),
}
STUFEN = [[("FTMO", 1)], [("FTMO", 4)], [("FTMO", 4), ("The5ers", 4)], [("FTMO", 4), ("The5ers", 4), ("Hola Prime", 8)],
          [("FTMO", 4), ("The5ers", 4), ("Hola Prime", 8), ("Weiterer Anbieter", 4)]]


class Statisch:
    """100K-Konto mit fester Verlustgrenze: 2 Phasen, Tag 5 %, gesamt 10 % fest, 80 % alle 14 Tage, 10.000 $ Puffer (wie r708 Ftmo, Parameter je Anbieter)."""
    start = 100000.0; tag = 5000.0; gesamt = 10000.0; anteil = 0.8; takt = 14; puffer = 10000.0

    def __init__(self, firma):
        self.firma = firma; self.ziel1, self.ziel2, self.min_tage, self.gebuehr, self.erst_zurueck, _ = ANBIETER[firma]; self.neu()

    def neu(self):
        self.ph = 1; self.bal = self.start; self.ntage = 0; self.letzte = None; self.erst = True

    def schritt(self, tg, kt, pess=True):
        if not tg: return 0.0, 0.0, False
        start_tag = self.bal; self.ntage += 1; boden_ges = self.start - self.gesamt
        if self.ph == 3 and self.letzte is None: self.letzte = kt
        for u, rk in tg:
            boden = max(boden_ges, start_tag - self.tag)
            if (pess and self.bal - rk < boden) or self.bal + u < boden: self.neu(); return 0.0, 0.0, True
            self.bal += u
        if self.ph == 1 and self.bal - self.start >= self.ziel1 and self.ntage >= self.min_tage: self.ph = 2; self.bal = self.start; self.ntage = 0
        elif self.ph == 2 and self.bal - self.start >= self.ziel2 and self.ntage >= self.min_tage: self.ph = 3; self.bal = self.start; self.ntage = 0; self.letzte = None; self.erst = True
        elif self.ph == 3 and kt - self.letzte >= self.takt and self.bal > self.start + self.puffer:
            x = self.bal - self.start - self.puffer; self.bal -= x; self.letzte = kt; er = 0.0
            if self.erst and self.erst_zurueck: er = self.gebuehr
            self.erst = False
            return self.anteil * x, er, False
        return 0.0, 0.0, False


def ziel_liste(stufe): return [f for f, n in STUFEN[stufe] for _ in range(n)]


def flotte(tage, kal, plan):
    konten = [Statisch("FTMO")]; kasse = -konten[0].gebuehr; stufe = 0; tag400 = tag2m = None; geplatzt = 0; ausz = 0.0; geb = konten[0].gebuehr
    V = np.zeros((len(tage), 4))                                              # kasse, konten, funded-kapital, einnahmen-gebuehren am tag
    for n, tg in enumerate(tage):
        ein = 0.0; g = 0.0; ereignis = False
        for k in konten:
            a, e, pl = k.schritt(tg, kal[n])
            if a > 0: ereignis = True; ausz += a
            ein += a + e
            if pl: geplatzt += 1; g += k.gebuehr
        kasse += ein - g
        if ereignis and stufe < len(STUFEN) - 1:
            soll = ziel_liste(stufe + 1); ist = [k.firma for k in konten]; neu = []
            for f in set(soll): neu += [f] * (soll.count(f) - ist.count(f))
            kosten = sum(ANBIETER[f][3] for f in neu)
            if plan == "investor" or kasse - kosten >= 0:
                stufe += 1; konten += [Statisch(f) for f in neu]; kasse -= kosten; g += kosten
        geb += g
        funded = sum(100000.0 for k in konten if k.ph == 3)
        if funded >= 400000 and tag400 is None: tag400 = n
        if funded >= 2000000 and tag2m is None: tag2m = n
        V[n] = (kasse, len(konten), funded, ein - g)
    return dict(V=V, netto=kasse, investor=max(0.0, -V[:, 0].min()), geplatzt=geplatzt, ausz=ausz, gebuehren=geb, tag400=tag400, tag2m=tag2m)


def mc_job(arg):
    b, tage, plan, n_tage, n_pfade, seed = arg; rng = np.random.default_rng(seed); kal = np.arange(n_tage) * 7.0 / 5.0; R = []
    for _ in range(n_pfade):
        r = flotte(pfad(tage, n_tage, rng), kal, plan); V = r["V"]
        R.append(dict(netto=r["netto"], investor=r["investor"], geplatzt=r["geplatzt"], ausz=r["ausz"], gebuehren=r["gebuehren"], tag400=r["tag400"], tag2m=r["tag2m"],
                      kasse=V[::21, 0].copy(), konten=V[::21, 1].copy(), funded=V[::21, 2].copy(),
                      mon=np.array([V[i * 21:(i + 1) * 21, 3].sum() for i in range(n_tage // 21)])))
    return (b, plan), R


def einzel_job(arg):
    """1 Konto je Anbieter (ohne Skalierung), 24 Monate: $/Monat."""
    b, tage, firma, n_pfade, seed = arg; rng = np.random.default_rng(seed); kal = np.arange(504) * 7.0 / 5.0; x = []
    for _ in range(n_pfade):
        p = pfad(tage, 504, rng); k = Statisch(firma); kasse = -k.gebuehr
        for n, tg in enumerate(p):
            a, e, pl = k.schritt(tg, kal[n]); kasse += a + e - (k.gebuehr if pl else 0.0)
        x.append(kasse)
    return (b, firma), np.array(x)


if __name__ == "__main__":
    tA, kA, _, _ = basis_A(); (tB, kB), (tC, kC) = basis_BC(); BASEN = {"A": (tA, kA), "B": (tB, kB), "C": (tC, kC)}
    ist = {}
    for b, (t, k) in BASEN.items():
        for plan in ("selbst", "investor"):
            r = flotte(t, k, plan); ist[(b, plan)] = r
            print(f"IST {b} {plan:8s}: netto {r['netto']:>11,.0f} $, Investorengeld {r['investor']:>8,.0f} $, 400K ab Tag {r['tag400']}, 2 Mio. ab Tag {r['tag2m']}, "
                  f"geplatzt {r['geplatzt']}, Tage {len(t)}", flush=True)
    jobs = [(b, BASEN[b][0], plan, 756, 500, 709) for b in "ABC" for plan in ("selbst", "investor")]
    ejobs = [(b, BASEN[b][0], f, 1000, 7091) for b in "ABC" for f in ANBIETER]
    with Pool(4) as pool: mc = dict(pool.map(mc_job, jobs)); ein = dict(pool.map(einzel_job, ejobs))
    for (b, f), x in ein.items():
        print(f"1 Konto {b} {f:18s}: {np.median(x) / 24:>7,.0f} $/Monat (5 % {np.quantile(x, .05) / 24:,.0f} / 95 % {np.quantile(x, .95) / 24:,.0f}), Verlust {100 * np.mean(x < 0):.0f} %", flush=True)
    for key, R in mc.items():
        x = np.array([r["netto"] for r in R]); inv = np.array([r["investor"] for r in R]); t4 = [r["tag400"] for r in R]; t2 = [r["tag2m"] for r in R]
        f4 = np.array([t for t in t4 if t is not None]); f2 = np.array([t for t in t2 if t is not None]); ks = np.array([r["kasse"] for r in R])
        print(f"MC {key}: Kasse 12/24/36 M. Median {np.median(ks[:, 11]):,.0f} / {np.median(ks[:, 23]):,.0f} / {np.median(x):,.0f} (36 M. 5 % {np.quantile(x, .05):,.0f}, 95 % {np.quantile(x, .95):,.0f}), "
              f"Verlust {100 * np.mean(x < 0):.0f} %, Investor Median {np.median(inv):,.0f} / 95 % {np.quantile(inv, .95):,.0f}, "
              f"400K: {100 * len(f4) / len(R):.0f} % Monat {np.median(f4) / 21 if len(f4) else float('nan'):.1f}, 2 Mio.: {100 * len(f2) / len(R):.0f} % Monat {np.median(f2) / 21 if len(f2) else float('nan'):.1f}", flush=True)
    pickle.dump(dict(mc=mc, ein=ein, ist={k: {kk: vv for kk, vv in v.items()} for k, v in ist.items()}, anbieter=ANBIETER, stufen=STUFEN), open(OUT, "wb"))
    print("gespeichert", OUT)
