# r708: Rentabilitaetsrechnung (Nutzer): 1 Konto, nach jeder Auszahlung hochskalieren auf 5 -> 10 -> 20 -> 40 Konten.
# Bots: MNQ Kern-Bot V2 (7 MNQ = NAS100 0,7 Lot) + Gold ALT+NEU (2+2 MGC = XAUUSD 0,2+0,2 Lot).
# Datengrundlagen: A = MT5-Berichte des Nutzers (Vantage, echte Ticks) 01/2025-11/2026, B = eigene Tickdaten MNQ (Databento) 11/2024-11/2026 + Gold,
# C = Langzeit MNQ-Minuten 01/2021-11/2026 + Gold. Kontoregeln: FTMO 100K 2-Step (10.000 $ Puffer, r688) und LucidFlex 150K (r679).
import sys, io, contextlib, pickle, warnings; warnings.filterwarnings("ignore"); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd
from multiprocessing import Pool
U = "/root/.claude/uploads/753563d0-4c33-5f8a-8539-feba54a2882c/"
OUT = "/tmp/claude-0/-home-user-chat-trading/753563d0-4c33-5f8a-8539-feba54a2882c/scratchpad/r708_ergebnis.pkl"
KOMM = 1.24                     # $ je MNQ- bzw. MGC-Gegenwert und Runde (Vantage-Test enthaelt Spread, keine Kommission)
STUFEN = (1, 5, 10, 20, 40)
TAG0 = pd.Timestamp("2000-01-01")


# ---------------------------------------------------------------- Daten
def lese_bericht(datei, usd_pkt_lot, faktor=1.0):
    """MT5-Bericht (Gewinn in Pips = Punkte x 100 x Lot). usd_pkt_lot: NAS100ft 20 (0,1 Lot = 1 MNQ), XAUUSD 100 (0,1 Lot = 1 MGC)."""
    d = pd.read_excel(U + datei, header=None)
    z0 = d.index[d[0].astype(str).str.strip() == "Orders"][0] + 2; h = d.index[(d[0] == "Zeit") & (d[1] == "Trade")][0]
    O = d.iloc[z0:h]; O = O[pd.to_numeric(O[1], errors="coerce").notna()]; sl = dict(zip(O[1].astype(int), pd.to_numeric(O[7], errors="coerce")))
    D = d.iloc[h + 1:].dropna(subset=[1]); D = D[D[3].isin(["buy", "sell"])]
    ein = D[D[4] == "in"]; aus = D[D[4] == "out"]; tr = []
    for (_, e), (_, a) in zip(ein.iterrows(), aus.iterrows()):
        vol = float(e[5]); p = float(e[6]); s = sl.get(int(e[7]), np.nan)
        usd = float(a[10]) / 100.0 * usd_pkt_lot - vol * 10 * KOMM
        rk = abs(p - s) * vol * usd_pkt_lot if np.isfinite(s) else abs(usd)
        tr.append(dict(zeit=pd.Timestamp(str(e[0]).replace(".", "-")), usd=usd * faktor, risiko=rk * faktor))
    return pd.DataFrame(tr)


def kennz_bericht(T, monate):
    pos, neg = T.usd[T.usd > 0].sum(), -T.usd[T.usd < 0].sum(); eq = T.usd.cumsum()
    return dict(Trades=len(T), Netto=round(T.usd.sum()), PF=round(pos / neg, 2), Treffer=round(100 * (T.usd > 0).mean()),
                Monat=round(T.usd.sum() / monate), MaxRueckgang=round((eq.cummax() - eq).max()))


def basis_A():
    M = lese_bericht("845d785a-mnq_fassung_6_2_jahre.xlsx", 20.0)
    G = lese_bericht("8d77f516-neue_gold1min_gnv.xlsx", 100.0, 1 / 3)          # 0,6+0,6 Lot -> 0,2+0,2 Lot
    G = G[G.zeit >= "2025-01-01"]
    kal = pd.bdate_range("2025-01-01", "2026-11-25"); T = pd.concat([M, G]).sort_values("zeit")
    T["tag"] = T.zeit.dt.normalize(); grp = {k: list(zip(g.usd, g.risiko)) for k, g in T.groupby("tag")}
    tage = [grp.get(t, []) for t in kal]; kz = np.array([(t - TAG0).days for t in kal])
    return tage, kz, M, G


def basis_BC():
    m83 = {"__name__": "modul"}
    with contextlib.redirect_stdout(io.StringIO()): exec(open("nacht/r683_mc_mnq_gold.py").read().split('\nif __name__ == "__main__":', 1)[0], m83)
    mnq_tage, kombi = m83["mnq_tage"], m83["kombi"]
    G = pd.read_parquet("nacht/r677_gnf_alle.parquet").drop_duplicates("tag").set_index("tag")
    m6 = {"__name__": "modul"}
    with contextlib.redirect_stdout(io.StringIO()): exec(open("nacht/r666_f5_neue_erkenntnisse.py").read().rsplit('if __name__ == "__main__":', 1)[0], m6)
    m67 = {"__name__": "modul"}
    with contextlib.redirect_stdout(io.StringIO()): exec(open("nacht/r667_v2_minuten_2010_2024.py").read().rsplit('if __name__ == "__main__":', 1)[0], m67)
    Dmin = m67["lade"]("daten/mnq_1m_db.parquet")
    V2m, tj = m67["trades"](Dmin, dict(m67["F5"], aRange=True, aZiel=2.0), (2021, 2026), False)
    KAL2 = np.array(sorted(set(int(t) for t in np.unique(Dmin["TAG"][Dmin["MI"] == 600]) if 2021 <= tj.get(t, 0) <= 2026)))
    KB = m6["KAL"]; VB = m6["kandidaten2"](m6["P5"], a_rangestop=2.0)
    tB = kombi(KB, mnq_tage(VB, 7, KB), G, 2, 2); tC = kombi(KAL2, mnq_tage(V2m, 7, KAL2), G, 2, 2)
    return (tB, np.asarray(KB)), (tC, np.asarray(KAL2))


# ---------------------------------------------------------------- Kontoregeln
class Ftmo:
    name = "FTMO 100K 2-Step"; gebuehr = 590.0; start = 100000.0; ziel1 = 10000.0; ziel2 = 5000.0; tag = 5000.0; gesamt = 10000.0
    min_tage = 4; anteil = 0.8; takt = 14; puffer = 10000.0

    def __init__(self): self.neu()

    def neu(self):
        self.ph = 1; self.bal = self.start; self.ntage = 0; self.letzte = None; self.erst = True

    def schritt(self, tg, kt, pess=True):
        """-> (auszahlung, erstattung, geplatzt, bestanden_funded)"""
        if not tg: return 0.0, 0.0, False, False
        start_tag = self.bal; self.ntage += 1; boden_ges = self.start - self.gesamt
        if self.ph == 3 and self.letzte is None: self.letzte = kt
        for u, rk in tg:
            boden = max(boden_ges, start_tag - self.tag)
            if (pess and self.bal - rk < boden) or self.bal + u < boden: self.neu(); return 0.0, 0.0, True, False
            self.bal += u
        if self.ph == 1 and self.bal - self.start >= self.ziel1 and self.ntage >= self.min_tage: self.ph = 2; self.bal = self.start; self.ntage = 0
        elif self.ph == 2 and self.bal - self.start >= self.ziel2 and self.ntage >= self.min_tage:
            self.ph = 3; self.bal = self.start; self.ntage = 0; self.letzte = None; self.erst = True; return 0.0, 0.0, False, True
        elif self.ph == 3 and kt - self.letzte >= self.takt and self.bal > self.start + self.puffer:
            x = self.bal - self.start - self.puffer; self.bal -= x; self.letzte = kt; er = 0.0
            if self.erst: er = self.gebuehr; self.erst = False
            return self.anteil * x, er, False, False
        return 0.0, 0.0, False, False

    @property
    def funded(self): return self.ph == 3


class Lucid:
    name = "LucidFlex 150K"; gebuehr = 345.0; ziel = 9000.0; mll_ = 4500.0; lock_ = 4600.0; tag_min = 250.0; cap = 3000.0

    def __init__(self): self.neu()

    def neu(self):
        self.ph = "eval"; self.bal = self.peak = 0.0; self.mll = -self.mll_; self.lock = False; self.maxtag = 0.0; self.zt = 0; self.zstart = 0.0

    def schritt(self, tg, kt, pess=True):
        tp = 0.0
        for u, rk in tg:
            if (pess and self.bal - rk < self.mll) or self.bal + u < self.mll: self.neu(); return 0.0, 0.0, True, False
            self.bal += u; tp += u
        self.peak = max(self.peak, self.bal)
        if not self.lock:
            self.mll = max(self.mll, self.peak - self.mll_)
            if self.peak >= self.lock_: self.mll = 100.0; self.lock = True
        if self.ph == "eval":
            if tg: self.maxtag = max(self.maxtag, tp)
            if self.bal >= self.ziel and self.maxtag <= 0.4 * self.bal:
                self.ph = "funded"; self.bal = self.peak = 0.0; self.mll = -self.mll_; self.lock = False; self.zt = 0; self.zstart = 0.0
                return 0.0, 0.0, False, True
        else:
            if tp >= self.tag_min: self.zt += 1
            if self.zt >= 5 and self.bal - self.zstart > 0 and 0.5 * self.bal >= 500.0:
                b = min(0.5 * self.bal, self.cap); self.bal -= b; self.mll = 100.0; self.lock = True; self.zt = 0; self.zstart = self.bal
                return 0.9 * b, 0.0, False, False
        return 0.0, 0.0, False, False

    @property
    def funded(self): return self.ph == "funded"


# ---------------------------------------------------------------- Flotte
def flotte(tage, kal, K, plan, stufen=STUFEN, pess=True):
    """plan: 'eins' (immer 1 Konto), 'woertlich' (nach jeder Auszahlung naechste Stufe), 'selbst' (naechste Stufe nur, wenn der bisherige
    Gewinn die neuen Gebuehren deckt). Geplatzte Konten werden sofort neu gekauft. Rueckgabe: Tagesverlauf + Summen."""
    konten = [K()]; kasse = -K.gebuehr; stufe = 0; gekauft = 1; geplatzt = 0; ausz_n = 0; summe_ausz = 0.0; summe_geb = K.gebuehr; tag40 = None
    V = np.zeros((len(tage), 5))                                   # kasse, konten, funded, auszahlung+erstattung am Tag, gebuehren am Tag
    for n, tg in enumerate(tage):
        einn = 0.0; geb = 0.0; ereignis = False
        for k in konten:
            a, e, pl, _ = k.schritt(tg, kal[n], pess)
            if a > 0: ereignis = True; ausz_n += 1; summe_ausz += a
            einn += a + e
            if pl: geplatzt += 1; gekauft += 1; geb += K.gebuehr
        kasse += einn - geb
        if ereignis and plan != "eins" and stufe < len(stufen) - 1:
            neu = stufen[stufe + 1] - len(konten)
            if plan == "woertlich" or kasse - neu * K.gebuehr >= 0:
                stufe += 1; konten += [K() for _ in range(neu)]; gekauft += neu; kasse -= neu * K.gebuehr; geb += neu * K.gebuehr
                if stufen[stufe] == stufen[-1] and tag40 is None: tag40 = n
        summe_geb += geb
        V[n] = (kasse, len(konten), sum(k.funded for k in konten), einn, geb)
    return dict(V=V, netto=kasse, eigenkapital=max(0.0, -V[:, 0].min()), gekauft=gekauft, geplatzt=geplatzt, auszahlungen=ausz_n,
                summe_ausz=summe_ausz, gebuehren=summe_geb, konten_ende=len(konten), tag_voll=tag40)


def pfad(tage, n_tage, rng, bl=20):
    st = rng.integers(0, len(tage) - bl, int(np.ceil(n_tage / bl))); return [tage[s + i] for s in st for i in range(bl)][:n_tage]


def mc_job(arg):
    bn, tage, K, plan, n_tage, n_pfade, seed = arg; rng = np.random.default_rng(seed); kal = np.arange(n_tage) * 7.0 / 5.0; R = []
    for _ in range(n_pfade):
        r = flotte(pfad(tage, n_tage, rng), kal, K, plan); V = r["V"]
        mon = [V[i * 21:(i + 1) * 21, 3].sum() - V[i * 21:(i + 1) * 21, 4].sum() for i in range(n_tage // 21)]
        R.append(dict(netto=r["netto"], eigenkapital=r["eigenkapital"], gekauft=r["gekauft"], geplatzt=r["geplatzt"], auszahlungen=r["auszahlungen"],
                      summe_ausz=r["summe_ausz"], gebuehren=r["gebuehren"], tag_voll=r["tag_voll"], mon=mon, kasse=V[::21, 0].copy(), konten=V[::21, 1].copy(),
                      funded=V[::21, 2].copy()))
    return (bn, K.name, plan, n_tage), R


if __name__ == "__main__":
    pd.set_option("display.width", 250); pd.set_option("display.max_columns", 40)
    tA, kA, MA, GA = basis_A(); (tB, kB), (tC, kC) = basis_BC()
    # Bericht-Kennzahlen (alle 5 Berichte, in $ umgerechnet, wie getestet)
    ber = {}
    for nm, f, upl, fak, von, bis in (("MNQ Fassung 6 V2, 0,7 Lot", "845d785a-mnq_fassung_6_2_jahre.xlsx", 20.0, 1, "2025-01-01", "2026-11-25"),
                                      ("MNQ Fassung 6 (Stop F5), 0,3 Lot", "cee4ef1d-mnq_11_monate.xlsx", 20.0, 1, "2026-01-01", "2026-11-25"),
                                      ("Gold ALT+NEU, 0,6+0,6 Lot", "8d77f516-neue_gold1min_gnv.xlsx", 100.0, 1, "2023-01-01", "2026-11-25"),
                                      ("Gold ALT+NEU 2026, 0,6+0,6 Lot", "a86077b8-gold_2026_1_min.xlsx", 100.0, 1, "2026-01-01", "2026-11-25"),
                                      ("Gold ab April 2026, 0,2+0,2 Lot", "52e19e5a-gold_1min_seit_april_ohne_bull_run.xlsx", 100.0, 1, "2026-04-01", "2026-11-25")):
        T = lese_bericht(f, upl, fak); mon = (pd.Timestamp(bis) - pd.Timestamp(von)).days / 30.44
        ber[nm] = dict(Zeitraum=f"{von[:7]} bis {bis[:7]}", **kennz_bericht(T, mon)); print(nm, ber[nm], flush=True)
    BASEN = {"A": (tA, kA), "B": (tB, kB), "C": (tC, kC)}
    # Tageskurven der drei Grundlagen (1 Konto-Groesse)
    kurven = {b: (np.array([TAG0 + pd.Timedelta(days=int(x)) for x in k]), np.array([sum(u for u, _ in tg) for tg in t])) for b, (t, k) in BASEN.items()}
    for b, (d, u) in kurven.items():
        mon = pd.Series(u, index=d).groupby(pd.Series(d).dt.to_period("M").values).sum()
        eq = np.cumsum(u); print(f"Grundlage {b}: {d[0].date()}..{d[-1].date()}, {u.sum():,.0f} $, {mon.mean():,.0f} $/Monat, Plus-Monate {100 * (mon > 0).mean():.0f} %, "
                                 f"Rueckgang {(np.maximum.accumulate(eq) - eq).max():,.0f} $", flush=True)
    # tatsaechlicher Ablauf je Grundlage, Konto und Plan
    ist = {}
    for b, (t, k) in BASEN.items():
        for K in (Ftmo, Lucid):
            for plan in ("eins", "selbst", "woertlich"):
                r = flotte(t, k, K, plan); ist[(b, K.name, plan)] = r
                print(f"IST {b} {K.name:17s} {plan:9s}: netto {r['netto']:>10,.0f} $, Eigenkapital {r['eigenkapital']:>8,.0f} $, Konten Ende {r['konten_ende']}, "
                      f"gekauft {r['gekauft']}, geplatzt {r['geplatzt']}, Auszahlungen {r['auszahlungen']}, voll ab Tag {r['tag_voll']}", flush=True)
    # Monte-Carlo: 1 Konto 12 Monate (2.000 Pfade), Flotte 24 Monate (600 Pfade)
    jobs = []
    for b in ("A", "B", "C"):
        t = BASEN[b][0]
        for K in (Ftmo, Lucid):
            jobs.append((b, t, K, "eins", 252, 2000, 708)); jobs.append((b, t, K, "eins", 504, 1000, 7081))
            for plan in ("selbst", "woertlich"): jobs.append((b, t, K, plan, 504, 600, 7082))
    with Pool(4) as pool: mc = dict(pool.map(mc_job, jobs))
    for key, R in mc.items():
        x = np.array([r["netto"] for r in R]); e = np.array([r["eigenkapital"] for r in R])
        print(f"MC {key}: netto Median {np.median(x):,.0f} (5 % {np.quantile(x, .05):,.0f} / 95 % {np.quantile(x, .95):,.0f}), P(Verlust) {100 * np.mean(x < 0):.0f} %, "
              f"Eigenkapital Median {np.median(e):,.0f} / 95 % {np.quantile(e, .95):,.0f}", flush=True)
    pickle.dump(dict(ber=ber, kurven=kurven, ist={k: {kk: vv for kk, vv in v.items()} for k, v in ist.items()}, mc=mc,
                     regeln=dict(Ftmo={k: getattr(Ftmo, k) for k in ("gebuehr", "start", "ziel1", "ziel2", "tag", "gesamt", "min_tage", "anteil", "takt", "puffer")},
                                 Lucid={k: getattr(Lucid, k) for k in ("gebuehr", "ziel", "mll_", "lock_", "tag_min", "cap")})), open(OUT, "wb"))
    print("gespeichert", OUT)
