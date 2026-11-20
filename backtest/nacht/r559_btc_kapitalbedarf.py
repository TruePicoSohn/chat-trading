# r559: Was braucht man fuer 2.000 / 3.000 EUR Auszahlung im Monat? (BTC-Bot aus r556, Monatsrenditen 2019-01..2026-10)
#  Annahmen: Backtest wie gerechnet und "realistisch" = Monatsrenditen halbiert (Erfahrungswert: Live ~ halbe Rueckrechnung)
import sys; sys.path.insert(0, "nacht")
exec(open("nacht/r556_btc_bot.py").read().split("# ---- 500-EUR-Konto")[0].replace("print(pd.DataFrame(zeilen).to_string(index=False))", "").replace('print(f"Korrelation', 'pass #'))
for (name, k) in [("BOT = T + W + U", "V3"), ("BOT ohne U (T + W)", "BT12")]:
    r = erg[(name, k)]; mo = (1 + r).groupby(r.index.to_period("M")).prod() - 1
    for fak, txt in [(1.0, "Backtest"), (0.5, "realistisch (halbiert)")]:
        m = mo * fak; mittel = m.mean()
        print(f"\n{name} [{k}] {txt}: Monatsrendite Mittel {100*mittel:.1f} %, Median {100*m.median():.1f} %, Monate im Plus {100*(m>0).mean():.0f} %, schlechtester {100*m.min():.1f} %")
        for ziel in (2000, 3000):
            kap = ziel / mittel
            print(f"   fuer {ziel} EUR/Monat im MITTEL: Kapital ~{kap:,.0f} EUR | schlechtester Monat dann {kap*m.min():+,.0f} EUR | Monate >= {ziel} EUR: {100*(kap*m >= ziel).mean():.0f} %")
        # 500 EUR ansparen: Zinseszins mit Hebel 1, wann wird Kapital fuer 2.000 EUR/Monat erreicht?
        eq = 500.0; jahre = 0
        ziel_kap = 2000 / mittel; jahresrendite = (1 + m).prod() ** (12 / len(m)) - 1
        n = np.log(ziel_kap / 500) / np.log(1 + jahresrendite) if jahresrendite > 0 else np.inf
        print(f"   ab 500 EUR ohne Entnahme bei {100*jahresrendite:.0f} %/Jahr: ~{n:.1f} Jahre bis {ziel_kap:,.0f} EUR (wenn die Zukunft so laeuft)")
    # letzte 12 Monate in EUR bei 10.000 EUR Kapital
    l12 = mo[-12:]; print(f"   letzte 12 Monate bei 10.000 EUR Kapital (Backtest): " + " ".join(f"{p.strftime('%y-%m')}:{10000*v:+.0f}" for p, v in l12.items()))
