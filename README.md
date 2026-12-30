# Persian Expense Manager

[فارسی](README.fa.md)

A desktop app for tracking monthly income and expenses, with a fully Persian interface and a dark black-and-purple theme. Built with Python, CustomTkinter and SQLite.

## Features
- Local user accounts with PBKDF2-hashed passwords
- One-minute lockout after 5 failed logins
- Expenses with a searchable category list; spending above the balance is rejected
- Income with days worked, average daily hours and earnings per hour
- Donut charts per category and a daily spending line chart
- Jalali (Persian) calendar with month navigation
- CSV export for Excel

## Run from source
Requires Python 3.10 or newer.

```bash
git clone https://github.com/hasanzadefaez-glitch/expense-manager.git
cd expense-manager
pip install -r requirements.txt
python expense_app.py
```

## Build a Windows EXE
Run `build_exe.bat` on Windows. The output is `dist\ExpenseManager.exe`.

## Data
Everything is stored locally in `%APPDATA%\ExpenseManager\data.db`. Amounts are in Toman.

## License
MIT
