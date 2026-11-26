# r614: MNQ-Minutenkerzen (Databento, rueckgerechnet, 2021-heute) als MT5-Import-Datei fuer ein EIGENES SYMBOL (Strategietester mit Demo-Konto).
# Format = MT5-Balkenexport (Tab, <DATE> <TIME> <OPEN> <HIGH> <LOW> <CLOSE> <TICKVOL> <VOL> <SPREAD>). Zeiten = New York + 7 Std. (= "Broker GMT+2/+3 mit
# US-Sommerzeit") -> der EA laeuft mit Zeit-Modus 1 (Standard) ohne Aenderung. Nur 09:00-16:15 NY (EA braucht 09:29 und 09:30-16:00), Mo-Fr.
import zipfile, numpy as np, pandas as pd
SP = "/tmp/claude-0/-home-user-chat-trading/753563d0-4c33-5f8a-8539-feba54a2882c/scratchpad/"; TZ = "America/New_York"
K = pd.read_parquet("daten/mnq_1m_db.parquet", columns=["t", "v", "o_adj", "h_adj", "l_adj", "c_adj"]).sort_values("t")
ny = pd.to_datetime(K.t, unit="s", utc=True).dt.tz_convert(TZ); mi = ny.dt.hour * 60 + ny.dt.minute
m = (ny >= pd.Timestamp("2021-01-01", tz=TZ)) & (mi >= 540) & (mi < 975) & (ny.dt.weekday < 5); K = K[m]; ny = ny[m]
srv = ny.dt.tz_localize(None) + pd.Timedelta(hours=7)
assert (np.abs(np.round(K.o_adj * 4) - K.o_adj * 4) < 1e-6).all(), "Kurse nicht auf 0,25-Raster"
D = pd.DataFrame({"<DATE>": srv.dt.strftime("%Y.%m.%d"), "<TIME>": srv.dt.strftime("%H:%M:%S"), "<OPEN>": K.o_adj.map("{:.2f}".format), "<HIGH>": K.h_adj.map("{:.2f}".format),
                  "<LOW>": K.l_adj.map("{:.2f}".format), "<CLOSE>": K.c_adj.map("{:.2f}".format), "<TICKVOL>": K.v.astype(int), "<VOL>": K.v.astype(int), "<SPREAD>": 0})
D.to_csv(SP + "MNQ_DB_M1.csv", sep="\t", index=False)
with zipfile.ZipFile(SP + "MNQ_DB_M1_2021-2026.zip", "w", zipfile.ZIP_DEFLATED) as z: z.write(SP + "MNQ_DB_M1.csv", "MNQ_DB_M1.csv")
print(len(D), "Kerzen,", D["<DATE>"].iloc[0], "bis", D["<DATE>"].iloc[-1]); print(D.head(3).to_string(index=False))
