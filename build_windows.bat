@echo off
setlocal
cd /d "%~dp0.."

python -m pip install -r requirements-build.txt
python -m PyInstaller --noconfirm --clean --onefile --name esp-windows --add-data "interpretacion.py;." --add-data "traduccion.py;." inicio.py

echo.
echo Ejecutable creado: dist\esp-windows.exe
echo Copialo a web\descargas\esp-windows.exe antes de desplegar la web.
