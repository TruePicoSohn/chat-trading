# Runde 431 (Nutzer: "such nach allem - du sagst wo es lang geht"): KREUZMARKT-VORLAUF. Laufen BTC/ETH/SOL (Binance, 24/7) dem MNQ voraus?
#   1) Korrelation Krypto-Rendite Minute m -> MNQ-Rendite Minute m+1..m+5 (je Sitzung), Vergleich mit MNQ-Eigenkorrelation.
#   2) Handel: Signal am Ende von Minute m (Krypto-k-Minuten-Bewegung in sigma, bzw. Divergenz Krypto vs MNQ), Einstieg MNQ Markt naechste Kerze +1 Tick,
#      Ausstieg Stop/Ziel in ATR oder Zeit, 0,5 Pkt Gebuehr. 3-Teil-Pruefung + Zufall: Krypto zeitlich um zufaellige 3..60 Tage versetzt (Struktur bleibt, Gleichlauf weg).
import sys, itertools; _s = open("nacht/r428_grosssuche.py").read(); exec(_s[:_s.rindex('\nif __name__')])
import glob as _g
DATEN = sorted(_g.glob("daten/ticks_MNQ/trades_london/*.parquet"))
def utc_minute(B):
    tag = B["tag"].astype(np.int64); d0 = np.array([int(pd.Timestamp(os.path.basename(DATEN[k])[:10], tz="America/New_York").tz_convert("UTC").value // 10**9) for k in range(len(DATEN))])
    return d0[tag] + B["tod"].astype(np.int64) * 60
def krypto(name, t, versatz=0):
    x = pd.read_parquet(f"daten/{name}_binance_1m_247.parquet", columns=["t", "c"]).drop_duplicates("t").set_index("t").c
    full = x.reindex(np.arange(x.index.min(), x.index.max() + 60, 60)).ffill()
    lc = np.log(full); out = {}
    for k in (1, 2, 5):
        r = lc.diff(k); z = r / r.rolling(1440, min_periods=300).std()
        out[k] = z.reindex(t - versatz).to_numpy()          # Signal am Ende der Minute t (Binance-Kerze t = Minute [t, t+60))
    return out
def mnq_z(B):
    C = B["C"]; tag = B["tag"].astype(np.int64); out = {}
    for k in (1, 2, 5):
        r = C - np.r_[np.full(k, np.nan), C[:-k]]; r[np.r_[np.ones(k, bool), tag[k:] != tag[:-k]]] = np.nan
        sd = pd.Series(r).rolling(1000, min_periods=200).std().to_numpy(); out[k] = r / sd
    return out
def korrelation(B, Z):
    C, O, tag, tod = B["C"], B["O"], B["tag"].astype(np.int64), B["tod"]; zeilen = []
    for h in (1, 2, 5):
        fw = np.full(len(C), np.nan); ok = np.r_[tag[h:] == tag[:-h], np.zeros(h, bool)]; fw[:-h] = C[h:] - O[1:len(C) - h + 1]; fw[~ok] = np.nan
        for sn, sm in (("alle", np.ones(len(C), bool)), ("Asien+London", tod < 570), ("NY", (tod >= 570) & (tod < 960))):
            for an, z in Z.items():
                m = sm & np.isfinite(z) & np.isfinite(fw)
                zeilen.append((h, sn, an, m.sum(), np.corrcoef(z[m], fw[m])[0, 1]))
    return pd.DataFrame(zeilen, columns=["MNQ_vorwaerts_Min", "Sitzung", "Signal (1-Min-z)", "n", "Korrelation"])
AUS2 = ((1.0, 1.0, 5), (1.0, 2.0, 15), (2.0, 1.0, 15), (1.5, 3.0, 30), (3.0, 10.0, 3))
def suche(B, KZ, MZ, name):
    O, H, L, C, tod = B["O"], B["H"], B["L"], B["C"], B["tod"]; tag = B["tag"].astype(np.int64)
    tr_ = np.maximum(H - L, np.maximum(abs(H - np.r_[C[0], C[:-1]]), abs(L - np.r_[C[0], C[:-1]]))); atr = np.nan_to_num(rolling_tag(tr_, 14, "mean", tag))
    tage = np.unique(tag); nT = len(tage); g1 = tage[int(nT * 0.55)]; g2 = tage[int(nT * 0.75)]; n1 = np.sum(tage < g1); n3 = np.sum(tage >= g2)
    sess = {"alle": np.ones(len(C), bool), "Asien+London": tod < 570, "NY": (tod >= 570) & (tod < 960)}; rows = []; zahl = 0
    KZ = dict(KZ); KZ["Krypto-Mittel"] = {k: np.nanmean(np.vstack([KZ[a][k] for a in ("btc", "eth", "sol")]), axis=0) for k in (1, 2, 5)}
    for (an, Zk), k, thr, modus, (sn, sv), (sa, za, tm) in itertools.product(KZ.items(), (1, 2, 5), (1.5, 2.0, 2.5, 3.0), ("Krypto-Richtung", "Divergenz"), sess.items(), AUS2):
        zc = np.nan_to_num(Zk[k]); zm = np.nan_to_num(MZ[k]); zahl += 1
        if modus == "Krypto-Richtung": s = np.where(zc > thr, 1, np.where(zc < -thr, -1, 0))
        else: dz = zc - zm; s = np.where((dz > thr) & (zc > 0.5), 1, np.where((dz < -thr) & (zc < -0.5), -1, 0))
        s = np.where(sv, s, 0).astype(np.int64)
        r, t = sim2(O, H, L, C, tag, s, atr * sa, atr * za, tm, TK, 0.5); v = r * 2.0
        a1 = v[t < g1]
        if len(a1) < n1 * 0.5: continue
        a2 = v[(t >= g1) & (t < g2)]; a3 = v[t >= g2]
        rows.append((an, k, thr, modus, sn, sa, za, tm, len(a1) / n1, (a1 > 0).mean(), pf(a1), pf(a2), pf(a3), len(a3) / n3, a3.sum() / n3))
    R = pd.DataFrame(rows, columns=["Signal", "k_Min", "Schwelle", "Modus", "Sitzung", "Stop_ATR", "Ziel_ATR", "Zeit", "T1_Tag", "WR1", "PF1", "PF2", "PF3", "T3_Tag", "USD3_Tag"])
    f = R[(R.PF1 >= 1.1) & (R.PF2 >= 1.1)]; top = f.sort_values("PF1", ascending=False).head(20)
    print(f"  {name}: {zahl} Varianten | >= 0,5 Trades/Tag: {len(R)} | bester PF1 {R.PF1.max():.2f} | PF1&PF2 >= 1,1: {len(f)}"
          + (f" | Endtest Top 20: Median PF3 {top.PF3.median():.2f}, bester {top.PF3.max():.2f}, Anteil > 1: {(top.PF3 > 1).mean():.0%}, PF3>=4: {(top.PF3 >= 4).sum()}" if len(top) else ""), flush=True)
    return R, top
if __name__ == "__main__":
    B = balken(); t = utc_minute(B); MZ = mnq_z(B); pd.set_option("display.width", 250)
    KZ = {a: krypto(a, t) for a in ("btc", "eth", "sol")}
    print("Abdeckung Krypto:", {a: f"{np.isfinite(KZ[a][1]).mean():.0%}" for a in KZ}, flush=True)
    Z1 = {f"{a.upper()} 1-Min": KZ[a][1] for a in KZ}; Z1["MNQ selbst 1-Min"] = MZ[1]
    print("\n=== Korrelation Signal -> spaetere MNQ-Bewegung (ab Eroeffnung naechste Kerze) ===\n" + korrelation(B, Z1).round(4).to_string(index=False), flush=True)
    R, top = suche(B, KZ, MZ, "ECHT"); R.to_csv("nacht/r431_kandidaten.csv", index=False)
    if len(top): print(top.round(2).to_string(index=False), flush=True)
    rng = np.random.default_rng(431)
    for z in range(2):
        vs = int(rng.integers(3, 60)) * 86400; KZr = {a: krypto(a, t, vs) for a in ("btc", "eth", "sol")}
        print(f"Zufall {z + 1}: Krypto um {vs // 86400} Tage versetzt", flush=True); suche(B, KZr, MZ, f"ZUFALL {z + 1}")
