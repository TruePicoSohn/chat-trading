# r591a: Bausteine fuer "wer kauft/verkauft wann und wie" (Nutzer 25.11.: "du hast 2 Jahre Tickdaten - warum, wann, wie gekauft oder verkauft wird, um neue, bessere
# Strategien zu erfinden"). Aus allen 625 MNQ-Tick-Tagen (Databento, Aggressor-Seite, nur Front-Kontrakt je Datei):
#  (1) 10-Sekunden-Kerzen: OHLC, Volumen, Kaeufer-/Verkaeufer-Aggression, Anzahl Marktauftraege, Volumen aus 1-Lot-Auftraegen, aus Grossauftraegen (>= 20 Kontrakte
#      je Auftrag), aus Sweeps (ein Auftrag frisst mehrere Preisstufen), groesster Auftrag.
#  (2) Ereignisliste aller Marktauftraege >= 20 Kontrakte: Zeit (ns), Seite, Groesse, Preisstufen, erster/letzter Preis.
# "Marktauftrag" = aufeinanderfolgende Fills mit GLEICHEM Zeitstempel (ts_event) und gleicher Aggressor-Seite (ein Auftrag, der mehrere ruhende Orders trifft).
# Ausgabe in den Scratchpad (zu gross fuer git, jederzeit aus dem Datenrepo neu baubar).
import sys, os, glob, time, warnings; sys.path.insert(0, "/home/user/btc"); warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
from lesen import lies
SCR = "/tmp/claude-0/-home-user-chat-trading/753563d0-4c33-5f8a-8539-feba54a2882c/scratchpad/"
GROSS = 20

def tag_bauen(d):
    t = d.t.to_numpy(np.int64); p = d.price.to_numpy(np.float64); q = d["size"].to_numpy(np.int64); sd = d.side.to_numpy()
    sg = np.where(sd == "B", 1, np.where(sd == "A", -1, 0)).astype(np.int64)
    g0 = np.flatnonzero(np.r_[True, (t[1:] != t[:-1]) | (sg[1:] != sg[:-1])])          # Marktauftraege
    gq = np.add.reduceat(q, g0); gmax = np.maximum.reduceat(p, g0); gmin = np.minimum.reduceat(p, g0); gs = sg[g0]; gt = t[g0]
    ge = np.r_[g0[1:], len(t)] - 1
    b = t // 10_000_000_000; st = np.flatnonzero(np.r_[True, b[1:] != b[:-1]]); en = np.r_[st[1:], len(t)] - 1; bk = b[st]
    gb = np.searchsorted(bk, gt // 10_000_000_000)                                       # Kerze des Auftrags
    def gsum(mask, w):
        x = np.zeros(len(st)); np.add.at(x, gb[mask], w[mask]); return x
    gross = gq >= GROSS; sweep = gmax > gmin; eins = gq == 1
    gm = np.zeros(len(st)); np.maximum.at(gm, gb, gq)
    K = pd.DataFrame({"t": bk * 10, "o": p[st], "h": np.maximum.reduceat(p, st), "l": np.minimum.reduceat(p, st), "c": p[en],
                      "v": np.add.reduceat(q, st), "vb": np.add.reduceat(np.where(sg > 0, q, 0), st), "va": np.add.reduceat(np.where(sg < 0, q, 0), st),
                      "na": gsum(np.ones(len(gq), bool), np.ones(len(gq))), "e1b": gsum(eins & (gs > 0), gq.astype(float)), "e1a": gsum(eins & (gs < 0), gq.astype(float)),
                      "gb": gsum(gross & (gs > 0), gq.astype(float)), "ga": gsum(gross & (gs < 0), gq.astype(float)),
                      "swb": gsum(sweep & (gs > 0), gq.astype(float)), "swa": gsum(sweep & (gs < 0), gq.astype(float)), "maxa": gm,
                      "inst": d.inst.to_numpy(np.int64)[st]})
    for c in ("v", "vb", "va", "na", "e1b", "e1a", "gb", "ga", "swb", "swa", "maxa"): K[c] = K[c].astype(np.int32)
    for c in "ohlc": K[c] = K[c].astype(np.float32)
    E = pd.DataFrame({"t_ns": gt[gross], "seite": gs[gross].astype(np.int8), "q": gq[gross].astype(np.int32),
                      "stufen": np.round((gmax[gross] - gmin[gross]) / 0.25).astype(np.int16) + 1, "p0": p[g0][gross], "p1": p[ge][gross],
                      "inst": d.inst.to_numpy(np.int64)[g0][gross]})
    verteilung = np.bincount(np.minimum(gq, 200), minlength=201)                          # Auftragsgroessen-Verteilung (gekappt bei 200)
    return K, E, verteilung

if __name__ == "__main__":
    t0 = time.time(); fs = sorted(glob.glob("/home/user/btc/databento/MNQ_trades/*/*.parquet")); KK, EE = [], []; V = np.zeros(201, np.int64); VV = np.zeros(201, np.int64)
    for k, f in enumerate(fs):
        K, E, ver = tag_bauen(lies(f)); KK.append(K); EE.append(E); V += ver
        if k % 100 == 0: print(f"{k}/{len(fs)} {os.path.basename(f)} ({time.time() - t0:.0f}s)", flush=True)
    K = pd.concat(KK).sort_values("t").drop_duplicates("t", keep="last").reset_index(drop=True); E = pd.concat(EE).sort_values("t_ns").reset_index(drop=True)
    M = pd.read_parquet("daten/mnq_1m_db.parquet", columns=["c", "c_adj", "inst"]); off = (M.c_adj - M.c).groupby(M.inst).median()
    K["off"] = K.inst.map(off).astype(np.float32); E["off"] = E.inst.map(off)
    assert K.off.notna().all() and E.off.notna().all(), "Kontrakt ohne Rueckrechnungs-Abstand"
    K.to_parquet(SCR + "tick_10s.parquet"); E.to_parquet(SCR + "tick_grossauftraege.parquet"); np.save(SCR + "auftragsgroessen.npy", V)
    print(f"10-s-Kerzen {len(K):,} | Grossauftraege (>= {GROSS}) {len(E):,} | Laufzeit {time.time() - t0:.0f}s")
