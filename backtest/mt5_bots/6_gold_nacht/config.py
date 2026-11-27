"""
GOLD-NACHT-BOT (GNF) fuer MetaTrader 5 - Konfiguration.

Regel (Backtest r649-r663, Gold-Ticks 2009-2026, Zeiten korrigiert): Laeuft Gold ueber Nacht (20:00 -> 08:20 New York)
mehr als 0,75 x ATR20, um 08:20 NY in diese Richtung einsteigen, Stop 0,5 x ATR20, Ausstieg 16:25 NY.
Alle Werte hier sind die getesteten - nur Symbol, Lots/Risiko und Serverzeit an den Broker anpassen.
"""

# ----------------------------------------------------------------------
# MT5-Zugang (0 = mit dem BEREITS LAUFENDEN, eingeloggten Terminal verbinden - empfohlen)
# ----------------------------------------------------------------------
MT5_LOGIN = 0
MT5_PASSWORD = ""
MT5_SERVER = ""

# Sicherheitsschalter: solange False, startet der Bot NICHT auf einem Echtgeldkonto.
ALLOW_REAL_ACCOUNT = False

# ----------------------------------------------------------------------
# Symbol und Serverzeit
# ----------------------------------------------------------------------
SYMBOL = "XAUUSD"          # brokerabhaengig, z. B. "XAUUSD", "GOLD", "XAUUSD.a", "XAUUSDm"

# MT5-Serverzeit minus New-York-Zeit in Stunden. Bei den meisten Brokern (Serverzeit GMT+2 im
# Winter / GMT+3 im Sommer, z. B. Vantage, IC Markets, Pepperstone) sind das IMMER 7 Stunden.
# Der Bot prueft das beim Start und warnt, wenn es nicht passt (dann hier eintragen).
SERVER_MINUS_NY_H = 7

# ----------------------------------------------------------------------
# Positionsgroesse
# ----------------------------------------------------------------------
# "fest"   = immer LOTS_FEST Lots (XAUUSD: 1 Lot = 100 oz, 0,10 Lot = 10 oz = 1 MGC)
# "risiko" = Lots so, dass der Stop RISIKO_PROZENT des Kontos kostet (Broker rechnet mit order_calc_profit)
LOT_MODUS = "fest"
LOTS_FEST = 0.10
RISIKO_PROZENT = 1.0       # nur bei LOT_MODUS = "risiko"

# Empfehlung aus der Monte-Carlo-Rechnung r663 (Schwelle 0,75, CFD-Kosten, 12 Monate, 95-%-Rueckgang <= 10 % / 20 % des Kontos):
#   Konto 10.000: 0,04 / 0,08 Lot   25.000: 0,10 / 0,20   50.000: 0,20 / 0,40   100.000: 0,40 / 0,80
#   Risiko 1 % je Trade: Median +2,9 %/Jahr, 95-%-Rueckgang ~5 %; Risiko 2 %: +5,7 %/Jahr, ~10 %.

# ----------------------------------------------------------------------
# Regel (getestet - nur aendern, wenn du weisst warum)
# ----------------------------------------------------------------------
SCHWELLE_ATR = 0.75        # Nachtbewegung muss groesser sein als SCHWELLE_ATR x ATR20 (27.11.2026: 0,75 statt 0,5, r662/r663)
STOP_ATR = 0.5             # Stop-Abstand = STOP_ATR x ATR20 vom Einstiegskurs
ATR_TAGE = 20              # Wilder-ATR ueber die Gold-Handelstage 18:00-16:55 NY
MIN_TAGE = 20              # so viele fertige Handelstage muss der Bot sehen, bevor er handelt
NACHT_BEGINN = "20:00"     # NY-Zeit am Vorabend
EINSTIEG = "08:20"         # NY-Zeit
AUSSTIEG = "16:25"         # NY-Zeit, spaetestens hier wird geschlossen (nie ueber Nacht)
TAG_ENDE = "16:55"         # Ende des Handelstags fuer die ATR
EINSTIEG_FENSTER_MIN = 5   # laeuft der Bot erst nach 08:20, darf er noch bis 08:25 einsteigen, danach nicht mehr
MAX_SPREAD = 1.50          # Kursabstand Bid/Ask ($/oz) - groesser -> heute kein Trade (Backtest-Median 2026: 0,62)

# US-Feiertage und Halbtage (Globex schliesst frueh): kein Trade. Jedes Jahr ergaenzen!
FEIERTAGE = ["2026-11-26", "2026-11-27", "2026-12-24", "2026-12-25", "2027-01-01", "2027-01-18", "2027-02-15",
             "2027-03-26", "2027-05-31", "2027-06-18", "2027-07-05", "2027-09-06", "2027-11-25", "2027-11-26", "2027-12-24"]

# ----------------------------------------------------------------------
# Laufverhalten
# ----------------------------------------------------------------------
MAGIC_NUMBER = 100006      # Kennung: der Bot verwaltet nur Positionen mit dieser Nummer (nicht doppelt vergeben!)
POLL_SECONDS = 5           # Pruefabstand in Sekunden (Einstieg soll kurz nach 08:20:00 passieren)
BARS_M5 = 40000            # M5-Kerzen fuer die ATR (~145 Handelstage); MT5: "Max. Balken im Chart" >= 50000
BARS_M1 = 1500             # M1-Kerzen fuer die Nachtbewegung (~25 Stunden)
HEARTBEAT_MINUTES = 60
LOG_FILE = "bot.log"
STATE_FILE = "bot_state.json"
JOURNAL_FILE = "trades.csv"

# ----------------------------------------------------------------------
# Plausibilitaet
# ----------------------------------------------------------------------
if LOT_MODUS not in ("fest", "risiko"):
    raise ValueError(f"LOT_MODUS muss 'fest' oder 'risiko' sein, nicht {LOT_MODUS!r}")
if LOT_MODUS == "fest" and not 0 < LOTS_FEST <= 50:
    raise ValueError(f"LOTS_FEST ({LOTS_FEST}) unplausibel")
if LOT_MODUS == "risiko" and not 0 < RISIKO_PROZENT <= 5:
    raise ValueError(f"RISIKO_PROZENT ({RISIKO_PROZENT}) unplausibel - getestet wurden 0,5 bis 2")
if not (0 < SCHWELLE_ATR < 5 and 0 < STOP_ATR < 5 and ATR_TAGE >= 2 and MIN_TAGE >= 2):
    raise ValueError("SCHWELLE_ATR / STOP_ATR / ATR_TAGE / MIN_TAGE unplausibel")
if BARS_M5 < (MIN_TAGE + 5) * 280:
    raise ValueError(f"BARS_M5 ({BARS_M5}) zu klein fuer {MIN_TAGE} Handelstage")
