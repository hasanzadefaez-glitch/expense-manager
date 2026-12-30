<div dir="rtl">

# مدیریت هزینه‌های ماهانه

[English](README.md)

برنامه دسکتاپ برای ثبت درآمد و هزینه‌های ماهانه، با رابط کاملاً فارسی و تم تیره مشکی و بنفش. ساخته‌شده با Python، CustomTkinter و SQLite.

## امکانات
- حساب کاربری محلی با رمز عبور هش‌شده (PBKDF2)
- قفل یک‌دقیقه‌ای پس از ۵ ورود ناموفق
- ثبت هزینه با فهرست دسته‌های قابل جستجو؛ خرج بیشتر از موجودی پذیرفته نمی‌شود
- ثبت درآمد همراه با روزهای کاری، میانگین ساعت کار و درآمد هر ساعت
- نمودار دایره‌ای برای دسته‌ها و نمودار خطی خرج روزانه
- تقویم شمسی و جابه‌جایی بین ماه‌ها
- خروجی CSV برای اکسل

## اجرا از سورس
به Python 3.10 یا جدیدتر نیاز دارید.

<div dir="ltr">

```bash
git clone https://github.com/hasanzadefaez-glitch/expense-manager.git
cd expense-manager
pip install -r requirements.txt
python expense_app.py
```

</div>

## ساخت فایل EXE
روی ویندوز فایل `build_exe.bat` را اجرا کنید. خروجی در `dist\ExpenseManager.exe` ساخته می‌شود.

## محل ذخیره اطلاعات
همه داده‌ها فقط روی سیستم شما، در `%APPDATA%\ExpenseManager\data.db` ذخیره می‌شوند. مبالغ به تومان است.

## مجوز
MIT

</div>
