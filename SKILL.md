---
name: loki-opening-title-generator
description: >-
  Create custom opening titles inspired by the Loki TV series using two interchangeable engines:
  1) ChatGPT Astra 6.3 High (10.2 Timelines, 9.1 Stardust, 9.2 Prism) and
  2) Gemini Neon High (red-burn, clean-cinema, loki-cosmos).
  Создать заставку в стиле сериала «Локи» с выбором шаблона (ChatGPT Astra 6.3 High или Gemini Neon High),
  собственным названием и выжигаемой подписью Production.
  Створити заставку у стилі серіалу «Локі» з вибором шаблону (ChatGPT Astra 6.3 High або Gemini Neon High).
---

# Loki Opening Title Generator · Unified Dual-Engine Skill

Скилл объединяет два независимых движка генерации заставок в стиле сериала «Локи»:
1. **ChatGPT Astra 6.3 High** (`modules/astra-6.3/`) — 60 fps рендер с ветвящимися золотыми нитями времени, звёздной пылью и призма-бликами.
2. **Gemini Neon High** (`modules/gemini-neon/`) — киношный 30 fps рендер с оптикой Black Pro-Mist 1/4, 35mm LUT, настраиваемой выжигаемой подписью и статичным фоном Священной линии времени.

## Шаг 1. Показать пользователю видео и дать выбрать шаблон

Если пользователь ещё не указал конкретный движок/шаблон, **сначала покажи ему видео-примеры** из `assets/examples/` (или предложи выбор со ссылками на ролики) и спроси:
1. Какой шаблон выбрать:
   - **1. ChatGPT Astra 6.3 High** — основной пример [`assets/examples/astra-10.2-timelines.mp4`](assets/examples/astra-10.2-timelines.mp4) (`10.2 Timelines`), а также `9.1 Stardust` ([видео](assets/examples/astra-9.1-stardust.mp4)) и `9.2 Prism` ([видео](assets/examples/astra-9.2-prism.mp4)).
   - **2. Gemini Neon High** — основной пример [`assets/examples/gemini-neon-red-burn.mp4`](assets/examples/gemini-neon-red-burn.mp4) (`red-burn` / `ENIGMAN_Production_red_burn`), а также `clean-cinema` ([видео](assets/examples/gemini-neon-clean-cinema.mp4)) и `loki-cosmos` ([видео](assets/examples/gemini-neon-loki-cosmos.mp4)).
2. Какое название вывести крупно (1–18 символов, поддерживаются латиница A–Z, русская и украинская кириллица) и нужна ли нижняя подпись (`Production` по умолчанию; в Gemini Neon текст подписи можно заменить на свой).

Референс оригинальной заставки «Локи» лежит в [`assets/examples/loki-original-ref.mp4`](assets/examples/loki-original-ref.mp4) (YouTube: https://youtu.be/3QdLGiW4joY).

## Шаг 2. Запуск выбранного модуля

Распакуй архив целиком и перейди в папку с этим `SKILL.md`. Убедись, что установлены `Python 3.10+`, `ffmpeg` (с `libx264` и `aac`) и `ffprobe`.

### Вариант 1: ChatGPT Astra 6.3 High

Установка зависимостей (если отсутствуют):
```bash
python3 -m pip install -r modules/astra-6.3/scripts/requirements.txt
```

Запуск (версии: `10.2`, `9.1`, `9.2` или `all`):
```bash
python3 modules/astra-6.3/scripts/render.py --title "ECLIPSE" --version 10.2 --out result_astra
```

Дополнительные флаги Astra 6.3:
- `--preview` — быстрый рендер 960×506
- `--silent` — без звука
- `--audio "music.wav"` — своя музыкальная дорожка
- `--no-signature` — скрыть подпись *Production*

Подробный рецепт: [`modules/astra-6.3/references/recipe.md`](modules/astra-6.3/references/recipe.md).

### Вариант 2: Gemini Neon High

Установка зависимостей (если отсутствуют):
```bash
python3 -m pip install -r modules/gemini-neon/scripts/requirements.txt
```

Запуск (варианты: `red-burn`, `clean-cinema`, `loki-cosmos` или `all`):
```bash
python3 modules/gemini-neon/scripts/render_gemini_neon.py --title "ENIGMAN" --subtitle "Production" --variant red-burn --out result_gemini
```

Примеры всех стилей Gemini Neon:
```bash
# Базовый шаблон с выжигаемой красной подписью и лёгким дымком (ENIGMAN_Production_red_burn)
python3 modules/gemini-neon/scripts/render_gemini_neon.py --title "ENIGMAN" --variant red-burn --out result_gemini

# Чистая киношная версия Black Pro-Mist 1/4 на чёрном фоне
python3 modules/gemini-neon/scripts/render_gemini_neon.py --title "ENIGMAN" --variant clean-cinema --out result_gemini

# Киношная версия со статичным фоном Священной линии времени Локи
python3 modules/gemini-neon/scripts/render_gemini_neon.py --title "ENIGMAN" --variant loki-cosmos --out result_gemini

# Сразу все 3 варианта со своей подписью
python3 modules/gemini-neon/scripts/render_gemini_neon.py --title "ОРБІТА" --subtitle "Studio" --variant all --out result_gemini
```

Дополнительные флаги Gemini Neon High:
- `--subtitle "Текст"` — свой текст нижней выжигаемой подписи (по умолчанию `Production`)
- `--no-subtitle` — без нижней подписи
- `--preview` — быстрый рендер 960×540
- `--silent` — без звука
- `--audio "music.wav"` — своя музыкальная дорожка (с автоматической динамикой -10% → +10%)

Подробный рецепт: [`modules/gemini-neon/references/gemini-neon-recipe.md`](modules/gemini-neon/references/gemini-neon-recipe.md).

## Шаг 3. Проверка и передача результата

- Дождись встроенной проверки `ffprobe` (длительность ~23,4 с, H.264 + AAC).
- Проверь 2–3 контрольных кадра (например, на 5 с, 14 с и 17,5 с), чтобы убедиться, что все буквы и подпись читаются чисто.
- Передай пользователю готовый `.mp4` (или ZIP, если собиралось несколько версий), не прикладывая временные файлы и локальные пути.
