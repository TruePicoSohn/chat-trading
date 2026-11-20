"""
Konfiguration BTC-Bot (Vantage MT5, Symbol BTCUSD) — Forschung 20.11.2026, Runden r553-r559.

WICHTIG: Für DEMO-KONTEN gebaut. ALLOW_REAL_ACCOUNT = False -> der Bot startet nicht auf Echtgeld.
Erst wochenlang im Demo laufen lassen und prüfen: Spread um 21:00-23:00 UTC und am Sonntagabend, Swap/Funding, Mindest-Lot.
"""

# --- Sicherheit ---
ALLOW_REAL_ACCOUNT = False
MAGIC_NUMBER = 500501

# --- Login (leer lassen, wenn MT5 schon eingeloggt ist) ---
MT5_LOGIN = None
MT5_PASSWORD = None
MT5_SERVER = None

# --- Markt ---
SYMBOL = "BTCUSD"          # bei Vantage evtl. "BTCUSD." oder "BTCUSD+" -> im Marktbeobachtungsfenster nachsehen

# --- Bausteine (Anteil des Kontos; 1.0 = Positionswert = Kontostand) ---
T_AKTIV = True             # Tages-Trend nur Long (Ensemble, Vola-Ziel) - Kern
W_AKTIV = True             # CME-Wochenende mitgehen (So 18:00 NY)
U_AKTIV = True             # Long 21-23 UTC - NUR bei sehr niedrigen Kosten (< ~4 Bp Rundturn). Im Demo Spread um 21:00 UTC prüfen!
W_GEWICHT = 1.0
U_GEWICHT = 1.0
W_ZIEL_R = 2.0
W_MAX_TAGE = 5

# --- Risiko ---
GESAMT_HEBEL_MAX = 3.0     # Summe aller Positionswerte höchstens N x Konto (Backtest bis 4x; EU-Privatkunden: Krypto oft max. 2:1!)
T_NACHJUSTIEREN_AB = 0.15  # Trend-Position erst anpassen, wenn Ziel und Ist um > 15 % des Kontos abweichen (spart Kosten)
MINDESTLOT_ERLAUBT = True  # Ziel kleiner als Mindest-Lot (0,01 BTC): trotzdem Mindest-Lot nehmen, wenn Ziel >= 50 % davon
TAGES_VERLUST_STOPP = 0.15 # fällt das Konto an einem UTC-Tag um > 15 %: alles schließen, bis Folgetag nichts Neues

# --- Technik ---
SERVER_UTC_OFFSET_STUNDEN = None   # None = automatisch aus dem letzten Tick (Vantage: Winter +2, Sommer +3). Fest eintragen, falls die Erkennung scheitert.
H1_HISTORIE = 24 * 400     # Stundenkerzen für die Tagesberechnung (>= 130 Tage nötig)
POLL_SECONDS = 20
LOG_FILE = "btc_bot.log"
STATE_FILE = "btc_bot_state.json"
JOURNAL_FILE = "btc_trades.csv"
HEARTBEAT_MINUTES = 30
