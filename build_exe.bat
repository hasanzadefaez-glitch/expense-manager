@echo off
cd /d "%~dp0"
python -m pip install customtkinter jdatetime pyinstaller
python -m PyInstaller --noconfirm --onefile --windowed --collect-all customtkinter --name ExpenseManager expense_app.py
echo.
echo Output: dist\ExpenseManager.exe
pause
