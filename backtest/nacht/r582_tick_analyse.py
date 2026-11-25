# r582: Eigene Analyse des MNQ-Tickmarkts (Nutzer 25.11.: "Tickdaten MNQ-Markt analysieren und selber Sachen, Indikatoren und Strategien entwickeln").
# Daten: 245 Tage echte MNQ-Trades (Databento, Aggressor-Seite), 3 Bloecke. ENTWICKLUNG NUR auf Block 0 + 1; Block 2 (2026-09-21..11-23) bleibt fuer den Test gesperrt.
# Teil 1: Mikro-Minuten aus Ticks -> daten/tick_micro_1m.parquet: OHLC, Volumen, Kaeufer/Verkaeufer, 1-Kontrakt-Auftraege (Kleinanleger-Naehe), Grossauftraege >= 10,
#         groesster Auftrag, Up-/Downticks, Sweeps (ein Zeitstempel, mehrere Preise = Auftrag frisst mehrere Stufen), VWAP der Minute.
# Teil 2: Marktbild (Block 0+1): Auftragsgroessen, Tagesprofil, Autokorrelation von Renditen und Orderflow, Preiswirkung je Kontrakt (Kyle-Lambda).
# Teil 3: eigene Indikatoren (nur Vergangenheit) und ihre Vorhersagekraft fuer die Kursbewegung der naechsten 1/5/15/30/60 Min (Spearman-IC je Block, RTH 09:35-15:00),
#         plus mittlere Bewegung im oberen/unteren Zehntel (Punkte) gegen die Kosten von 1,74 Pkt je Runde.
import sys, os, glob, time, warnings; sys.path.insert(0, "/home/user/btc"); sys.path.insert(0, "nacht"); warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
from lesen import lies
TICKS = {os.path.basename(f)[:10]: f for f in sorted(glob.glob("/home/user/btc/databento/MNQ_trades/*/*.parquet"))}; ZIEL = "daten/tick_micro_1m.parquet"

def mikro_tag(d):
    t = d.t.to_numpy(np.int64); p = d.price.to_numpy(np.float64); q = d["size"].to_numpy(np.float64); sd = d.side.to_numpy()
    sg = np.where(sd == "B", 1.0, np.where(sd == "A", -1.0, 0.0)); m = t // 60_000_000_000
    st = np.flatnonzero(np.r_[True, m[1:] != m[:-1]]); en = np.r_[st[1:], len(m)] - 1; mk = m[st]; red = lambda x: np.add.reduceat(x, st)
    dp = np.r_[0.0, np.diff(p)]
    g0 = np.flatnonzero(np.r_[True, t[1:] != t[:-1]]); gmax = np.maximum.reduceat(p, g0); gmin = np.minimum.reduceat(p, g0); gq = np.add.reduceat(q, g0)
    sw = gmax > gmin; gi = np.searchsorted(mk, m[g0]); swb = np.zeros(len(st)); swa = np.zeros(len(st))
    np.add.at(swb, gi[sw & (sg[g0] > 0)], gq[sw & (sg[g0] > 0)]); np.add.at(swa, gi[sw & (sg[g0] < 0)], gq[sw & (sg[g0] < 0)])
    return pd.DataFrame({"t": mk * 60, "o": p[st], "h": np.maximum.reduceat(p, st), "l": np.minimum.reduceat(p, st), "c": p[en], "v": red(q),
                         "vb": red(np.where(sg > 0, q, 0)), "va": red(np.where(sg < 0, q, 0)), "n": np.diff(np.r_[st, len(m)]),
                         "v1b": red(np.where((sg > 0) & (q == 1), 1.0, 0)), "v1a": red(np.where((sg < 0) & (q == 1), 1.0, 0)),
                         "vbg": red(np.where((sg > 0) & (q >= 10), q, 0)), "vag": red(np.where((sg < 0) & (q >= 10), q, 0)), "maxq": np.maximum.reduceat(q, st),
                         "upt": red((dp > 0).astype(float)), "dnt": red((dp < 0).astype(float)), "swb": swb, "swa": swa, "vwap": red(p * q) / red(q),
                         "inst": d.inst.to_numpy(np.int64)[st]})

def mikro_bauen():
    T = []
    for k, (tag, f) in enumerate(TICKS.items()): T.append(mikro_tag(lies(f)))
    K = pd.concat(T).sort_values("t").drop_duplicates("t", keep="last").reset_index(drop=True)
    M = pd.read_parquet("daten/mnq_1m_db.parquet", columns=["c", "c_adj", "inst"]); off = (M.c_adj - M.c).groupby(M.inst).median(); K["off"] = K.inst.map(off).to_numpy()
    ny = pd.to_datetime(K.t, unit="s", utc=True).dt.tz_convert("America/New_York").dt.tz_localize(None)
    K["tag"] = ((ny - pd.Timestamp("2000-01-01")) // pd.Timedelta("1D")).to_numpy(np.int64); K["mi"] = (ny.dt.hour * 60 + ny.dt.minute).to_numpy()
    tage = np.unique(K.tag); K["block"] = np.r_[0, np.cumsum(np.diff(tage) > 4)][np.searchsorted(tage, K.tag)]
    for c in ("o", "h", "l", "c", "vwap"): K[c + "_a"] = K[c] + K.off
    K.to_parquet(ZIEL); return K

def roll(x, w): return pd.Series(x).rolling(w, min_periods=max(2, w // 2)).sum().to_numpy()
def merkmale(B):
    """Eigene Indikatoren je Minute (nur Vergangenheit bis Minutenende). B = Minuten eines Blocks (zeitlich sortiert, angepasste Kurse *_a)."""
    F = {}; C = B.c_a.to_numpy(); r1 = np.r_[np.nan, np.diff(C)]; sv = (B.vb - B.va).to_numpy(); v = B.v.to_numpy()
    sd60 = pd.Series(r1).rolling(60, min_periods=30).std().to_numpy()
    for w in (5, 15, 60):
        F[f"OFI {w}"] = roll(sv, w) / np.maximum(roll(v, w), 1)                                                     # Kaufdruck gesamt
        F[f"Gross-Imbalance {w}"] = roll((B.vbg - B.vag).to_numpy(), w) / np.maximum(roll((B.vbg + B.vag).to_numpy(), w), 1)
        F[f"1-Lot-Imbalance {w}"] = roll((B.v1b - B.v1a).to_numpy(), w) / np.maximum(roll((B.v1b + B.v1a).to_numpy(), w), 1)
        F[f"Sweep-Imbalance {w}"] = roll((B.swb - B.swa).to_numpy(), w) / np.maximum(roll((B.swb + B.swa).to_numpy(), w), 1)
        F[f"Tick-Regel {w}"] = roll((B.upt - B.dnt).to_numpy(), w) / np.maximum(roll((B.upt + B.dnt).to_numpy(), w), 1)
        F[f"Rendite {w}"] = (C - np.r_[np.full(w, np.nan), C[:-w]]) / (sd60 * np.sqrt(w))
        sd_ = lambda x: pd.Series(x).expanding(min_periods=500).std().shift(1).to_numpy()                    # nur Vergangenheit
        F[f"Fluss ohne Preis {w}"] = F[f"OFI {w}"] / sd_(F[f"OFI {w}"]) - F[f"Rendite {w}"] / sd_(F[f"Rendite {w}"])   # Druck, der (noch) nicht im Kurs ist
    rng15 = pd.Series(B.h_a).rolling(15).max().to_numpy() - pd.Series(B.l_a).rolling(15).min().to_numpy()
    ab = np.log(roll(v, 15) / (rng15 + 0.25)); F["Absorption 15"] = ab - pd.Series(ab).rolling(390, min_periods=100).mean().to_numpy()
    mi = B.mi.to_numpy(); n5 = roll(B.n.to_numpy(), 5); erw = pd.Series(n5).groupby(mi).transform(lambda x: x.shift(1).rolling(10, min_periods=3).mean()).to_numpy()
    F["Aktivitaets-Ueberraschung 5"] = np.log(n5 / erw)
    gr = roll(v, 15) / np.maximum(roll(B.n.to_numpy(), 15), 1); F["Auftragsgroesse-Ueberraschung 15"] = np.log(gr / pd.Series(gr).rolling(390, min_periods=100).mean().to_numpy())
    F["Vola-Verhaeltnis 15/60"] = pd.Series(r1).rolling(15).std().to_numpy() / sd60
    s_rv = pd.Series(r1); s_sv = pd.Series(sv)
    F["Preiswirkung 30"] = (s_rv.rolling(30).cov(s_sv) / s_sv.rolling(30).var()).to_numpy()
    F["Fluss-Persistenz 15"] = s_sv.rolling(15).corr(s_sv.shift(1)).to_numpy()
    F["Max-Auftrag-Ueberraschung 15"] = np.log(pd.Series(B.maxq).rolling(15).max().to_numpy() / pd.Series(B.maxq).rolling(390, min_periods=100).median().to_numpy())
    tag = B.tag.to_numpy(); rth = (mi >= 570) & (mi < 960); pv = np.where(rth, B.vwap_a.to_numpy() * v, 0); vv = np.where(rth, v, 0)
    sv_ = pd.Series(pv).groupby(tag).cumsum().to_numpy(); vv_ = pd.Series(vv).groupby(tag).cumsum().to_numpy()
    F["VWAP-Abstand"] = np.where(vv_ > 0, (C - sv_ / np.maximum(vv_, 1)) / (sd60 * np.sqrt(60)), np.nan)
    return F

def ziele(B, hs=(1, 5, 15, 30, 60)):
    C = B.c_a.to_numpy(); mi = B.mi.to_numpy(); tag = B.tag.to_numpy(); Z = {}
    for h in hs:
        fw = np.r_[C[h:], np.full(h, np.nan)] - C; ok = (np.r_[tag[h:], np.full(h, -1)] == tag) & (np.r_[mi[h:], np.full(h, 0)] < 960); Z[h] = np.where(ok, fw, np.nan)
    return Z

if __name__ == "__main__":
    t0 = time.time(); K = mikro_bauen() if not os.path.exists(ZIEL) else pd.read_parquet(ZIEL); print(f"Mikro-Minuten: {len(K)} ({time.time() - t0:.0f}s)", flush=True)
    E = K[K.block < 2]; R = E[(E.mi >= 570) & (E.mi < 960)]; nt = R.tag.nunique()
    print("\n=== TEIL 2: MARKTBILD (Block 0+1, RTH 09:30-16:00) ===")
    print(f"Handelstage {nt} | Trades/Tag {R.n.sum() / nt:,.0f} | Kontrakte/Tag {R.v.sum() / nt:,.0f} | mittlere Auftragsgroesse {R.v.sum() / R.n.sum():.2f}")
    print(f"Anteil Volumen: 1-Kontrakt-Auftraege {100 * (R.v1b + R.v1a).sum() / R.v.sum():.1f} % | Grossauftraege >= 10: {100 * (R.vbg + R.vag).sum() / R.v.sum():.1f} % | "
          f"Sweeps: {100 * (R.swb + R.swa).sum() / R.v.sum():.1f} % | Kaeufer-Anteil {100 * R.vb.sum() / (R.vb + R.va).sum():.1f} %")
    P = R.assign(slot=(R.mi // 30) * 30).groupby("slot").agg(trades=("n", "mean"), kontrakte=("v", "mean"), groesse=("v", "sum"), anz=("n", "sum"), spanne=("h", "mean"))
    P["groesse"] = P.groesse / P.anz; P.index = [f"{s // 60:02d}:{s % 60:02d}" for s in P.index]
    sp = (R.h - R.l).groupby((R.mi // 30) * 30).mean().to_numpy(); P["Spanne/Min"] = sp; print("Tagesprofil je 30 Min (Mittel je Minute):"); print(P[["trades", "kontrakte", "groesse", "Spanne/Min"]].round(2).to_string())
    for b in (0, 1):
        B = K[K.block == b].reset_index(drop=True); C = B.c_a.to_numpy(); mi = B.mi.to_numpy(); rth = (mi >= 575) & (mi < 955)
        z = []
        for h in (1, 5, 15):
            cur = C[h:] - C[:-h]; prev = np.r_[np.full(h, np.nan), cur[:-h]]                   # cur[i] = C[i+h]-C[i], prev[i] = C[i]-C[i-h]
            m = rth[:len(cur)] & np.isfinite(prev) & np.isfinite(cur); z.append(f"{h} Min: {np.corrcoef(prev[m], cur[m])[0, 1]:+.3f}")
        sv = (B.vb - B.va).to_numpy(); r1 = np.r_[np.nan, np.diff(C)]; m = rth & np.isfinite(r1)
        lam = np.polyfit(sv[m], r1[m], 1)[0]; ac = pd.Series(sv[m]).autocorr(1); ac5 = pd.Series(sv[m]).autocorr(5)
        print(f"Block {b}: Rendite-Autokorrelation (gleich lange Folgeabschnitte) {' | '.join(z)} | Orderflow-Autokorr. Lag 1 {ac:+.3f}, Lag 5 {ac5:+.3f} | "
              f"Preiswirkung {lam * 100:.2f} Pkt je 100 Netto-Kontrakte/Min | Anteil Preisbewegung durch Orderflow (R^2) {np.corrcoef(sv[m], r1[m])[0, 1] ** 2:.2f}")
    print(f"\n=== TEIL 3: EIGENE INDIKATOREN -> Vorhersage (Spearman-IC, nur Block 0 und 1; Block 2 gesperrt) ===  ({time.time() - t0:.0f}s)", flush=True)
    zeilen = []
    for b in (0, 1):
        B = K[K.block == b].reset_index(drop=True); F = merkmale(B); Z = ziele(B); mi = B.mi.to_numpy(); tage = np.unique(B.tag[(mi >= 570) & (mi < 960)])
        ok = (mi >= 575) & (mi < 900) & np.isin(B.tag, tage[10:])                                                        # 10 Tage Anlauf je Block
        for nm, x in F.items():
            for h, y in Z.items():
                m = ok & np.isfinite(x) & np.isfinite(y)
                if m.sum() < 1000: continue
                ic = pd.Series(x[m]).rank().corr(pd.Series(y[m]).rank()); q1, q9 = np.quantile(x[m], [0.1, 0.9])
                zeilen.append({"Indikator": nm, "h": h, "Block": b, "IC": ic, "oben Pkt": y[m][x[m] >= q9].mean(), "unten Pkt": y[m][x[m] <= q1].mean(), "N": int(m.sum())})
    T = pd.DataFrame(zeilen); T.to_csv("nacht/r582_ic.csv", index=False)
    W = T.pivot_table(index=["Indikator", "h"], columns="Block", values=["IC", "oben Pkt", "unten Pkt"])
    W.columns = [f"{a} B{b}" for a, b in W.columns]; W["stabil"] = (np.sign(W["IC B0"]) == np.sign(W["IC B1"])) & (W[["IC B0", "IC B1"]].abs().min(axis=1) >= 0.02)
    W["Rand > Kosten"] = W.apply(lambda r: (np.sign(r["IC B0"]) * min(r["oben Pkt B0"] - r["unten Pkt B0"], r["oben Pkt B1"] - r["unten Pkt B1"]) / 2) > 1.74, axis=1)
    pd.set_option("display.width", 250); pd.set_option("display.max_rows", 300)
    print(W.round(3).sort_values("IC B0").to_string())
    print("\nSTABIL (gleiches Vorzeichen, |IC| >= 0,02 in beiden Bloecken):"); print(W[W.stabil].round(3).to_string())
    print(f"Laufzeit {time.time() - t0:.0f}s")
