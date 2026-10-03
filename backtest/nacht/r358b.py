# Runde 358b (Basis r358): Plan + NFP mit Ziel 20 + Wiedereinstieg. Runde 358: SCHNELLSTE AUSZAHLUNG + PLUS AM STUECK (Lucid 50K Flex, 5 Jahre MNQ). Kandidaten: Plan, Plan+NFP, Ziel 20 + Wiedereinstieg, Mischung Eval Ziel20 / Funded Plan.
# Je Start-Tag 10/2021-12/2025: Handels- und Kalendertage bis Eval bestanden und bis 1. Auszahlung, Auszahlungen ohne Platzen in Folge, Netto. Dazu Plus-Tage-Serien (metriken).
import sys; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
exec(open("nacht/r347b.py").read().split("\nrows = [bewerte(")[0])
from metriken import kennzahlen
src341 = open("nacht/r341.py").read(); exec("#" + src341.split("# ---- neue Bausteine")[1].split("namen = list(ROWS)")[0])   # NFP/F/BR-Zeilen
def lucid_zeit(pe, te, pf_, tf_):
    out = []
    for s in range(N - 20):
        if TAGE_[s] > "2025-12-31": break
        n_ = s; geb = 0.0
        while True:
            geb += 150; bal = peak = 0.0; tg = 0; mx = 0.0; ok = False
            while n_ < N:
                if bal + te[n_] <= peak - 2000: n_ += 1; break
                bal += pe[n_]; peak = max(peak, bal); n_ += 1
                if pe[n_ - 1] != 0: tg += 1; mx = max(mx, pe[n_ - 1])
                if bal >= 3000 and tg >= 2 and mx <= 0.5 * bal: ok = True; break
            if ok or n_ >= N: break
        if not ok: out.append((np.nan, np.nan, np.nan, 0, -geb, geb / 150)); continue
        ev = n_; bal = peak = 0.0; gt = 0; zyk = 0.0; aus = []
        while n_ < N and len(aus) < 5:
            if bal + tf_[n_] <= min(peak - 2000, 100.0): n_ += 1; break
            bal += pf_[n_]; zyk += pf_[n_]; peak = max(peak, bal); gt += pf_[n_] >= 150; n_ += 1
            if gt >= 5 and zyk > 0 and 0.5 * bal >= 500: b_ = min(0.5 * bal, 2000.0); aus.append((n_ - 1, 0.9 * b_)); bal -= b_; gt = 0; zyk = 0.0
        a1 = aus[0][0] if aus else np.nan
        out.append((ev - s, (a1 - s) if aus else np.nan, (DT[a1] - DT[s]) / np.timedelta64(1, "D") if aus else np.nan, len(aus), sum(b for _, b in aus) - geb, geb / 150))
    o = np.array(out, float)
    return dict(Eval_bestanden=f"{np.mean(~np.isnan(o[:, 0])):.0%}", Eval_Versuche=round(o[:, 5].mean(), 2), Handelstage_bis_Eval=np.nanmedian(o[:, 0]),
                erste_Ausz=f"{np.mean(~np.isnan(o[:, 1])):.0%}", Handelstage_bis_1_Ausz=np.nanmedian(o[:, 1]), Kalendertage_bis_1_Ausz=np.nanmedian(o[:, 2]),
                schnellste_25pct_Tage=np.nanpercentile(o[:, 2], 25), alle_5_Ausz=f"{np.mean(o[:, 3] >= 5):.0%}", mind_3_Ausz=f"{np.mean(o[:, 3] >= 3):.0%}", Ausz_Mittel=round(o[:, 3].mean(), 2),
                Netto_Median=round(np.median(o[:, 4])), Netto_25=round(np.percentile(o[:, 4], 25)))
ALT = ["L", "P", "C", "B", "W", "N3", "I"]
def plan(mit_nfp=False, funded=False, ziel=False):
    rr = []
    for k in ALT + (["NFP"] if mit_nfp else []):
        src_ = ROWS_F[k] if (funded and k in ROWS_F) else ROWS[k]
        if ziel and k != "NFP":
            q = 1 if (funded and k in ("L", "P")) else QS[k]
            for r in src_: rr += nachspiel(r, q, 20, 999)
        else: rr += src_
    return rr
VAR = {"Plan + NFP (Referenz)": (plan(True), plan(True, True)),
       "Plan + NFP mit Ziel 20 + Wiedereinstieg": (plan(True, ziel=True), plan(True, True, ziel=True)),
       "Mischung: Eval Ziel20+NFP / Funded Plan+NFP": (plan(True, ziel=True), plan(True, True)),
       "Mischung: Eval Plan+NFP / Funded Ziel20+NFP": (plan(True), plan(True, True, ziel=True))}
rows = []
for nm, (re, rf) in VAR.items():
    pe, te, n = konto2(re); pf2, tf2, _ = konto2(rf)
    acc = [r for r in re]; z = dict(Variante=nm); z.update(lucid_zeit(pe, te, pf2, tf2))
    kz = kennzahlen(pe[pe != 0], np.array(TAGE_)[pe != 0], TAGE_)        # Tages-Kennzahlen (Eval-Groesse)
    z.update(PnL_je_Tag=round(pe.mean()), max_Plus_Tage_Serie=kz["max_Plus_Tage_Serie"], max_Einkommen_Serie=kz["max_Einkommen_Serie"], max_Minus_Tage_Serie=kz["max_Minus_Tage_Serie"],
             Plus_Tage_Anteil=f"{(pe > 0).sum() / max((pe != 0).sum(), 1):.0%}")
    rows.append(z); print(z, flush=True)
R = pd.DataFrame(rows); R.to_csv("nacht/r358b_nfp_ziel20.csv", index=False); pd.set_option("display.width", 400); print(R.to_string(index=False))
