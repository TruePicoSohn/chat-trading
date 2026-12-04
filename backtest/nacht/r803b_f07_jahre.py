# r803b (beschreibend, nach r803): F07 "B entfaellt, wenn Globex-Nacht das Level schon geholt hat" - je Jahr, Ausreisser-Tag, B-Teilmengen.
exec(open("nacht/r803_ict_kern.py").read().rsplit('if __name__ == "__main__":', 1)[0].replace("@numba.njit(cache=True)", "@numba.njit"))
for per, pf_, skal, (j0, j1) in (("pruefen", "daten/mnq_1m_db.parquet", False, (2019, 2026)), ("lernen", "daten/nq_1m_db.parquet", True, (2010, 2018))):
    D = lade(pf_); m_ = D["JAHR"] <= j1; D = vorbereiten({k: v[m_] for k, v in D.items()})
    jt = pd.Series(D["JAHR"], index=D["TAG"]).groupby(level=0).first()
    kal = np.array(sorted(int(t) for t in np.unique(D["TAG"][D["MI"] == 600]) if j0 <= jt.get(t, 0) <= j1))
    T = kand(D, BASIS, skal); T = T[T.tag.isin(kal)].reset_index(drop=True); c, _, _ = bedingungen(T)
    yb, _ = tagesreihe(T, kal); yf, _ = tagesreihe(T, kal, maske=np.asarray(c["F07"], bool))
    w = yb.idxmin(); p(f"\n{per}: schlechtester Basistag {pd.Timestamp('2000-01-01') + pd.Timedelta(days=int(w)):%Y-%m-%d} {yb[w]:+,.0f} $ | ohne ihn: Basis Sharpe {sh(yb.drop(w)):.2f}, F07 {sh(yf.drop(w)):.2f}")
    J = pd.Series(jt.reindex(kal).to_numpy(), index=kal)
    for y in range(j0, j1 + 1):
        s = J == y
        if s.sum() > 50: p(f"  {y}: Basis {yb[s].sum():+7,.0f} $ (Sh {sh(yb[s]):5.2f}) | F07 {yf[s].sum():+7,.0f} $ (Sh {sh(yf[s]):5.2f})")
    B = T[T.bot == "B"]; weg = ~np.asarray(c["F07"], bool)[T.bot == "B"]
    for nm, X in (("B, Level nachts schon geholt (F07 streicht)", B[weg]), ("B, Level nachts nicht geholt", B[~weg])):
        v = X.usd1.to_numpy() * 3; p(f"  {nm}: {len(X)} Kandidaten, Schnitt {v.mean():+.1f} $, PF {v[v>0].sum()/-v[v<0].sum():.2f}, Treffer {np.mean(v>0):.0%}")
open("nacht/r803b_log.txt", "w").write("\n".join(LOG) + "\n")
