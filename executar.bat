@echo off
echo ================================================================================
echo A3 - Computacao Grafica e Realidade Virtual
echo IBMR Centro Universitario
echo ================================================================================
echo.
echo Instalando dependencias...
pip install -r requirements.txt
echo.
echo ================================================================================
echo Testando configuracao...
echo ================================================================================
python test_setup.py
echo.
echo ================================================================================
echo Pressione qualquer tecla para executar o projeto...
pause > nul
python main.py
