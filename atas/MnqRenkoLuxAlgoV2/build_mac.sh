#!/bin/bash
# Baut den Bot auf dem Mac (ATAS laeuft unter Windows in Parallels Desktop).
# Aufruf im Terminal:
#   bash build_mac.sh
#   bash build_mac.sh "/Volumes/[C] Windows 11/Program Files (x86)/ATAS Platform"
set -euo pipefail
cd "$(dirname "$0")"

VOL="${VOLUMES_ROOT:-/Volumes}"   # nur zum Testen umstellbar
DLLS="OFT.Attributes ATAS.Strategies ATAS.Indicators ATAS.DataFeedsCore Utils.Common"
OUT="bin/Release/net10.0-windows/MNQ_Renko_LuxAlgo_CHoCH_BOS_V2.dll"

if ! command -v dotnet >/dev/null 2>&1; then
  echo ".NET SDK fehlt. Installieren mit:  brew install --cask dotnet-sdk"
  echo "(oder https://dotnet.microsoft.com/download -> .NET 10 SDK, macOS)"
  exit 1
fi

# 1) ATAS-DLLs aus Windows holen (Parallels: Windows-Laufwerk unter /Volumes)
ATAS_DIR="${1:-}"
if [ -z "$ATAS_DIR" ]; then
  for v in "$VOL"/*; do
    for p in "Program Files (x86)/ATAS Platform" "Program Files/ATAS Platform"; do
      if [ -f "$v/$p/ATAS.Strategies.dll" ]; then
        ATAS_DIR="$v/$p"
        break 2
      fi
    done
  done
fi

mkdir -p lib
if [ -n "$ATAS_DIR" ]; then
  echo "ATAS-Ordner: $ATAS_DIR"
  for d in $DLLS; do
    cp "$ATAS_DIR/$d.dll" lib/
  done
elif [ ! -f lib/ATAS.Strategies.dll ]; then
  echo "Windows-Laufwerk mit ATAS nicht gefunden und lib/ ist leer."
  echo "Parallels: VM-Konfiguration -> Optionen -> Freigabe -> 'Windows freigeben' ->"
  echo "'Auf Windows-Ordner vom Mac aus zugreifen' einschalten, dann erneut starten."
  echo "Oder die 5 DLLs ($DLLS) aus 'C:\\Program Files (x86)\\ATAS Platform'"
  echo "nach $(pwd)/lib kopieren."
  exit 1
fi

# 2) bauen
dotnet build MNQ_Renko_LuxAlgo_CHoCH_BOS_V2.csproj -c Release
echo
echo "DLL gebaut: $(pwd)/$OUT"

# 3) in den Windows-Strategien-Ordner kopieren (Dokumente\ATAS\Strategies, laut help.atas.net)
ZIEL=""
for v in "$VOL"/*; do
  for a in "$v"/Users/*/Documents/ATAS "$v"/Users/*/OneDrive/Documents/ATAS "$v"/Users/*/OneDrive/Dokumente/ATAS; do
    if [ -d "$a" ]; then
      ZIEL="$a/Strategies"
      break 2
    fi
  done
done

if [ -n "$ZIEL" ]; then
  mkdir -p "$ZIEL"
  if cp "$OUT" "$ZIEL/"; then
    echo "Kopiert nach: $ZIEL"
    echo "ATAS in Windows neu starten -> Strategie 'MNQ Renko | LuxAlgo CHoCH/BOS V2'."
  else
    echo "Kopieren fehlgeschlagen (ATAS offen?). ATAS schliessen und erneut ausfuehren."
    exit 1
  fi
else
  echo "Windows-Ordner nicht erreichbar. In Windows die DLL von oben nach"
  echo "Dokumente\\ATAS\\Strategies kopieren (Mac-Ordner sind in Windows unter \\\\Mac\\Home)."
fi
