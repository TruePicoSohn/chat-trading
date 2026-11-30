@echo off
rem Baut den Bot und kopiert die DLL in den ATAS-Strategien-Ordner.
rem Aufruf:  build.bat                      (ATAS im Standardordner)
rem          build.bat "D:\ATAS Platform"   (anderer ATAS-Ordner)
setlocal
cd /d "%~dp0"

set "ATAS=C:\Program Files (x86)\ATAS Platform"
if not "%~1"=="" set "ATAS=%~1"
if exist "%ATAS%\ATAS.Strategies.dll" goto gefunden
set "ATAS=C:\Program Files\ATAS Platform"
if exist "%ATAS%\ATAS.Strategies.dll" goto gefunden
echo ATAS-Programmordner nicht gefunden.
echo Bitte so aufrufen: build.bat "C:\Pfad\zu\ATAS Platform"
pause
exit /b 1

:gefunden
echo ATAS-Ordner: "%ATAS%"
if not exist lib mkdir lib
for %%f in (OFT.Attributes ATAS.Strategies ATAS.Indicators ATAS.DataFeedsCore Utils.Common) do copy /y "%ATAS%\%%f.dll" lib\ >nul
if errorlevel 1 goto kopierfehler

dotnet build KernBotIBS.csproj -c Release
if errorlevel 1 goto baufehler

rem ATAS liest eigene Strategien aus Dokumente\ATAS\Strategies (help.atas.net "Chart strategies"); OneDrive-Dokumente werden beruecksichtigt
set "ZIEL="
for /f "usebackq delims=" %%d in (`powershell -NoProfile -Command "[Environment]::GetFolderPath('MyDocuments')"`) do set "ZIEL=%%d\ATAS\Strategies"
if "%ZIEL%"=="" set "ZIEL=%USERPROFILE%\Documents\ATAS\Strategies"
set "QUELLE=%~dp0bin\Release\net10.0-windows\KernBotIBS.dll"
rem ohne Klammer-Block: Pfade mit ")" (z. B. "Ordner (1)") wuerden ihn zerbrechen
if exist "%QUELLE%" goto quelleok
echo DLL nach dem Bauen nicht gefunden: "%QUELLE%"
goto zielfehler
:quelleok
if not exist "%ZIEL%" mkdir "%ZIEL%"
echo Kopiere "%QUELLE%"
echo      nach "%ZIEL%"
copy /y "%QUELLE%" "%ZIEL%\"
if errorlevel 1 goto zielfehler
echo.
echo Fertig. DLL liegt in "%ZIEL%"
echo ATAS neu starten, dann Strategie "Kern-Bot MNQ V2 + IBS (Lucid 50K)" auf den MNQ-1-Minuten-Chart.
pause
exit /b 0

:kopierfehler
echo Konnte die ATAS-DLLs nicht nach lib kopieren.
pause
exit /b 1

:baufehler
echo Build fehlgeschlagen - bitte die Fehlermeldung oben schicken.
pause
exit /b 1

:zielfehler
echo.
echo Kopieren hat nicht geklappt (Windows-Meldung steht oben). Moegliche Gruende:
echo  - ATAS laeuft noch im Hintergrund: Task-Manager oeffnen, "ATAS" bzw. "OFT.Platform" beenden
echo  - Windows-Sicherheit "Ueberwachter Ordnerzugriff" sperrt den Ordner Dokumente
echo  - OneDrive synchronisiert gerade den Ordner Dokumente
echo Einfach von Hand kopieren:
echo    "%QUELLE%"
echo    nach  "%ZIEL%"
pause
exit /b 1
