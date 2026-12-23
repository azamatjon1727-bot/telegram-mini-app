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
| `data/queue.json` | Qo'lda yozilgan tayyor postlar navbati — avval shular yuboriladi |
| `data/posted.json` | Qaysi post yuborilganini eslab qoladi (takror bo'lmasligi uchun) |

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

### Qo'lda post yozish

Chiroyli, o'zbekcha, izohli post yozish uchun `data/queue.json` ga element qo'shiladi:

```json
{
  "id": "qisqa-nom",
  "covers": ["6203"],
  "text": "<b>Sarlavha</b>\n\nMatn..."
}
```

* `id` — takrorlanmaydigan nom. Shu nom bo'yicha post bir marta yuboriladi.
* `covers` — shu post qamrab olgan Konami yangiliklari ID si. Bu ID lar
  avtomatik rejimda **qayta post qilinmaydi**, ya'ni kanalda takror bo'lmaydi.
* `text` — Telegram HTML: `<b> <i> <u> <s> <a href> <code> <pre> <blockquote>`.
  Ko'pi bilan 4096 belgi. `&` belgisini `&amp;` deb yozing.

Navbat avtomatik yangiliklardan **oldin** yuboriladi.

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
* Avtomatik rejim faqat sarlavha, sana, turkum va havolani yuboradi — sarlavha inglizcha qoladi.
  O'zbekcha to'liq post kerak bo'lsa, uni `data/queue.json` ga qo'lda yozish kerak.
* Konami matni to'liq ko'chirilmaydi: o'z so'zimiz bilan qisqa bayon va rasmiy sahifaga havola beriladi.
* Konami sahifasining tuzilishi o'zgarsa, skript "birorta yangilik topilmadi" deb xato beradi va Actions'da qizil belgi chiqadi.
