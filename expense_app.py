import csv, hashlib, hmac, math, os, secrets, sqlite3, time
import tkinter as tk
from tkinter import filedialog, messagebox
import customtkinter as ctk
import jdatetime

BG, CARD, LINE = "#07060b", "#12101c", "#2b2342"
PURPLE, HOVER, TEXT, MUTED, RED = "#5b21b6", "#7c3aed", "#f4f1ff", "#9d95b8", "#fb7185"
COLORS = ["#7c3aed", "#c084fc", "#4c1d95", "#e879f9", "#6366f1", "#a78bfa",
          "#be185d", "#38bdf8", "#f0abfc", "#8b8ba7", "#ddd6fe"]
CATS = ["خوراک و رستوران", "خرید خانه", "اجاره و مسکن", "حمل‌ونقل", "قبوض",
        "اینترنت و موبایل", "درمان و دارو", "پوشاک", "آموزش", "تفریح و سفر", "سایر"]
MONTHS = ["فروردین", "اردیبهشت", "خرداد", "تیر", "مرداد", "شهریور",
          "مهر", "آبان", "آذر", "دی", "بهمن", "اسفند"]
FA = str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹")
EN = str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩٫", "01234567890123456789.")

# Database is kept in AppData so it survives moving or replacing the exe
DATA = os.path.join(os.getenv("APPDATA") or os.path.expanduser("~"), "ExpenseManager")
os.makedirs(DATA, exist_ok=True)
db = sqlite3.connect(os.path.join(DATA, "data.db"))
db.executescript("""
CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY, name TEXT UNIQUE, salt BLOB, hash BLOB);
CREATE TABLE IF NOT EXISTS tx(id INTEGER PRIMARY KEY, uid INTEGER, kind TEXT, amount INTEGER,
    title TEXT, note TEXT, date TEXT, days INTEGER DEFAULT 0, hours REAL DEFAULT 0);
CREATE TABLE IF NOT EXISTS lock(id INTEGER PRIMARY KEY, fails INTEGER, until REAL);
INSERT OR IGNORE INTO lock VALUES(1, 0, 0);
""")


def one(sql, *args):
    return db.execute(sql, args).fetchone()


def run(sql, *args):
    with db:
        return db.execute(sql, args)


def digest(password, salt):
    return hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 200_000)


def fa(x):
    return str(x).translate(FA)


def money(n):
    return fa(f"{n:,}") + " تومان"


def num(s, kind=int):
    return kind(s.translate(EN).replace(",", "").replace("٬", "").strip())


def norm(s):
    return s.replace("ي", "ی").replace("ك", "ک").replace("\u200c", "").replace(" ", "")


def parse_date(s):
    y, m, d = map(int, s.translate(EN).replace("-", "/").split("/"))
    x = jdatetime.date(y, m, d)
    return f"{x.year:04}-{x.month:02}-{x.day:02}"


def font(size=13, bold=False):
    return ("Tahoma", size, "bold" if bold else "normal")


def label(parent, text, size=13, color=TEXT, bold=False):
    return ctk.CTkLabel(parent, text=text, font=font(size, bold), text_color=color)


def button(parent, text, command, color=PURPLE, **kw):
    kw.setdefault("height", 38)
    return ctk.CTkButton(parent, text=text, command=command, font=font(13, True), fg_color=color,
                         hover_color=HOVER, text_color=TEXT, corner_radius=10, **kw)


def entry(parent, hint="", **kw):
    return ctk.CTkEntry(parent, placeholder_text=hint, font=font(), justify="right", height=38,
                        width=280, fg_color=BG, border_color=LINE, text_color=TEXT, **kw)


def card(parent):
    return ctk.CTkFrame(parent, fg_color=CARD, corner_radius=14, border_width=1, border_color=LINE)


class App(ctk.CTk):
    def __init__(self):
        super().__init__(fg_color=BG)
        self.title("مدیریت هزینه‌های ماهانه")
        self.geometry("1150x740")
        self.minsize(1100, 650)
        today = jdatetime.date.today()
        self.year, self.month = today.year, today.month
        self.job = None
        self.login()

    def clear(self):
        for w in self.winfo_children():
            w.destroy()

    # ---------- login ----------
    def login(self):
        self.clear()
        self.uid = None
        box = card(self)
        box.place(relx=.5, rely=.5, anchor="center")
        label(box, "◆", 34, HOVER).pack(pady=(25, 0))
        label(box, "مدیریت هزینه‌های ماهانه", 20, bold=True).pack(padx=50, pady=(0, 20))
        self.user = entry(box, "نام کاربری")
        self.pw = entry(box, "رمز عبور", show="●")
        self.user.pack(pady=6)
        self.pw.pack(pady=6)
        self.msg = label(box, "", 12, RED)
        self.msg.pack()
        self.ok = button(box, "تأیید", self.check, width=280)
        self.ok.pack(pady=6)
        button(box, "ساخت حساب جدید", self.register, "transparent", width=280).pack(pady=(0, 25))
        self.bind("<Return>", lambda e: self.check())
        self.tick()

    def locked(self):
        return one("SELECT until FROM lock")[0] > time.time()

    def tick(self):
        if self.job:
            self.after_cancel(self.job)
            self.job = None
        if not self.ok.winfo_exists():
            return
        left = math.ceil(one("SELECT until FROM lock")[0] - time.time())
        if left > 0:
            self.ok.configure(state="disabled")
            self.msg.configure(text=f"برنامه قفل است؛ {fa(left)} ثانیه صبر کنید")
            self.job = self.after(500, self.tick)
        elif self.ok.cget("state") == "disabled":
            self.ok.configure(state="normal")
            self.msg.configure(text="")

    def check(self):
        if self.locked():
            return
        row = one("SELECT id, salt, hash FROM users WHERE name=?", self.user.get().strip())
        if row and hmac.compare_digest(row[2], digest(self.pw.get(), row[1])):
            run("UPDATE lock SET fails=0")
            return self.enter(row[0])
        fails = one("SELECT fails FROM lock")[0] + 1
        if fails >= 5:
            run("UPDATE lock SET fails=0, until=?", time.time() + 60)
            self.tick()
        else:
            run("UPDATE lock SET fails=?", fails)
            self.msg.configure(text=f"اطلاعات نادرست است. {fa(5 - fails)} تلاش باقی مانده")

    def register(self):
        if self.locked():
            return
        name, pw = self.user.get().strip(), self.pw.get()
        if len(name) < 3 or len(pw) < 6:
            return self.msg.configure(text="در کادرهای بالا نام (حداقل ۳) و رمز (حداقل ۶ نویسه) بنویسید")
        salt = secrets.token_bytes(16)
        try:
            cur = run("INSERT INTO users(name, salt, hash) VALUES(?,?,?)", name, salt, digest(pw, salt))
        except sqlite3.IntegrityError:
            return self.msg.configure(text="این نام کاربری قبلاً ثبت شده است")
        self.enter(cur.lastrowid)

    def enter(self, uid):
        self.unbind("<Return>")
        self.uid = uid
        self.show("expense")

    # ---------- main pages ----------
    def balance(self):
        return one("SELECT COALESCE(SUM(CASE kind WHEN 'income' THEN amount ELSE -amount END),0) "
                   "FROM tx WHERE uid=?", self.uid)[0]

    def month_rows(self, kind):
        return db.execute("SELECT id, amount, title, note, date, days, hours FROM tx WHERE uid=? AND kind=? "
                          "AND date LIKE ? ORDER BY date DESC, id DESC",
                          (self.uid, kind, f"{self.year:04}-{self.month:02}-%")).fetchall()

    def move(self, step):
        self.year, m = divmod(self.year * 12 + self.month - 1 + step, 12)
        self.month = m + 1
        self.show(self.kind)

    def show(self, kind):
        self.clear()
        self.kind = kind
        exp = kind == "expense"
        side = ctk.CTkFrame(self, width=190, fg_color=CARD, corner_radius=0)
        side.pack(side="right", fill="y")
        label(side, "◆ دخل و خرج", 19, bold=True).pack(padx=25, pady=30)
        for text, k in (("بخش هزینه‌ها", "expense"), ("بخش درآمدها", "income")):
            button(side, text, lambda k=k: self.show(k),
                   PURPLE if k == kind else "transparent").pack(fill="x", padx=14, pady=4)
        button(side, "خروج از حساب", self.login, "transparent").pack(side="bottom", fill="x", padx=14, pady=(4, 20))
        button(side, "خروجی اکسل", self.export, LINE).pack(side="bottom", fill="x", padx=14)

        page = ctk.CTkScrollableFrame(self, fg_color=BG)
        page.pack(side="left", fill="both", expand=True)

        head = ctk.CTkFrame(page, fg_color="transparent")
        head.pack(fill="x", padx=12, pady=10)
        button(head, "+ ثبت خرج جدید" if exp else "+ ثبت درآمد", self.form).pack(side="left")
        button(head, "ماه قبل", lambda: self.move(-1), LINE, width=80).pack(side="right")
        label(head, f"{MONTHS[self.month - 1]} {fa(self.year)}", 20, bold=True).pack(side="right", padx=15)
        button(head, "ماه بعد", lambda: self.move(1), LINE, width=80).pack(side="right")

        rows = self.month_rows(kind)
        total = sum(r[1] for r in rows)
        groups = {}
        for r in rows:
            groups[r[2]] = groups.get(r[2], 0) + r[1]
        groups = sorted(groups.items(), key=lambda g: -g[1])
        if len(groups) > 11:
            groups = groups[:10] + [("موارد دیگر", sum(v for _, v in groups[10:]))]
        first = jdatetime.date(self.year, self.month, 1)
        length = 31 if self.month <= 6 else 30 if self.month <= 11 or first.isleap() else 29
        all_time = one("SELECT COALESCE(SUM(amount),0) FROM tx WHERE uid=? AND kind=?", self.uid, kind)[0]

        stats = [("کل هزینه‌های ماه" if exp else "کل درآمد ماه", money(total)),
                 ("موجودی", money(self.balance())),
                 ("کل هزینه‌ها" if exp else "کل درآمد", money(all_time))]
        if exp:
            today = jdatetime.date.today()
            passed = today.day if (today.year, today.month) == (self.year, self.month) else length
            stats += [("میانگین روزانه", money(total // passed)),
                      ("بیشترین خرج", groups[0][0] if groups else "-")]
        else:
            days = sum(r[5] for r in rows)
            hours = sum(r[5] * r[6] for r in rows)
            stats += [("روزهای کاری", fa(days) + " روز"),
                      ("میانگین ساعت در روز", fa(round(hours / days, 1) if days else 0)),
                      ("درآمد هر ساعت", money(round(total / hours) if hours else 0))]

        grid = ctk.CTkFrame(page, fg_color="transparent")
        grid.pack(fill="x", padx=8)
        cols = 3 if exp else 3
        for i, (title, value) in enumerate(stats):
            c = card(grid)
            c.grid(row=i // cols, column=cols - 1 - i % cols, sticky="nsew", padx=5, pady=5)
            label(c, title, 12, MUTED).pack(anchor="e", padx=14, pady=(10, 0))
            label(c, value, 17, bold=True).pack(anchor="e", padx=14, pady=(0, 10))
        for i in range(cols):
            grid.columnconfigure(i, weight=1, uniform="s")

        if exp:
            income = sum(r[1] for r in self.month_rows("income"))
            if income:
                label(page, f"{fa(round(total * 100 / income))}٪ از درآمد این ماه خرج شده", 12, MUTED).pack(anchor="e", padx=18)
                bar = ctk.CTkProgressBar(page, progress_color=HOVER, fg_color=LINE)
                bar.set(min(total / income, 1))
                bar.pack(fill="x", padx=16)

        charts = ctk.CTkFrame(page, fg_color="transparent")
        charts.pack(fill="x", padx=8, pady=8)
        self.pie(charts, "سهم هر دسته از هزینه‌ها" if exp else "سهم هر درآمد از کل", groups, total)
        if exp:
            daily = [0] * length
            for r in rows:
                daily[int(r[4][-2:]) - 1] += r[1]
            self.line(charts, daily)

        label(page, "ثبت‌های این ماه", 15, bold=True).pack(anchor="e", padx=16, pady=6)
        if not rows:
            label(page, "هنوز چیزی ثبت نشده؛ با دکمه بالا اولین مورد را اضافه کنید.", 13, MUTED).pack(pady=15)
        for i, amount, title, note, date, days, hours in rows:
            c = card(page)
            c.pack(fill="x", padx=12, pady=3)
            button(c, "حذف", lambda i=i, a=amount: self.delete(i, a), LINE, width=60, height=30).pack(side="left", padx=8, pady=8)
            label(c, title + (f" ({note})" if note else ""), bold=True).pack(side="right", padx=14)
            label(c, fa(date.replace("-", "/")), 12, MUTED).pack(side="right", padx=14)
            label(c, money(amount), 14, "#c4b5fd", True).pack(side="left", padx=14)

    # ---------- charts (drawn on Canvas so Persian text renders natively) ----------
    def canvas(self, parent, title, side):
        box = card(parent)
        box.pack(side=side, expand=True, fill="both", padx=5)
        label(box, title, 14, bold=True).pack(anchor="e", padx=14, pady=(10, 0))
        s = ctk.ScalingTracker.get_window_scaling(self)
        cv = tk.Canvas(box, width=int(420 * s), height=int(270 * s), bg=CARD, highlightthickness=0)
        cv.pack(padx=6, pady=8)
        return cv, s, ("Tahoma", -int(12 * s))

    def pie(self, parent, title, groups, total):
        cv, s, f = self.canvas(parent, title, "right")
        if not total:
            cv.create_text(210, 135, text="داده‌ای برای نمودار نیست", fill=MUTED, font=f)
        start = 90
        for i, (name, value) in enumerate(groups):
            color = COLORS[i % len(COLORS)]
            angle = value / total * 360
            cv.create_arc(250, 55, 410, 215, start=start, extent=-min(angle, 359.9), fill=color, outline=color)
            start -= angle
            y = 22 + i * 22
            cv.create_rectangle(225, y - 5, 235, y + 5, fill=color, outline="")
            cv.create_text(217, y, anchor="e", fill=TEXT, font=f,
                           text=f"{name[:18]}  {fa(round(value * 100 / total, 1))}٪")
        if total:
            cv.create_oval(290, 95, 370, 175, fill=CARD, outline=CARD)
        cv.scale("all", 0, 0, s, s)

    def line(self, parent, daily):
        cv, s, f = self.canvas(parent, "خرج هر روز (تومان)", "left")
        top = max(daily) or 1
        for k in range(5):
            y = 235 - k * 50
            cv.create_line(75, y, 405, y, fill=LINE)
            cv.create_text(68, y, anchor="e", text=fa(f"{top * k // 4:,}"), fill=MUTED, font=f)
        points = [(80 + i * 320 / (len(daily) - 1), 235 - v * 200 / top) for i, v in enumerate(daily)]
        cv.create_line(*[c for p in points for c in p], fill=HOVER, width=2)
        for i, (x, y) in enumerate(points):
            if daily[i]:
                cv.create_oval(x - 3, y - 3, x + 3, y + 3, fill="#e9d5ff", outline="")
            if i % 5 == 0:
                cv.create_text(x, 253, text=fa(i + 1), fill=MUTED, font=f)
        cv.scale("all", 0, 0, s, s)

    # ---------- add / delete / export ----------
    def form(self):
        exp = self.kind == "expense"
        win = ctk.CTkToplevel(self, fg_color=BG)
        win.title("ثبت خرج جدید" if exp else "ثبت درآمد")
        win.geometry("420x600")
        win.transient(self)
        win.after(150, win.grab_set)
        body = ctk.CTkScrollableFrame(win, fg_color=BG)
        body.pack(fill="both", expand=True, padx=10, pady=10)

        def field(title, value="", parent=body):
            label(parent, title, 12, MUTED).pack(anchor="e", padx=45)
            e = entry(parent)
            e.insert(0, value)
            e.pack(pady=(0, 8))
            return e

        amount = field("مقدار (تومان)")
        chosen = [None]
        if exp:
            label(body, "برای چه چیزی", 12, MUTED).pack(anchor="e", padx=45)
            panel = card(body)
            extra = ctk.CTkFrame(body, fg_color="transparent")

            def toggle():
                if panel.winfo_ismapped():
                    panel.pack_forget()
                else:
                    panel.pack(after=pick, pady=4)
                    search.focus()

            pick = button(body, "انتخاب دسته ▾", toggle, LINE, width=280)
            pick.pack(pady=(0, 8))
            search = entry(panel, "جستجو...")
            search.pack(padx=6, pady=6)
            box = tk.Listbox(panel, height=6, bg=CARD, fg=TEXT, font=font(12), justify="right",
                             selectbackground=PURPLE, highlightthickness=0, borderwidth=0, exportselection=False)
            box.pack(fill="x", padx=8, pady=(0, 8))

            def fill(event=None):
                box.delete(0, "end")
                for c in CATS:
                    if norm(search.get()) in norm(c) or c == "سایر":
                        box.insert("end", c)

            def select(event):
                if not box.curselection():
                    return
                chosen[0] = box.get(box.curselection()[0])
                pick.configure(text=chosen[0] + " ▾")
                panel.pack_forget()
                if chosen[0] == "سایر":
                    extra.pack(after=pick, fill="x")
                else:
                    extra.pack_forget()

            search.bind("<KeyRelease>", fill)
            box.bind("<<ListboxSelect>>", select)
            fill()
            note = field("توضیحات (برای گزینه سایر)", parent=extra)
        else:
            source = field("عنوان درآمد (مثلاً حقوق)")
            days_e = field("تعداد روز کارشده")
            hours_e = field("میانگین ساعت کار در روز")
        date_e = field("تاریخ (سال/ماه/روز)", fa(jdatetime.date.today().strftime("%Y/%m/%d")))

        def error(text):
            messagebox.showerror("خطا", text, parent=win)

        def save():
            try:
                value, date = num(amount.get()), parse_date(date_e.get())
                if value <= 0:
                    raise ValueError
                days, hours, text = 0, 0, ""
                if not exp:
                    days, hours = num(days_e.get()), num(hours_e.get(), float)
                    if not (1 <= days <= 31 and 0 < hours <= 24):
                        raise ValueError
            except ValueError:
                return error("مقدار، تاریخ، روز (۱ تا ۳۱) یا ساعت (تا ۲۴) درست نیست.")
            if exp:
                title = chosen[0]
                text = note.get().strip() if title == "سایر" else ""
                if not title:
                    return error("دسته خرج را انتخاب کنید.")
                if title == "سایر" and not text:
                    return error("توضیحات را بنویسید.")
                if value > self.balance():
                    return error(f"موجودی کافی نیست.\nموجودی: {money(self.balance())}")
            else:
                title = source.get().strip()
                if not title:
                    return error("عنوان درآمد را بنویسید.")
            run("INSERT INTO tx(uid, kind, amount, title, note, date, days, hours) VALUES(?,?,?,?,?,?,?,?)",
                self.uid, self.kind, value, title, text, date, days, hours)
            self.year, self.month = int(date[:4]), int(date[5:7])
            win.destroy()
            self.show(self.kind)

        button(body, "ثبت", save, width=280).pack(pady=12)

    def delete(self, tx_id, amount):
        if self.kind == "income" and self.balance() < amount:
            return messagebox.showerror("خطا", "با حذف این درآمد موجودی منفی می‌شود.")
        if messagebox.askyesno("حذف", "این مورد حذف شود؟"):
            run("DELETE FROM tx WHERE id=? AND uid=?", tx_id, self.uid)
            self.show(self.kind)

    def export(self):
        path = filedialog.asksaveasfilename(defaultextension=".csv", filetypes=[("CSV", "*.csv")])
        if not path:
            return
        with open(path, "w", newline="", encoding="utf-8-sig") as f:
            w = csv.writer(f)
            w.writerow(["نوع", "مبلغ", "عنوان", "توضیحات", "تاریخ", "روز", "ساعت"])
            w.writerows(db.execute("SELECT CASE kind WHEN 'income' THEN 'درآمد' ELSE 'هزینه' END, amount, "
                                   "title, note, date, days, hours FROM tx WHERE uid=? ORDER BY date", (self.uid,)))


if __name__ == "__main__":
    ctk.set_appearance_mode("dark")
    App().mainloop()
