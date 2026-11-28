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

dotnet build MNQ_Renko_LuxAlgo_CHoCH_BOS_V2.csproj -c Release
if errorlevel 1 goto baufehler

rem ATAS liest eigene Strategien aus Dokumente\ATAS\Strategies (help.atas.net "Chart strategies"); OneDrive-Dokumente werden beruecksichtigt
set "ZIEL="
for /f "usebackq delims=" %%d in (`powershell -NoProfile -Command "[Environment]::GetFolderPath('MyDocuments')"`) do set "ZIEL=%%d\ATAS\Strategies"
if "%ZIEL%"=="" set "ZIEL=%USERPROFILE%\Documents\ATAS\Strategies"
if not exist "%ZIEL%" mkdir "%ZIEL%"
copy /y "bin\Release\net10.0-windows\MNQ_Renko_LuxAlgo_CHoCH_BOS_V2.dll" "%ZIEL%\" >nul
if errorlevel 1 goto zielfehler
echo.
echo Fertig. DLL liegt in "%ZIEL%"
echo ATAS neu starten, dann Strategie "MNQ Renko | LuxAlgo CHoCH/BOS V2" auf den Renko-Chart.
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
echo DLL konnte nicht nach "%ZIEL%" kopiert werden (ATAS offen?). ATAS schliessen und erneut starten.
pause
exit /b 1
