# 🔒 Данные о себе (по желанию)

Самое интересное исследование — про **себя**. Эта папка **не загружается в облако** (см. `.gitignore`):
клади сюда свои файлы спокойно. В отчёт попадают только выводы и графики, не сырые данные.

> Перед тем как показывать отчёт другим, убедись, что в нём нет чужих имён, адресов и переписки.

---

## Вариант 1. Дневник на 2 недели (работает у всех)
Создай таблицу в Excel или Google Таблицах и каждый вечер заполняй одну строку:

| date | sleep_hours | screen_minutes | steps | homework_minutes | mood_1_5 | grade |
|---|---|---|---|---|---|---|
| 2026-12-01 | 8.5 | 190 | 6200 | 45 | 4 | 5 |

- **Экранное время:** Android — Настройки → Цифровое благополучие; iPhone — Настройки → Экранное время.
- **Шаги:** приложение «Здоровье» / Google Fit / фитнес-браслет.
- Сохрани как **CSV (UTF-8)** в эту папку: `my_data/diary.csv`.

Вопросы-идеи: связан ли сон с настроением? В какие дни больше экранного времени? Что общего у дней с хорошими оценками?
```python
diary = pd.read_csv('../my_data/diary.csv')
diary[['sleep_hours', 'screen_minutes', 'mood_1_5']].corr()
```

## Вариант 2. История браузера (Chrome или Яндекс Браузер)
Браузер хранит историю в файле-базе SQLite. Его можно прочитать pandas.
1. **Закрой браузер** (иначе файл заблокирован).
2. Скопируй файл `History` в `my_data/`:
   - Chrome: `%LOCALAPPDATA%\Google\Chrome\User Data\Default\History`
   - Яндекс Браузер: `%LOCALAPPDATA%\Yandex\YandexBrowser\User Data\Default\History`
   (вставь путь в адресную строку проводника).
3. Прочитай:
```python
import sqlite3
con = sqlite3.connect('../my_data/History')
visits = pd.read_sql('SELECT url, title, visit_count, last_visit_time FROM urls', con)
# время хранится в микросекундах с 1601 года:
visits['when'] = pd.to_datetime(visits['last_visit_time'] - 11644473600000000, unit='us')
visits['site'] = visits['url'].str.split('/').str[2]
visits['site'].value_counts().head(15)
```
Вопросы-идеи: какие 10 сайтов я открываю чаще всего? В какое время суток я больше в интернете?

> На школьном компьютере это будет история школьного браузера — интереснее делать дома.

## Вариант 3. История YouTube (если есть аккаунт Google)
1. takeout.google.com → «Отменить выбор» → отметь только **YouTube** → «Все данные YouTube» → оставь **история**.
2. Формат истории — **JSON**. Создай экспорт, скачай архив, достань `watch-history.json` в `my_data/`.
```python
yt = pd.read_json('../my_data/watch-history.json')
yt['time'] = pd.to_datetime(yt['time'], format='ISO8601')
yt['channel'] = yt['subtitles'].str[0].str['name']
yt['channel'].value_counts().head(10)
```

## Вариант 4. Игровая статистика
- **Шахматы:** lichess.org → профиль → «Экспорт партий» (файл PGN) или открытый API `lichess.org/api/games/user/НИК` — с учителем.
- **Steam:** список игр и часов можно скопировать со страницы профиля → в таблицу вручную (20–30 игр хватит).
- Любая игра со статистикой в профиле: перепиши 20–50 строк в таблицу — это тоже данные.
