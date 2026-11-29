# r742: Paket der besten Bots (beschreibend), Einstellungen wie in den EAs, Ergebnis in % vom Konto (ohne Zinseszins), 2021-01..2026-10:
#  Nasdaq V2 1 % je Trade (Tagessperre 1R) | Gold ALT+NEU mit Longs bis 02:00 (1 % je Teil -> 2 % an ALT+NEU-Tagen) |
#  BTC US-Vormittag beide Schwellen (Teil 1: 0,5 % bis Stop 0,5 ATR, Teil 2 gleiche Lots) | ETH Kapitulations-Kauf ohne Stop, 20 % Positionswert.
import sys, io, contextlib, warnings; warnings.filterwarnings("ignore"); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd
T0 = pd.Timestamp("2000-01-01"); VON, BIS = pd.Timestamp("2021-01-04"), pd.Timestamp("2026-10-31")
# --- Nasdaq V2 (r724 Variante V2)
m24 = {"__name__": "modul"}; s24 = open("nacht/r724_mnq_live.py").read()
with contextlib.redirect_stdout(io.StringIO()): exec(s24[:s24.index("J24 = (pd.Timestamp")], m24)
X = m24["variante"]("V2"); NAS = pd.Series(X.r.values * 1.0, index=T0 + pd.to_timedelta(X.tag.values, unit="D")).groupby(level=0).sum()
# --- Gold G2
gl = {"__name__": "modul"}; s = open("nacht/r724_gold_live.py").read()
with contextlib.redirect_stdout(io.StringIO()): exec(s[:s.index("B = BLOECKE")], gl)
z = []
for i in gl["I"]:
    sd = int(np.sign(gl["rr"][i])); ein = gl["MO"][gl["e"][i]]; stop = 0.5 * gl["atrv"][i]; st = ein - sd * stop
    aus, gest = gl["weg"](gl["e"][i], gl["x"][i], sd, st); g = sd * (aus - ein); k = 0.42
    if (not gest) and gl["wt"][i] <= 3 and gl["k2"][i] > gl["x"][i] and sd > 0:
        aus2, _ = gl["weg"](gl["x"][i], gl["k2"][i], sd, st); g = sd * (aus2 - ein); k += 0.00015 * gl["MO"][gl["x"][i]]
    risiko_pct = 2.0 if gl["q"][i] > 0.75 else 1.0
    z.append((T0 + pd.Timedelta(days=int(gl["T"].d.values[i] + gl["d0"])), (g - k) / stop * risiko_pct))
GOLD = pd.Series([v for _, v in z], index=[d for d, _ in z]).groupby(level=0).sum()
# --- BTC US-Vormittag beide Schwellen
g74 = {"__name__": "modul"}; exec(open("nacht/r674_btc_verbessern.py").read().rsplit('if __name__ == "__main__":', 1)[0], g74); g74["ZEITEN"] = [30600, 34200, 39600, 57600, 61200]
M = g74["markt"]("BTC"); T = M["T"]; a = T.a.values; atrv = T.ATRv.values; k0 = T.k30600.values; k1 = T.k39600.values; kx = T.k57600.values
lang = (M["tsr"](39600) - M["tsr"](30600)) / 82800.0; r = np.where((k0 > a) & (k1 > k0), M["MC"][np.maximum(k1 - 1, 0)] - M["MO"][np.maximum(k0, 0)], np.nan)
def teil(kk, st):
    ok = (k1 > a) & (kx > k1) & np.isfinite(atrv) & (T.wt.values < 5) & np.isfinite(r) & (np.abs(r) > kk * atrv * np.sqrt(lang)); i = np.flatnonzero(ok)
    d = np.sign(r[i]).astype(np.int64); preis = M["MO"][k1[i]]
    net = M["handel"](k1[i].astype(np.int64), kx[i].astype(np.int64), d, atrv[i] * st, M["MO"], M["MH"], M["ML"]) / preis - M["KOST"]
    f = 0.005 / (0.5 * atrv[i] / preis)                                                # Positionswert / Konto (Teil 1: 0,5 % Risiko bis 0,5 ATR)
    return pd.Series(100 * net * f, index=T0 + pd.to_timedelta(T.dabs.values[i], unit="D"))
BTC = teil(1.0, 0.5).add(teil(1.5, 0.0), fill_value=0).groupby(level=0).sum()
# --- ETH Kapitulations-Kauf ohne Stop (20 % Positionswert)
g30 = {"__name__": "modul"}; s30 = open("nacht/r730_btc_laenger.py").read()
with contextlib.redirect_stdout(io.StringIO()): exec(s30[:s30.index('print("FAMILIE A')], g30)
t, O, zz = g30["lade_B"]("ETH"); out = []; frei = -1
for i in np.flatnonzero(zz <= -4):
    if i + 1 >= len(t) or i + 1 <= frei or t[i + 1] != t[i] + 60: continue
    je = i + 1; jx = int(np.searchsorted(t, t[je] + 3600))
    if jx >= len(t) or abs(int(t[jx]) - int(t[je] + 3600)) > 300: continue
    out.append((pd.Timestamp(int(t[je]), unit="s").normalize(), 100 * 0.20 * ((O[jx] - O[je]) / O[je] - 0.0008))); frei = jx
ETH = pd.Series([v for _, v in out], index=[d for d, _ in out]).groupby(level=0).sum()
# --- Auswertung
tage = pd.date_range(VON, BIS); S = pd.DataFrame({"Nasdaq V2": NAS, "Gold": GOLD, "BTC Vormittag": BTC, "ETH Kapitulation": ETH}).reindex(tage).fillna(0.0)
def kz(x):
    hand = x[x != 0]; eq = x.cumsum(); dd = (eq.cummax() - eq).max(); mon = x.groupby(x.index.to_period("M")).sum(); jahr = x.groupby(x.index.year).sum()
    werkt = x[x.index.weekday < 7]; sh = x.mean() / x.std() * np.sqrt(365) if x.std() > 0 else np.nan
    return dict(PF=hand[hand > 0].sum() / -hand[hand < 0].sum(), Jahr=jahr.mean() if len(jahr) else np.nan, Rueckgang=dd, Tag_min=x.min(), Monat_min=mon.min(),
                Monate_plus=100 * (mon > 0).mean(), Sharpe=sh, Jahre=jahr.round(1).to_dict())
pd.set_option("display.width", 230)
print(f"Zeitraum {VON.date()}..{BIS.date()}, Angaben in % vom Konto (ohne Zinseszins)\n")
zeilen = []
for nm, x in list(S.items()) + [("Nasdaq + Gold", S["Nasdaq V2"] + S["Gold"]), ("alle 4 zusammen", S.sum(axis=1))]:
    k = kz(x); zeilen.append(dict(Bot=nm, PF=round(k["PF"], 2), Prozent_je_Jahr=round(k["Jahr"], 1), groesster_Rueckgang=round(k["Rueckgang"], 1), schlechtester_Tag=round(k["Tag_min"], 1),
                                  schlechtester_Monat=round(k["Monat_min"], 1), Monate_im_Plus=round(k["Monate_plus"]), Sharpe=round(k["Sharpe"], 2)))
    print(f"{nm:18s} Jahre: " + " | ".join(f"{y}: {v:+.1f} %" for y, v in k["Jahre"].items()))
print(); print(pd.DataFrame(zeilen).to_string(index=False))
print("\nKorrelation der Tagesergebnisse:"); print(S.corr().round(2).to_string())
# Zinseszins-Bild: Konto, das jeden Tag mit den Prozentwerten waechst
for nm, x in (("Nasdaq + Gold", S["Nasdaq V2"] + S["Gold"]), ("alle 4 zusammen", S.sum(axis=1))):
    eq = (1 + x / 100).cumprod(); dd = (1 - eq / eq.cummax()).max()
    print(f"Mit Zinseszins {nm}: Konto x{eq.iloc[-1]:.1f} in {(BIS - VON).days / 365.25:.1f} Jahren, groesster Rueckgang {100*dd:.0f} %")
S.to_csv("nacht/r742_tage.csv")
