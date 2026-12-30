@echo off
chcp 65001 >nul
setlocal EnableDelayedExpansion
title Publicar WifiBackup v1.1.0 en GitHub

set "REPO_URL=https://github.com/jualard/wifi-backup.git"
set "TAG_NAME=v1.1.0"
set "COMMIT_MSG=feat(wifibackup): v1.1.0 - active link speed, nearby signals, TXT-only export, and taskbar icon fix"
set "EXE_PATH=dist\WifiBackup.exe"

where git >nul 2>nul
if errorlevel 1 (
    echo [ERROR] Git no esta instalado o no esta en el PATH.
    pause
    exit /b 1
)

echo [1/8] Verificando archivos base...

if not exist ".gitignore" (
    echo Creando .gitignore...
    > ".gitignore" (
        echo __pycache__/
        echo *.py[cod]
        echo *.spec
        echo build/
        echo dist/
        echo wifi_respaldo_*.txt
        echo *.xml
        echo .vscode/
        echo .idea/
    )
)

if not exist "version_info.txt" (
    echo Creando version_info.txt...
    > "version_info.txt" (
        echo VSVersionInfo^(
        echo   ffi=FixedFileInfo^(
        echo     filevers=^(1, 1, 0, 0^),
        echo     prodvers=^(1, 1, 0, 0^),
        echo     mask=0x3F,
        echo     flags=0x0,
        echo     OS=0x40004,
        echo     fileType=0x1,
        echo     subtype=0x0,
        echo     date=^(0, 0^)
        echo   ^),
        echo   kids=[
        echo     StringFileInfo^([
        echo       StringTable^(
        echo         '040904B0',
        echo         [
        echo           StringStruct^('CompanyName', 'JUALARD'^),
        echo           StringStruct^('FileDescription', 'WifiBackup - Windows Wi-Fi Profiles, Link Speed and Signals'^),
        echo           StringStruct^('FileVersion', '1.1.0.0'^),
        echo           StringStruct^('InternalName', 'WifiBackup'^),
        echo           StringStruct^('LegalCopyright', 'Copyright ^(c^) 2026 JUALARD'^),
        echo           StringStruct^('OriginalFilename', 'WifiBackup.exe'^),
        echo           StringStruct^('ProductName', 'WifiBackup'^),
        echo           StringStruct^('ProductVersion', '1.1.0.0'^),
        echo         ]
        echo       ^)
        echo     ]^),
        echo     VarFileInfo^([VarStruct^('Translation', [1033, 1200]^)]^)
        echo   ]
        echo ^)
    )
)

if not exist "README.md" (
    echo Creando README.md...
    > "README.md" (
        echo # WifiBackup
        echo.
        echo Portable Windows utility built with Python and customtkinter to inspect saved Wi-Fi profiles and keys before formatting, check active link speed, scan nearby signals, and export a single .TXT report.
        echo.
        echo - Author: JUALARD ^(https://github.com/jualard^)
        echo - Links: https://links.jualard.workers.dev/
        echo.
        echo ## Features ^(v1.1.0^)
        echo.
        echo - Dark Windows 11-style interface with bilingual ES / EN toggle.
        echo - Saved profiles and keys ^(mask/unmask, copy selected key^).
        echo - Active link speed ^(RX/TX Mbps^) and nearby signals scan ^(SSID, signal %%, channel, estimated speed^).
        echo - Single .TXT export ^(wifi_respaldo_HOSTNAME.txt^).
        echo - Portable PyInstaller build with .ico taskbar/window fix, version_info.txt, and UAC support.
        echo.
        echo ## Build
        echo.
        echo ```bat
        echo build_portable.bat
        echo ```
        echo.
        echo ## Notes
        echo.
        echo - Windows cannot decrypt passwords of unsaved neighbor Wi-Fi networks.
        echo - Run only on systems you administer or are authorized to audit.
    )
)

if not exist ".git" (
    echo [2/8] Inicializando repositorio Git...
    git init
    if errorlevel 1 goto :error
    git branch -M main
    if errorlevel 1 goto :error
) else (
    echo [2/8] Repositorio Git detectado.
)

git remote get-url origin >nul 2>nul
if errorlevel 1 (
    git remote add origin "%REPO_URL%"
) else (
    git remote set-url origin "%REPO_URL%"
)

echo [3/8] Limpiando cache si build, dist o WifiBackup.spec estaban rastreados...
git rm -r --cached --ignore-unmatch build dist WifiBackup.spec >nul 2>nul

echo [4/8] Agregando archivos...
git add .
if errorlevel 1 goto :error

git diff --cached --quiet
if errorlevel 1 (
    echo [5/8] Creando commit...
    git commit -m "%COMMIT_MSG%"
    if errorlevel 1 goto :error
) else (
    echo [5/8] Sin cambios nuevos para commit.
)

echo [6/8] Creando/actualizando tag %TAG_NAME%...
git tag -f -a "%TAG_NAME%" -m "WifiBackup %TAG_NAME%"
if errorlevel 1 goto :error

echo [7/8] Subiendo rama main y tag %TAG_NAME%...
git push -u origin main
if errorlevel 1 (
    echo.
    echo [AVISO] Push rechazado en main. Si el remoto ya tiene commits,
    echo ejecuta: git pull --rebase origin main --autostash ^&^& git push -u origin main
    pause
    exit /b 1
)

git push -f origin "%TAG_NAME%"
if errorlevel 1 goto :error

echo [8/8] Auditando archivos rastreados...
set "LEAKED="
for /f "delims=" %%F in ('git ls-files build dist WifiBackup.spec 2^>nul') do set "LEAKED=1"
if defined LEAKED (
    echo [ALERTA] Hay artefactos de compilacion rastreados en Git:
    git ls-files build dist WifiBackup.spec
) else (
    echo OK: build, dist y WifiBackup.spec no estan rastreados.
)

if exist "%EXE_PATH%" (
    echo.
    echo SHA-256 de %EXE_PATH%:
    certutil -hashfile "%EXE_PATH%" SHA256
)

echo.
echo Listo: WifiBackup %TAG_NAME% publicado en %REPO_URL%
pause
exit /b 0

:error
echo.
echo [ERROR] Un comando fallo. Revisa el mensaje de arriba.
pause
exit /b 1