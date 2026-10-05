# Runde 426 (Nutzer: "nicht die gleichen Familien - etwas komplett Neues durch Lernen vom Chart"): CHART-LERNER. Keine vorgegebenen Regeln:
#   ein Modell sieht die FORM der letzten 30 Minuten (30 Kerzen-Renditen in ATR-Einheiten, Kerzenkoerper/Dochte der letzten 10), Orderflow-Delta der letzten 10,
#   Volumen-Verhaeltnis, Uhrzeit, und lernt selbst, nach welchen Formen der Kurs in den naechsten H Minuten steigt/faellt.
#   Walk-Forward: Training nur auf allen Vormonaten, Vorhersage fuer den naechsten Monat. Handel nur bei hoher Sicherheit (oberste q %), Einstieg naechste Kerze +1 Tick,
#   Ausstieg nach H Minuten oder Stop/Ziel (1 ATR / 1,5 ATR), Lucid-Kosten. Ziel PF >= 4.
import sys; _s = open("nacht/r425_ideen_generator.py").read(); exec(_s[:_s.index("def main():")])
def main():
    B = balken(); O, H, L, C, V, DL, tod, tag = (B[k] for k in ("O", "H", "L", "C", "V", "DL", "tod", "tag")); tag = tag.astype(np.int64); n = len(O)
    tr_ = np.maximum(H - L, np.maximum(abs(H - np.r_[C[0], C[:-1]]), abs(L - np.r_[C[0], C[:-1]]))); atr = np.nan_to_num(rolling_tag(tr_, 14, "mean", tag)); a = np.where(atr > 0, atr, np.nan)
    ret = np.r_[0.0, np.diff(C)] / a; koerper = (C - O) / a; ob = (H - np.maximum(O, C)) / a; ub = (np.minimum(O, C) - L) / a; dl = DL / np.maximum(V, 1)
    vrel = V / np.maximum(rolling_tag(V, 60, "mean", tag), 1)
    F = {}
    for k in range(30): F[f"r{k}"] = np.r_[np.full(k, np.nan), ret[:n - k]]
    for k in range(10):
        for nm, x in (("k", koerper), ("o", ob), ("u", ub), ("d", dl)): F[f"{nm}{k}"] = np.r_[np.full(k, np.nan), x[:n - k]]
    F["vrel"] = vrel; F["tod"] = tod; F["atr"] = atr
    X = pd.DataFrame(F); tg_alt = np.r_[np.full(30, -1), tag[:-30]]; gueltig = (tg_alt == tag) & X.notna().all(axis=1).to_numpy() & (atr > 0)
    mon = np.array([str(pd.Timestamp("2026-01-02") + pd.Timedelta(days=int(d)))[:7] for d in tag])     # grob: Tag-Index -> Monat
    tage_idx = np.unique(tag); tmon = {d: m for d, m in zip(tag, mon)}
    um = sorted(set(mon)); print(f"Kerzen {n}, gueltig {gueltig.sum()}, Monate {um}", flush=True)
    rows = []
    for Hz in (5, 15, 30):
        fwd = np.r_[C[Hz:], np.full(Hz, np.nan)] - C; same = np.r_[tag[Hz:], np.full(Hz, -1)] == tag
        y = np.where(fwd > 0, 1, 0); ok = gueltig & same & ~np.isnan(fwd)
        prob = np.full(n, np.nan)
        for i in range(3, len(um)):
            trm = ok & np.isin(mon, um[:i]); tem = (mon == um[i]) & gueltig
            idx = np.flatnonzero(trm); idx = idx[:: max(1, len(idx) // 150000)]
            m = HistGradientBoostingClassifier(max_depth=4, learning_rate=0.05, max_iter=300, min_samples_leaf=200, random_state=0).fit(X.values[idx], y[idx])
            prob[tem] = m.predict_proba(X.values[tem])[:, 1]
            ptr = m.predict_proba(X.values[idx])[:, 1]
            for q in (1, 2, 5, 10):
                hi = np.quantile(ptr, 1 - q / 100); lo = np.quantile(ptr, q / 100)
                s = np.zeros(n, np.int64); s[tem & (prob >= hi)] = 1; s[tem & (prob <= lo)] = -1
                r, t = sim(O, H, L, C, tag, s, atr * 1.0, atr * 1.5, Hz); v = r * 2 - 1.0
                rows.append(dict(Horizont=Hz, Monat=um[i], Sicherheit=f"oberste {q} %", Trades=len(v), Summe=v.sum(), Gew=v[v > 0].sum(), Verl=-v[v <= 0].sum(), Tage=len(np.unique(tag[tem]))))
        print(f"Horizont {Hz} fertig", flush=True)
    R = pd.DataFrame(rows); G = R.groupby(["Horizont", "Sicherheit"]).agg(Trades=("Trades", "sum"), Summe=("Summe", "sum"), Gew=("Gew", "sum"), Verl=("Verl", "sum"), Tage=("Tage", "sum")).reset_index()
    G["Trades_Tag"] = (G.Trades / G.Tage).round(1); G["PF"] = (G.Gew / G.Verl.clip(lower=1e-9)).round(2); G["PnL_Tag"] = (G.Summe / G.Tage).round(1)
    pd.set_option("display.width", 200); print("\nWALK-FORWARD Chart-Lerner (nur ungesehene Monate Apr-Sep):"); print(G[["Horizont", "Sicherheit", "Trades_Tag", "PF", "PnL_Tag"]].to_string(index=False))
    print("\nje Monat (Horizont 15, oberste 2 %):"); q = R[(R.Horizont == 15) & (R.Sicherheit == "oberste 2 %")]; print(q.assign(PF=(q.Gew / q.Verl.clip(lower=1e-9)).round(2))[["Monat", "Trades", "PF", "Summe"]].to_string(index=False))
    G.to_csv("nacht/r426_chart_lerner.csv", index=False)
main()
