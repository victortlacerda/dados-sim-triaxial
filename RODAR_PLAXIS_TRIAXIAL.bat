@echo off
chcp 65001 >nul
title Triaxial no PLAXIS SoilTest - 10 casos (para parar entre casos crie plaxis\PARAR_triaxial.txt)
cd /d "%~dp0plaxis"
set "PY=C:\ProgramData\Seequent\PLAXIS Python Distribution V3\python\python.exe"
if not exist "%PY%" (
  echo Nao achei o Python do PLAXIS em:
  echo   %PY%
  echo Ajuste a linha "set PY=" deste arquivo.
  pause
  exit /b 1
)
echo ============================================================
echo  1/2  PLAXIS SoilTest: MC, HS, HSsmall, SS e SSC em CD e CU
echo       Se o PLAXIS abrir com aviso de licenca, clique em Continue.
echo       Log: plaxis\log_triaxial_soiltest.txt
echo ============================================================
"%PY%" triaxial_soiltest.py %*
if errorlevel 1 (
  echo.
  echo O PLAXIS parou com erro. Veja plaxis\log_triaxial_soiltest.txt e plaxis\resultados\soiltest_MODELO.json
  pause
  exit /b 1
)
echo.
echo ============================================================
echo  2/2  Comparacao PLAXIS x simulador
echo ============================================================
"%PY%" comparar_plaxis.py
if errorlevel 1 (
  echo Faltou alguma biblioteca no Python do PLAXIS? Tentando com o Python do sistema...
  python comparar_plaxis.py
)
if exist "resultados\validacao_plaxis.md" start "" notepad "resultados\validacao_plaxis.md"
if exist "resultados\validacao_plaxis.png" start "" "resultados\validacao_plaxis.png"
echo.
echo Pronto. Resultados em plaxis\resultados
pause
