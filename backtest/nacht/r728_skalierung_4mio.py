# r728 (Vorab nacht/r728_vorab.json): Skalierung bis 4 Mio. $ funded mit der neuen Rechnung (r727: NAS100 V2 + Gold G2, 1,25 % Risiko je Trade).
import sys, io, contextlib, pickle, warnings; warnings.filterwarnings("ignore"); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd
from multiprocessing import Pool
S = "/tmp/claude-0/-home-user-chat-trading/753563d0-4c33-5f8a-8539-feba54a2882c/scratchpad/"
ANB = {"FTMO": dict(z1=0.10, z2=0.05, tage=4, geb=590.0, erst=True, max=4), "The5ers": dict(z1=0.08, z2=0.05, tage=3, geb=545.0, erst=False, max=4),
       "Hola Prime": dict(z1=0.08, z2=0.05, tage=3, geb=679.0, erst=False, max=8)}
STUFEN = [[("FTMO", 1)], [("FTMO", 4)], [("FTMO", 4), ("The5ers", 4)], [("FTMO", 4), ("The5ers", 4), ("Hola Prime", 8)]]
for k in range(1, 7):                                   # weitere Anbieter A..F je 4 Konten
    nm = f"Weiterer Anbieter {chr(64 + k)}"; ANB[nm] = dict(z1=0.10, z2=0.05, tage=4, geb=600.0, erst=False, max=4); STUFEN.append(STUFEN[-1] + [(nm, 4)])
ZIEL = 4_000_000.0

class Konto:
    def __init__(s, firma): s.f = firma; s.a = ANB[firma]; s.neu()
    def neu(s): s.groesse = 100000.0; s.ph = 1; s.bal = 100000.0; s.ntage = 0; s.letzte = None; s.erst = True; s.fenster = None; s.anteil = 0.8
    def schritt(s, tg, kt):
        """Rueckgabe (Auszahlung an uns, Erstattung, geplatzt)."""
        if not tg: return 0.0, 0.0, False
        f = s.groesse / 100000.0; start_tag = s.bal; s.ntage += 1; boden_ges = s.groesse * 0.9
        if s.ph == 3 and s.letzte is None: s.letzte = kt; s.fenster = dict(t0=kt, gew=0.0, ausz=0)
        for u, rk in tg:
            boden = max(boden_ges, start_tag - 0.05 * s.groesse)
            if s.bal - rk * f < boden or s.bal + u * f < boden: s.neu(); return 0.0, 0.0, True
            s.bal += u * f
            if s.ph == 3: s.fenster["gew"] += u * f
        if s.ph == 1 and s.bal - s.groesse >= s.a["z1"] * s.groesse and s.ntage >= s.a["tage"]: s.ph = 2; s.bal = s.groesse; s.ntage = 0
        elif s.ph == 2 and s.bal - s.groesse >= s.a["z2"] * s.groesse and s.ntage >= s.a["tage"]: s.ph = 3; s.bal = s.groesse; s.ntage = 0; s.letzte = None; s.erst = True
        elif s.ph == 3 and kt - s.letzte >= 14 and s.bal > s.groesse * 1.1:
            x = s.bal - s.groesse * 1.1; s.bal -= x; s.letzte = kt; er = s.a["geb"] if (s.erst and s.a["erst"]) else 0.0; s.erst = False; s.fenster["ausz"] += 1
            return s.anteil * x, er, False
        return 0.0, 0.0, False

def flotte(tage, kal, plan):
    konten = [Konto("FTMO")]; kasse = -590.0; stufe = 0; geplatzt = 0; geb = 590.0; ziele = {4e5: None, 1e6: None, 2e6: None, 4e6: None}
    V = np.zeros((len(tage), 4))
    for n, tg in enumerate(tage):
        ein = 0.0; g = 0.0; ereignis = False
        for k in konten:
            a, e, pl = k.schritt(tg, kal[n])
            if a > 0: ereignis = True
            ein += a + e
            if pl: geplatzt += 1; g += k.a["geb"]
            # FTMO-Skalierungsplan: alle 4 Monate +25 %, wenn >= 10 % Gewinn und >= 2 Auszahlungen im Fenster, Konto im Plus; FTMO gesamt <= 2 Mio.
            if k.f == "FTMO" and k.ph == 3 and k.fenster is not None and kal[n] - k.fenster["t0"] >= 120:
                ftmo_ges = sum(x.groesse for x in konten if x.f == "FTMO")
                if k.fenster["gew"] >= 0.10 * k.groesse and k.fenster["ausz"] >= 2 and k.bal > k.groesse and ftmo_ges + 0.25 * k.groesse <= 2e6:
                    zuw = 0.25 * k.groesse; k.groesse += zuw; k.bal += zuw; k.anteil = 0.9
                k.fenster = dict(t0=kal[n], gew=0.0, ausz=0)
        kasse += ein - g
        groesse_ges = sum(k.groesse for k in konten)
        if ereignis and stufe < len(STUFEN) - 1 and groesse_ges < ZIEL:
            soll = [f for f, m in STUFEN[stufe + 1] for _ in range(m)]; ist = [k.f for k in konten]; neu = []
            for f in dict.fromkeys(soll): neu += [f] * (soll.count(f) - ist.count(f))
            kosten = sum(ANB[f]["geb"] for f in neu)
            if plan == "investor" or kasse - kosten >= 0:
                stufe += 1; konten += [Konto(f) for f in neu]; kasse -= kosten; g += kosten
        geb += g; funded = sum(k.groesse for k in konten if k.ph == 3)
        for z in ziele:
            if ziele[z] is None and funded >= z: ziele[z] = n
        V[n] = (kasse, len(konten), funded, ein - g)
    return dict(V=V, netto=kasse, investor=max(0.0, -V[:, 0].min()), geplatzt=geplatzt, gebuehren=geb, ziele=ziele, konten=len(konten),
                ftmo=sum(k.groesse for k in konten if k.f == "FTMO"))

def pfad(tage, n, rng, bl=20):
    st = rng.integers(0, len(tage) - bl, int(np.ceil(n / bl))); return [tage[s + i] for s in st for i in range(bl)][:n]

def job(arg):
    bn, tage, plan, n_tage, n_pfade, seed = arg; rng = np.random.default_rng(seed); kal = np.arange(n_tage) * 7.0 / 5.0; R = []
    for _ in range(n_pfade):
        r = flotte(pfad(tage, n_tage, rng), kal, plan); V = r["V"]
        R.append(dict(netto=r["netto"], investor=r["investor"], geplatzt=r["geplatzt"], ziele=r["ziele"], konten=r["konten"], ftmo=r["ftmo"],
                      kasse=V[::21, 0].copy(), funded=V[::21, 2].copy(), mon=np.array([V[i * 21:(i + 1) * 21, 3].sum() for i in range(n_tage // 21)])))
    return (bn, plan), R

if __name__ == "__main__":
    E = pickle.load(open(S + "r727_ergebnis.pkl", "rb"))
    m27 = {"__name__": "modul"}
    src = open("nacht/r727_ftmo_investor.py").read(); src = src[:src.index("rng = np.random.default_rng(727)")]
    with contextlib.redirect_stdout(io.StringIO()): exec(src, m27)
    tg = m27["VAR"]["NAS100 + Gold ueber Nacht (R 1.250)"]; KAL = m27["KAL"]
    j24 = (pd.Timestamp("2024-01-01") - pd.Timestamp("2000-01-01")).days; tg24 = [d for d, t in zip(tg, KAL) if t >= j24]
    BASEN = {"Langzeit 2021-2026": tg, "letzte Jahre 2024-2026": tg24}
    jobs = [(bn, t, plan, 1008, 100, 7280 + 10 * i + j) for i, (bn, t) in enumerate(BASEN.items()) for plan in ("selbst", "investor") for j in range(4)]
    with Pool(4) as pool: teile = pool.map(job, jobs)
    MC = {}
    for key, R in teile: MC.setdefault(key, []).extend(R)
    zeilen = []
    for (bn, plan), R in MC.items():
        ks = np.array([r["kasse"] for r in R]); fu = np.array([r["funded"] for r in R]); inv = np.array([r["investor"] for r in R]); mon = np.array([r["mon"] for r in R])
        z = {}
        for ziel in (4e5, 1e6, 2e6, 4e6):
            t = [r["ziele"][ziel] for r in R]; ok = np.array([x for x in t if x is not None]); z[ziel] = (100 * len(ok) / len(R), np.median(ok) / 21 if len(ok) else np.nan)
        zeilen.append(dict(Basis=bn, Plan=plan, **{f"bis {int(k/1e3)}k Anteil": v[0] for k, v in z.items()}, **{f"bis {int(k/1e3)}k Monat": v[1] for k, v in z.items()},
                           Kasse12=np.median(ks[:, 11]), Kasse24=np.median(ks[:, 23]), Kasse36=np.median(ks[:, 35]), Kasse48=np.median(ks[:, 47]),
                           Kasse48_5=np.quantile(ks[:, 47], .05), Kasse48_95=np.quantile(ks[:, 47], .95), Investor=np.median(inv), Investor95=np.quantile(inv, .95),
                           Monat_letzte6=np.median(mon[:, -6:].mean(axis=1)), Monat_letzte6_5=np.quantile(mon[:, -6:].mean(axis=1), .05),
                           Kontoverluste=np.median([r["geplatzt"] for r in R]), Konten=np.median([r["konten"] for r in R]), FTMO_Ende=np.median([r["ftmo"] for r in R]),
                           Verlust=100 * np.mean(ks[:, 47] < 0)))
        print(f"{bn} / {plan}: " + ", ".join(f"{int(k/1e3)}k in {v[1]:.1f} M. ({v[0]:.0f} %)" for k, v in z.items()) +
              f" | Kasse 12/24/36/48 M. {np.median(ks[:, 11]):,.0f} / {np.median(ks[:, 23]):,.0f} / {np.median(ks[:, 35]):,.0f} / {np.median(ks[:, 47]):,.0f} "
              f"(48 M. 5 % {np.quantile(ks[:, 47], .05):,.0f}) | Investor {np.median(inv):,.0f} (95 % {np.quantile(inv, .95):,.0f}) | Endausbau {np.median(mon[:, -6:].mean(axis=1)):,.0f} $/Monat "
              f"| Kontoverluste {np.median([r['geplatzt'] for r in R]):.0f} | FTMO am Ende {np.median([r['ftmo'] for r in R]):,.0f}", flush=True)
    Z = pd.DataFrame(zeilen); Z.to_csv("nacht/r728_skalierung.csv", index=False)
    pickle.dump(dict(mc=MC, tab=Z, stufen=STUFEN, anb=ANB), open(S + "r728_ergebnis.pkl", "wb")); print("gespeichert")
