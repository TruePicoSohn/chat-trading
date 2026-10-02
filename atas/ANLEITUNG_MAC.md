# MNQ Plan-Bot in ATAS X auf dem Mac – Einrichtung

## 1. .NET SDK installieren (einmalig)
- https://dotnet.microsoft.com/download → **.NET 8 SDK, macOS** (Apple-Chip: Arm64) herunterladen und installieren.
- Prüfen im Terminal: `dotnet --version`
- Welche Version ATAS X braucht: `cat "/Applications/ATAS X.app/Contents/MonoBundle/OFT.PlatformX.runtimeconfig.json"` → steht dort `net10.0`, dann .NET 10 SDK installieren und in `MnqPlanBot.csproj` `net8.0` durch `net10.0` ersetzen.

## 2. Bot bauen
```bash
cd ~/Downloads/MnqPlanBot        # Ordner mit MnqPlanBot.cs und MnqPlanBot.csproj
dotnet build -c Release
```
Ergebnis: `bin/Release/net8.0/MnqPlanBot.dll`

## 3. In ATAS X laden
- Strategie: `MnqPlanBot.dll` nach `~/Library/Application Support/ATAS/Strategies` kopieren (Ordner anlegen, falls er fehlt).
- Anzeige (nur Box/Signal): `MnqSitzungsplanP.cs` genauso bauen und über **Indikatoren → „Add custom indicator“** laden oder nach `~/Library/Application Support/ATAS/Indicators` kopieren.
- Finder: im Menü „Gehe zu → Gehe zum Ordner…“ und den Pfad einfügen.

## 4. Starten
1. Chart **MNQ, 1 Minute**, alle Sitzungen.
2. Strategien-Fenster → „MNQ Plan-Bot (P + W)“ → **SIM-/Demo-Konto** wählen.
3. Prüfen: Box 15:15–15:30 deutscher Zeit stimmt (sonst „Kerzenzeit ist UTC“ umschalten).
4. Zuerst mit **„Handel aktiv“ = aus** laufen lassen → Signale im Log mit TradingView vergleichen.
5. Dann im SIM-Konto „Handel aktiv“ einschalten. Echtes Konto erst nach 2–3 Wochen ohne Abweichung.

**Nicht gleichzeitig** mit dem TradingView-Bot auf demselben Konto.
