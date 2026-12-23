# Telegram Mini App

Telegram boti uchun buyurtma ilovasi. Bitta fayl: `index.html`.

GitHub Pages orqali ochiladi va botdagi "🛍 Ilova orqali buyurtma" tugmasiga ulanadi.

---

## eFootball yangiliklari boti

Konami'ning rasmiy eFootball sahifasini kuzatib, yangi e'lonlarni
Telegram kanaliga (`@pes_newuz`) avtomatik yuboradi.

| Fayl | Vazifasi |
|---|---|
| `scripts/efootball_news.py` | Yangiliklarni o'qiydi va kanalga yuboradi (faqat standart kutubxonalar) |
| `.github/workflows/efootball-news.yml` | Har 2 soatda ishga tushiradi |
| `data/posted.json` | Qaysi yangilik yuborilganini eslab qoladi (takror post bo'lmasligi uchun) |

### Sozlash

**1. Bot tokenini secret'ga qo'ying** — `Settings → Secrets and variables → Actions → New repository secret`

* Nomi: `TELEGRAM_BOT_TOKEN`
* Qiymati: @BotFather bergan token

> Tokenni hech qachon kodga, `README` ga yoki xabarga yozmang. Agar u biror joyga
> tushib qolsa, @BotFather → `/mybots` → **API Token** → **Revoke current token**
> orqali darhol bekor qiling.

**2. Botni kanalga admin qiling** — "Post messages" huquqi bilan.

**3. Kanalni o'zgartirmoqchi bo'lsangiz** — `Settings → Secrets and variables → Actions → Variables`
bo'limida `TELEGRAM_CHAT_ID` o'zgaruvchisini qo'shing (masalan `@boshqa_kanal`).
Qo'shilmasa, `@pes_newuz` ishlatiladi.

### Qo'lda ishga tushirish

`Actions → eFootball yangiliklari → Run workflow`:

* **dry_run** — hech narsa yuborilmaydi, faqat qanday post chiqishi ko'rsatiladi. Birinchi sinov uchun shuni ishlating.
* **seed** — hozirgi yangiliklarni post qilmay "yuborilgan" deb belgilaydi (kanalni toza boshlash uchun).

### Mahalliy sinov

```bash
TELEGRAM_CHAT_ID='@pes_newuz' python3 scripts/efootball_news.py --dry-run
```

### Eslatma

* Rejali ishga tushish faqat **asosiy shoxchada** (`main`) ishlaydi — shuning uchun bu o'zgarishlar `main` ga qo'shilishi kerak.
* Post qilinadigan narsa: sarlavha, sana, turkum va rasmiy sahifaga havola. Konami matni to'liq ko'chirilmaydi.
* Konami sahifasining tuzilishi o'zgarsa, skript "birorta yangilik topilmadi" deb xato beradi va Actions'da qizil belgi chiqadi.
