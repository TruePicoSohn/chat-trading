# r591b: WER kauft/verkauft WANN und WIE - Marktbild aus echten MNQ-Ticks. NUR ENTWICKLUNGSJAHR (2024-11-24 .. 2025-11-23, CME-Sitzungen bis So 18:00 ET);
# das zweite Jahr (ab 2025-11-23 23:00 UTC) bleibt fuer den einmaligen Test der daraus abgeleiteten Regeln GESPERRT (wird hier nicht geladen).
# Bausteine aus r591a (10-s-Kerzen, Marktauftraege >= 20 Kontrakte). Kosten zum Vergleich: streng 1,74 Pkt je Runde.
#  W  WANN: 30-Min-Fenster der CME-Sitzung (18:00-17:00 ET): Volumen-Anteil, Auftraege/Min, mittlere Auftragsgroesse, Anteil Gross-/1-Lot-/Sweep-Volumen,
#     Schwankung, mittlere Kursbewegung (Drift, t-Wert), Preiswirkung je 100 Netto-Kontrakte, Fortsetzung des Kaufdrucks ins naechste Fenster.
#  H  WIE/WER: welche Auftragsgroesse bewegt den Kurs (gleichzeitig) und welche sagt das naechste 15-Min-Fenster voraus (nicht ueberlappend, RTH).
#  G  Grossauftraege als Ereignis: Kursweg (in Auftragsrichtung) -5 Min .. +60 Min, nach Groesse, Sweep, Haeufung, RTH/ETH.
#  L  Level-Ausbrueche (RTH 09:45-15:30): Vortageshoch/-tief, Overnight-Hoch/-Tief, 15-Min-Eroeffnungsspanne: Fortsetzung nach dem Bruch je nach Kaufdruck
#     beim Bruch; Rueckeroberung binnen 2 Min (Fehlausbruch / Stop-Jagd) und Kurs danach.
#  A  Absorption (10 s): starker aggressiver Verkauf, aber Kurs faellt nicht (bzw. gespiegelt) - am lokalen Tief/Hoch und allgemein.
#  X  Erschoepfung: 1-Min-Kerzen mit Bewegung >= 4 Streuungen UND starkem Fluss in dieselbe Richtung - Fortsetzung oder Umkehr?
import sys, time, warnings; warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
SCR = "/tmp/claude-0/-home-user-chat-trading/753563d0-4c33-5f8a-8539-feba54a2882c/scratchpad/"
SPLIT = int(pd.Timestamp("2025-11-23 23:00", tz="UTC").timestamp())          # So 18:00 ET: Beginn des gesperrten Testjahres
KOST = 1.74
pd.set_option("display.width", 250); pd.set_option("display.max_rows", 200); pd.set_option("display.max_columns", 40)

def laden(bis=SPLIT, ab=0):
    K = pd.read_parquet(SCR + "tick_10s.parquet"); K = K[(K.t >= ab) & (K.t < bis)].reset_index(drop=True)
    for c in "ohlc": K[c + "a"] = K[c].astype(np.float64) + K.off.astype(np.float64)
    ny = pd.to_datetime(K.t, unit="s", utc=True).dt.tz_convert("America/New_York")
    K["sek"] = (ny.dt.hour * 3600 + ny.dt.minute * 60 + ny.dt.second).to_numpy()
    tag = ((ny.dt.tz_localize(None).dt.normalize() - pd.Timestamp("2000-01-01")) // pd.Timedelta("1D")).to_numpy(np.int64)
    K["ts"] = tag + (K.sek >= 18 * 3600)                                      # CME-Sitzung (ab 18:00 ET = naechster Handelstag)
    K["wt"] = ((K.ts + 5) % 7).to_numpy()                                    # 2000-01-01 = Samstag -> 0 = Montag
    K["rth"] = (K.sek >= 9 * 3600 + 1800) & (K.sek < 16 * 3600)
    K["nf"] = (K.vb - K.va).astype(np.float64)
    E = pd.read_parquet(SCR + "tick_grossauftraege.parquet"); E = E[(E.t_ns >= ab * 10**9) & (E.t_ns < bis * 10**9)].reset_index(drop=True)
    return K, E

def preis_bei(K, t_sek):
    """Schlusskurs (angepasst) der letzten 10-s-Kerze, die bis t_sek begonnen hat; NaN, wenn diese Kerze > 120 s vor t_sek liegt (Luecke/Handelspause)."""
    T = K.t.to_numpy(); i = np.searchsorted(T, t_sek, side="right") - 1; ok = (i >= 0) & (t_sek - T[np.maximum(i, 0)] <= 120)
    return np.where(ok, K.ca.to_numpy()[np.maximum(i, 0)], np.nan)

def w_wann(K):
    s = (K.sek - 18 * 3600) % 86400; K = K.assign(slot=s // 1800)
    dc = np.r_[np.nan, np.diff(K.ca.to_numpy())]; gl = np.r_[False, (np.diff(K.t.to_numpy()) == 10) & (np.diff(K.ts.to_numpy()) == 0)]
    K = K.assign(dc=np.where(gl, dc, np.nan))
    G = K.groupby(["ts", "slot"]).agg(v=("v", "sum"), nf=("nf", "sum"), na=("na", "sum"), gr=("gb", "sum"), ga=("ga", "sum"), e1=("e1b", "sum"), e1a=("e1a", "sum"),
                                      sw=("swb", "sum"), swa=("swa", "sum"), c=("ca", "last"), o=("oa", "first"), dcs=("dc", lambda x: np.nanstd(x)))
    G["ret"] = G.c - G.o; G["vt"] = G.groupby(level=0).v.transform("sum"); G["nf_next"] = G.groupby(level=0).nf.shift(-1)
    G = G.reset_index()
    a = K.dropna(subset=["dc"]); lam = a.groupby("slot").apply(lambda x: np.cov(x.dc, x.nf)[0, 1] / max(np.var(x.nf), 1e-9) * 100)
    W = G.groupby("slot").apply(lambda x: pd.Series({
        "Volumen %": 100 * (x.v / x.vt).mean(), "Auftraege/Min": x.na.mean() / 30, "Kontrakte/Auftrag": x.v.sum() / max(x.na.sum(), 1),
        "Gross-Anteil %": 100 * (x.gr + x.ga).sum() / x.v.sum(), "1-Lot-Anteil %": 100 * (x.e1 + x.e1a).sum() / x.v.sum(), "Sweep-Anteil %": 100 * (x.sw + x.swa).sum() / x.v.sum(),
        "Schwankung Pkt (30 Min)": x.ret.std(), "Drift Pkt": x.ret.mean(), "Drift t": x.ret.mean() / x.ret.std() * np.sqrt(len(x)),
        "Druck->naechstes Fenster (corr)": x[["nf", "nf_next"]].corr().iloc[0, 1], "Tage": len(x)}))
    W["Pkt je 100 Netto-Kontr."] = lam
    W.index = [f"{(18 + i // 2) % 24:02d}:{'30' if i % 2 else '00'}" for i in W.index]
    return W.round(2)

def h_wer(K):
    R = K[K.rth].copy(); R["fen"] = (R.sek - 34200) // 900
    R["e1n"] = R.e1b - R.e1a; R["grn"] = R.gb - R.ga; R["rest"] = R.nf - R.e1n - R.grn
    G = R.groupby(["ts", "fen"]).agg(e1n=("e1n", "sum"), grn=("grn", "sum"), rest=("rest", "sum"), o=("oa", "first"), c=("ca", "last"), v=("v", "sum")).reset_index()
    G["ret"] = G.c - G.o; G["ret_next"] = G.groupby("ts").ret.shift(-1)
    def ols(y, X):
        m = np.isfinite(y) & np.isfinite(X).all(axis=1); y = y[m]; X = np.c_[np.ones(m.sum()), X[m]]
        b = np.linalg.lstsq(X, y, rcond=None)[0]; e = y - X @ b; s2 = e @ e / (len(y) - X.shape[1]); se = np.sqrt(np.diag(s2 * np.linalg.inv(X.T @ X)))
        return b[1:], (b / se)[1:], 1 - (e @ e) / ((y - y.mean()) @ (y - y.mean())), len(y)
    X = G[["e1n", "grn", "rest"]].to_numpy() / 100.0; zeilen = []
    for nm, y in (("gleichzeitig (Kurs im selben 15-Min-Fenster)", G.ret.to_numpy()), ("Vorhersage (naechstes 15-Min-Fenster)", G.ret_next.to_numpy())):
        b, t, r2, n = ols(y, X)
        zeilen.append({"Zielgroesse": nm, "1-Lot Pkt/100": b[0], "t 1-Lot": t[0], "Gross (>=20) Pkt/100": b[1], "t Gross": t[1], "Rest Pkt/100": b[2], "t Rest": t[2], "R2": r2, "N": n})
    return pd.DataFrame(zeilen).round(3), G

HOR = (("-5m", -300), ("-1m", -60), ("+10s", 10), ("+30s", 30), ("+1m", 60), ("+5m", 300), ("+15m", 900), ("+30m", 1800), ("+60m", 3600))
def g_gross(K, E):
    te = E.t_ns.to_numpy() / 1e9; ref = E.p0.to_numpy() + E.off.to_numpy(); sd = E.seite.to_numpy().astype(float)
    for nm, h in HOR: E[nm] = (preis_bei(K, te + h) - ref) * sd if h > 0 else (ref - preis_bei(K, te + h)) * sd
    ny = pd.to_datetime(E.t_ns, unit="ns", utc=True).dt.tz_convert("America/New_York"); sek = (ny.dt.hour * 3600 + ny.dt.minute * 60).to_numpy()
    E["rth"] = (sek >= 34200) & (sek < 57600)
    tt = E.t_ns.to_numpy(); ss = E.seite.to_numpy(); n_cl = np.zeros(len(E), int)                       # gleichseitige Grossauftraege in den 30 s DAVOR (inkl. selbst)
    for s_ in (1, -1):
        idx = np.flatnonzero(ss == s_); tx = tt[idx]; n_cl[idx] = np.arange(len(idx)) - np.searchsorted(tx, tx - 30 * 10**9) + 1
    E["haeufung"] = n_cl
    gruppen = {"alle >= 20": np.ones(len(E), bool), "20-49": (E.q < 50).to_numpy(), "50-99": ((E.q >= 50) & (E.q < 100)).to_numpy(), ">= 100": (E.q >= 100).to_numpy(),
               "RTH": E.rth.to_numpy(), "ausserhalb RTH": ~E.rth.to_numpy(), "Sweep >= 3 Stufen": (E.stufen >= 3).to_numpy(), "1 Stufe (gegen Eisberg/Wand)": (E.stufen == 1).to_numpy(),
               "Haeufung >= 3 in 30 s": (E.haeufung >= 3).to_numpy(), "Haeufung >= 6 in 30 s": (E.haeufung >= 6).to_numpy(), "Kaeufe": (E.seite > 0).to_numpy(), "Verkaeufe": (E.seite < 0).to_numpy()}
    Z = pd.DataFrame({g: {**{nm: E.loc[m, nm].mean() for nm, _ in HOR}, "N": int(m.sum())} for g, m in gruppen.items()}).T
    return Z.round(2), E

def l_level(K):
    ev = []
    # Tageswerte: Vortag RTH-Hoch/-Tief, Overnight (Sitzungsbeginn bis 09:30), Eroeffnungsspanne 09:30-09:45
    R = K[K.rth]; rth_hl = R.groupby("ts").agg(h=("ha", "max"), l=("la", "min"))
    on = K[K.sek >= 18 * 3600].groupby("ts").agg(h=("ha", "max"), l=("la", "min")).join(K[(K.sek < 34200) & (K.sek < 18 * 3600)].groupby("ts").agg(h2=("ha", "max"), l2=("la", "min")), how="outer")
    on_h = on[["h", "h2"]].max(axis=1); on_l = on[["l", "l2"]].min(axis=1)
    orr = K[(K.sek >= 34200) & (K.sek < 35100)].groupby("ts").agg(h=("ha", "max"), l=("la", "min"))
    tage = sorted(rth_hl.index); vor = {t: tage[i - 1] for i, t in enumerate(tage) if i > 0}
    T = K.t.to_numpy(); CA = K.ca.to_numpy(); HA = K.ha.to_numpy(); LA = K.la.to_numpy(); NF = K.nf.to_numpy(); V = K.v.to_numpy().astype(float); GB = (K.gb - K.ga).to_numpy().astype(float)
    SEK = K.sek.to_numpy(); TS = K.ts.to_numpy()
    st = np.flatnonzero(np.r_[True, TS[1:] != TS[:-1]]); en = np.r_[st[1:], len(TS)]
    for a, b in zip(st, en):
        ts = TS[a]
        if ts not in vor or ts not in orr.index: continue
        lv = {"Vortageshoch": (rth_hl.at[vor[ts], "h"], 1), "Vortagestief": (rth_hl.at[vor[ts], "l"], -1), "Overnight-Hoch": (on_h.get(ts, np.nan), 1),
              "Overnight-Tief": (on_l.get(ts, np.nan), -1), "OR15-Hoch": (orr.at[ts, "h"], 1), "OR15-Tief": (orr.at[ts, "l"], -1)}
        ii = np.arange(a, b); fen = ii[(SEK[ii] >= 35100) & (SEK[ii] < 55800)]                     # 09:45-15:30
        if len(fen) == 0: continue
        for nm, (L, d) in lv.items():
            if not np.isfinite(L): continue
            j0 = fen[0]
            if (d == 1 and CA[j0 - 1] > L) or (d == -1 and CA[j0 - 1] < L): continue               # schon vor 09:45 jenseits des Levels -> kein frischer Bruch
            hit = fen[(HA[fen] >= L + 0.25)] if d == 1 else fen[(LA[fen] <= L - 0.25)]
            if len(hit) == 0: continue
            j = hit[0]; j3 = min(j + 2, b - 1)                                                      # Bruch-Kerze + 20 s = 30 s Fenster
            nf30 = NF[j:j3 + 1].sum() * d; v30 = V[j:j3 + 1].sum(); vor30 = V[max(a, j - 180):j].mean() * 3 if j - a > 30 else np.nan  # Volumen der 30 Min davor je 30 s
            gr30 = GB[j:j3 + 1].sum() * d; t0 = T[j3] + 10; p0 = CA[j3]
            r = {f"+{m}m": (preis_bei(K, np.array([t0 + 60 * m]))[0] - p0) * d for m in (5, 15, 30, 60)}
            # Rueckeroberung binnen 2 Min nach dem Bruch: Schluss wieder diesseits des Levels
            k = np.arange(j, min(j + 13, b)); rk = k[(CA[k] < L)] if d == 1 else k[(CA[k] > L)]
            rueck = len(rk) > 0; rr = {}
            if rueck:
                jr = rk[0]; tr_ = T[jr] + 10; pr = CA[jr]; rr = {f"Fade +{m}m": (pr - preis_bei(K, np.array([tr_ + 60 * m]))[0]) * d for m in (5, 15, 30, 60)}
            ev.append({"ts": ts, "Level": nm, "d": d, "sek": SEK[j], "Druck30": nf30 / max(v30, 1), "Volumen-Faktor": v30 / vor30 if vor30 and vor30 > 0 else np.nan,
                       "Gross30": gr30, "Rueckeroberung": rueck, **r, **rr})
    L_ = pd.DataFrame(ev)
    L_["Druck-Drittel"] = pd.qcut(L_["Druck30"], 3, labels=["schwach/gegen", "mittel", "stark mit"])
    hz = ["+5m", "+15m", "+30m", "+60m"]; fz = ["Fade +5m", "Fade +15m", "Fade +30m", "Fade +60m"]
    A1 = L_.groupby(["Level"])[hz].mean().join(L_.groupby("Level").size().rename("N")).join(L_.groupby("Level").Rueckeroberung.mean().rename("Rueckerob. %") * 100)
    A2 = L_.groupby(["Druck-Drittel"])[hz].mean().join(L_.groupby("Druck-Drittel").size().rename("N"))
    A3 = L_[L_.Rueckeroberung].groupby("Level")[fz].mean().join(L_[L_.Rueckeroberung].groupby("Level").size().rename("N"))
    A4 = L_.assign(vf=pd.qcut(L_["Volumen-Faktor"], 3, labels=["wenig Vol.", "mittel", "viel Vol."])).groupby("vf")[hz].mean()
    return A1.round(2), A2.round(2), A3.round(2), A4.round(2), L_

def a_absorption(K):
    R = K[(K.sek >= 34500) & (K.sek < 57000)].copy()                                                # 09:35-15:50
    out = []
    for ts, X in R.groupby("ts"):
        v = X.v.to_numpy().astype(float); nf = X.nf.to_numpy(); o = X.oa.to_numpy(); c = X.ca.to_numpy(); l = X.la.to_numpy(); h = X.ha.to_numpy(); t = X.t.to_numpy()
        vm = pd.Series(v).rolling(180, min_periods=60).mean().shift(1).to_numpy()                     # mittleres 10-s-Volumen der 30 Min davor
        lo30 = pd.Series(l).rolling(30, min_periods=10).min().shift(1).to_numpy(); hi30 = pd.Series(h).rolling(30, min_periods=10).max().shift(1).to_numpy()
        stark = (v >= 3 * vm) & (np.abs(nf) >= 0.4 * v)                                                # 3x Volumen, >= 70/30 einseitig
        for i in np.flatnonzero(stark):
            d_fl = np.sign(nf[i]); bew = (c[i] - o[i]) * d_fl                                          # Kursbewegung in Flussrichtung
            am_rand = (d_fl < 0 and l[i] <= lo30[i]) or (d_fl > 0 and h[i] >= hi30[i])
            out.append({"t": t[i] + 10, "ref": c[i], "d_fl": d_fl, "absorbiert": bew <= 0, "am_rand": am_rand})
    A = pd.DataFrame(out); tt = A.t.to_numpy()
    for m in (1, 5, 15, 30): A[f"+{m}m"] = (preis_bei(K, tt + 60 * m) - A.ref) * A.d_fl                # in FLUSSRICHTUNG (negativ = Umkehr)
    Z = A.groupby(["absorbiert", "am_rand"])[[f"+{m}m" for m in (1, 5, 15, 30)]].mean().join(A.groupby(["absorbiert", "am_rand"]).size().rename("N"))
    return Z.round(2), A

def x_erschoepfung(K):
    R = K[K.rth].copy(); R["m"] = R.t // 60
    M = R.groupby("m").agg(o=("oa", "first"), c=("ca", "last"), nf=("nf", "sum"), v=("v", "sum"), ts=("ts", "first"), sek=("sek", "first")).reset_index()
    out = []
    for ts, X in M.groupby("ts"):
        r = (X.c - X.o).to_numpy(); sd = pd.Series(r).rolling(60, min_periods=20).std().shift(1).to_numpy(); fl = (X.nf / X.v).to_numpy()
        for i in np.flatnonzero((np.abs(r) >= 4 * sd) & (X.sek.to_numpy() >= 34500) & (X.sek.to_numpy() < 55800)):
            d = np.sign(r[i]); out.append({"t": (X.m.iloc[i] + 1) * 60, "ref": X.c.iloc[i], "d": d, "fluss_mit": fl[i] * d, "z": abs(r[i]) / sd[i]})
    A = pd.DataFrame(out); tt = A.t.to_numpy()
    for m in (1, 5, 15, 30, 60): A[f"+{m}m"] = (preis_bei(K, tt + 60 * m) - A.ref) * A.d            # in Bewegungsrichtung
    A["Fluss"] = pd.qcut(A.fluss_mit, 3, labels=["Fluss schwach", "mittel", "Fluss stark mit"])
    Z = A.groupby("Fluss")[[f"+{m}m" for m in (1, 5, 15, 30, 60)]].mean().join(A.groupby("Fluss").size().rename("N"))
    return Z.round(2), A

if __name__ == "__main__":
    t0 = time.time(); K, E = laden(); print(f"Entwicklungsjahr: {K.ts.nunique()} Sitzungen, {len(K):,} 10-s-Kerzen, {len(E):,} Grossauftraege (Test-Jahr NICHT geladen)\n", flush=True)
    V = np.load(SCR + "auftragsgroessen.npy"); q = np.arange(201)
    print(f"AUFTRAGSGROESSEN (beide Jahre, nur Verteilung): 1 Lot {100 * V[1] / V.sum():.1f} % der Auftraege / {100 * V[1] / (q * V).sum():.1f} % des Volumens | "
          f"2-9: {100 * V[2:10].sum() / V.sum():.1f} % / {100 * (q[2:10] * V[2:10]).sum() / (q * V).sum():.1f} % | 10-19: {100 * V[10:20].sum() / V.sum():.2f} % / "
          f"{100 * (q[10:20] * V[10:20]).sum() / (q * V).sum():.1f} % | >= 20: {100 * V[20:].sum() / V.sum():.2f} % / {100 * (q[20:] * V[20:]).sum() / (q * V).sum():.1f} %\n")
    W = w_wann(K); print("W  WANN (30-Min-Fenster, ET):"); print(W.to_string()); W.to_csv("nacht/r591b_wann.csv")
    H, _ = h_wer(K); print("\nH  WER BEWEGT DEN KURS (RTH, 15-Min-Fenster, Netto-Aggression je Groessenklasse):"); print(H.to_string(index=False)); H.to_csv("nacht/r591b_wer.csv", index=False)
    Z, E2 = g_gross(K, E); print("\nG  GROSSAUFTRAEGE: mittlerer Kursweg IN Auftragsrichtung (Pkt; -5m/-1m = Bewegung DAVOR in Auftragsrichtung):"); print(Z.to_string()); Z.to_csv("nacht/r591b_gross.csv")
    A1, A2, A3, A4, L_ = l_level(K)
    print("\nL  LEVEL-AUSBRUECHE (RTH 09:45-15:30, erster Bruch; Kurs in Bruchrichtung ab 30 s nach dem Bruch, Pkt):"); print(A1.to_string())
    print("\n   ... nach Kaufdruck in Bruchrichtung waehrend der 30 s:"); print(A2.to_string())
    print("\n   ... nach Volumen beim Bruch (gegen die 30 Min davor):"); print(A4.to_string())
    print("\n   FEHLAUSBRUCH: Rueckeroberung binnen 2 Min -> Kurs GEGEN die Bruchrichtung ab Rueckeroberung (Pkt):"); print(A3.to_string()); L_.to_csv("nacht/r591b_level.csv", index=False)
    Z, A = a_absorption(K); print("\nA  10-s-Kerzen mit 3x Volumen und >= 70 % einseitiger Aggression: Kurs danach IN Flussrichtung (negativ = Umkehr), Pkt:"); print(Z.to_string())
    Z, X = x_erschoepfung(K); print("\nX  1-Min-Bewegung >= 4 Streuungen: Kurs danach in Bewegungsrichtung, nach Fluss in Bewegungsrichtung (Pkt):"); print(Z.to_string())
    print(f"\nKosten zum Vergleich: {KOST} Pkt je Runde. Laufzeit {time.time() - t0:.0f}s")
