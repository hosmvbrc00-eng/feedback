# بوت التقييم (Discord Rating Bot)

بوت يخلي أعضاء السيرفر يقيّمون بعض من 1 إلى 5 نجوم، مع أوامر لعرض المتوسط ولوحة الأعلى تقييمًا.

## الأوامر
- `/تقييم` — قيّم عضو (يحتاج اختيار العضو + عدد النجوم + تعليق اختياري)
- `/متوسط` — يعرض متوسط تقييم عضو معيّن (أو تقييمك أنت لو ما حددت أحد)
- `/الأعلى_تقييما` — لوحة بأفضل الأعضاء تقييمًا بالسيرفر

البيانات تُخزّن بملف `ratings.db` (SQLite) يُنشأ تلقائيًا أول تشغيل، فالتقييمات ما تضيع بعد إعادة التشغيل.

---

## 1) إنشاء البوت على Discord Developer Portal
1. روح إلى: https://discord.com/developers/applications
2. اضغط **New Application** واختر اسم.
3. من القائمة الجانبية اختر **Bot** → **Add Bot**.
4. فعّل خيار **MESSAGE CONTENT INTENT** من نفس الصفحة (تحت Privileged Gateway Intents).
5. اضغط **Reset Token** وانسخ التوكن — هذا هو `DISCORD_TOKEN` اللي بتحتاجه (لا تشاركه مع أحد).
6. من **OAuth2 → URL Generator**: اختر `bot` و `applications.commands`، وفي صلاحيات البوت اختر على الأقل `Send Messages` و `Embed Links` و `Use Slash Commands`.
7. افتح الرابط الناتج وأضف البوت لسيرفرك.

## 2) تجربة التشغيل محليًا (اختياري)
```bash
pip install -r requirements.txt
export DISCORD_TOKEN="التوكن_تبعك"   # على ويندوز: set DISCORD_TOKEN=...
python bot.py
```
أول مرة تشغّل قد يتأخر ظهور أوامر السلاش شوي بسبب المزامنة مع Discord — انتظر دقيقة أو أعد فتح الديسكورد.

---

## 3) التشغيل 24 ساعة (الاستضافة)

جهازك الشخصي ما يفضل يشتغل 24 ساعة، فأفضل حل تستضيف البوت على سيرفر يشتغل باستمرار. أسهل الخيارات:

### الخيار الأول (الأسهل): Railway.app
1. سوّي حساب على https://railway.app وربطه بحساب GitHub.
2. ارفع مجلد المشروع (bot.py + requirements.txt) إلى ريبو جديد على GitHub.
3. في Railway: **New Project → Deploy from GitHub repo** واختر الريبو.
4. من تبويب **Variables** ضيف متغير: `DISCORD_TOKEN` = التوكن تبعك.
5. Railway بيكتشف إنه مشروع بايثون ويشغله تلقائيًا (Procfile اختياري تحت).
6. البوت بيضل شغال 24 ساعة طالما المشروع فعّال بالخطة المجانية/المدفوعة.

أنشئ ملف `Procfile` بمحتوى:
```
worker: python bot.py
```

### الخيار الثاني: VPS خاص (مثل Contabo, Hetzner, DigitalOcean)
1. اشتري VPS صغير فيه Ubuntu.
2. اتصل عبر SSH وثبّت بايثون:
```bash
sudo apt update && sudo apt install python3 python3-pip -y
```
3. ارفع ملفات البوت (عبر `scp` أو `git clone`).
4. ثبّت المكتبات:
```bash
pip3 install -r requirements.txt
```
5. شغّل البوت بشكل دائم باستخدام **systemd** (الأفضل لأنه يعيد التشغيل تلقائيًا لو صار كراش أو أعيد تشغيل السيرفر):

أنشئ ملف `/etc/systemd/system/ratingbot.service`:
```ini
[Unit]
Description=Discord Rating Bot
After=network.target

[Service]
WorkingDirectory=/root/rating_bot
Environment=DISCORD_TOKEN=التوكن_تبعك
ExecStart=/usr/bin/python3 bot.py
Restart=always

[Install]
WantedBy=multi-user.target
```
ثم:
```bash
sudo systemctl daemon-reload
sudo systemctl enable ratingbot
sudo systemctl start ratingbot
sudo systemctl status ratingbot   # للتأكد إنه شغال
```

### الخيار الثالث: Render.com
شبيه بـ Railway — تربط ريبو GitHub، تختار **Background Worker**، تضيف متغير البيئة `DISCORD_TOKEN`، وتحدد `python bot.py` كأمر تشغيل.

---

## ملاحظات مهمة
- **لا تحط التوكن مباشرة بالكود** ولا ترفعه على GitHub — استخدم متغيرات البيئة دائمًا (`DISCORD_TOKEN`) كما بالكود.
- لو تستخدم GitHub، ضيف ملف `.gitignore` يحتوي `ratings.db` و `.env` حتى ما ترفع بياناتك أو توكنك بالغلط.
- الاستضافة على جهازك مع برامج مثل UptimeRobot لتشغيل بوت ديسكورد فكرة غير موثوقة وتخالف غالبًا شروط الاستخدام — الأفضل VPS أو منصة استضافة حقيقية.
