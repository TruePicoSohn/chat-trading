# r712b: Gewinner aus r712 (Trend 60 + Carry C1-C2; Carry C1-C2 long/flat) in MCL-Dollar (1 Kontrakt = 100 Barrel), Trades, Jahre,
# Korrelation zu MNQ V2 + Gold (Tagesreihen aus r707) im Ueberlappungszeitraum 2021-01..2024-04.
import sys, warnings; warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
src = open("nacht/r712_oel_tag.py").read().split('\nif __name__ == "__main__":')[0]; exec(src)
F = lade_futures(); C = lade_cot(); pnl, roll = tagesergebnis(F); datum = pd.DatetimeIndex(F.datum)
preis = np.nancumsum(np.nan_to_num(pnl)); V = signale(F, C, preis)
pd.set_option("display.width", 220)
for key in (("F3 Trend+Carry", "Trend 60 + Carry C1-C2"), ("F2 Carry", "Carry C1-C2 long/flat"), ("F1 Trend", "Trend 60 Tage long/short")):
    pos = V[key]; p = np.r_[0.0, pos[:-1]]; wechsel = np.abs(np.diff(np.r_[0.0, pos]))
    usd = (p * np.nan_to_num(pnl) - 0.5 * KOST * wechsel - KOST * np.abs(p) * roll) * 100          # 1 MCL
    s = pd.Series(usd, index=datum)
    # Trades = zusammenhaengende Phasen gleicher Position
    tr = []; cur = 0; acc = 0.0; tage = 0
    for t in range(len(pos)):
        if p[t] != 0: acc += usd[t]; tage += 1
        if pos[t] != cur:
            if cur != 0: tr.append((acc, tage))
            cur = pos[t]; acc = 0.0; tage = 0
    tr = np.array(tr)
    print(f"\n=== {key[1]} (1 MCL) ===")
    for nm, (a, b) in (("Entwicklung", DEV), ("Test", TEST)):
        x = s[a:b]; tt = tr  # Trades gesamt (Info)
        eq = x.cumsum(); dd = (eq.cummax() - eq).max(); jahre = x.groupby(x.index.year).sum()
        print(f"  {nm} {a[:4]}-{b[:4]}: {x.sum():>9,.0f} $ gesamt, {x.sum() / (len(x) / 252):>7,.0f} $/Jahr, groesster Rueckgang {dd:,.0f} $, Jahre plus {(jahre > 0).sum()}/{len(jahre)}, "
              f"schlechtestes Jahr {jahre.min():,.0f} $")
    pos_, neg_ = tr[tr[:, 0] > 0, 0].sum(), -tr[tr[:, 0] < 0, 0].sum()
    print(f"  Trades 1985-2024: {len(tr)} ({len(tr) / 39:.1f}/Jahr), Treffer {100 * (tr[:, 0] > 0).mean():.0f} %, PF {pos_ / neg_:.2f}, Haltedauer Median {np.median(tr[:, 1]):.0f} Tage")
    j = s["2006":"2024"].groupby(s["2006":"2024"].index.year).sum().round(0).astype(int); print("  Test je Jahr ($):", j.to_dict())
    if key[0] == "F3 Trend+Carry":
        best = s
# Korrelation zu MNQ V2 + Gold (r707-Bausteine), Tagesbasis 2021-01..2024-04
sys.argv = ["x"]; m = {"__name__": "modul"}; exec(open("nacht/r707_portfolio.py").read().split('\nif __name__ == "__main__":')[0], m)
mnq = m["mnq_v2"](); gold = m["gold"]()
tg = pd.bdate_range("2021-01-04", "2024-04-05")
def tagesreihe(Z): z = Z.groupby("datum").usd.sum(); return z.reindex(tg).fillna(0.0)
D = pd.DataFrame({"Oel T60+Carry": best.reindex(tg).fillna(0.0), "MNQ V2": tagesreihe(mnq), "Gold": tagesreihe(gold)})
print("\nKorrelation Tagesergebnisse 2021-01..2024-04:"); print(D.corr().round(2).to_string())
print("Korrelation Monatsergebnisse:"); print(D.groupby(D.index.to_period("M")).sum().corr().round(2).to_string())
