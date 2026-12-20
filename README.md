# Генерируем заставку как в сериале «Локи»

Интерактивный скилл-конструктор для AI-агентов и локального запуска: создаёт киношную заставку с вашим названием и выжигаемой подписью *Production* по мотивам титров сериала **«Локи»**.

Оригинал заставки (YouTube): **https://youtu.be/3QdLGiW4joY**

[![▶ Смотреть оригинальный референс «Локи» (MP4)](assets/examples/posters/loki-original-ref.jpg)](assets/examples/loki-original-ref.mp4)

[▶ Открыть оригинальный референс (MP4)](assets/examples/loki-original-ref.mp4)

---

## Выберите шаблон

В репозиторий объединены **два независимых модуля** от разных моделей. Посмотрите видео-примеры ниже и выберите, по какому шаблону делать вашу заставку.

### 1. ChatGPT Astra 6.3 High — версия `10.2 Timelines`

Буквы на 60 кадрах/с со светлым контрастом, ветвящиеся золотые нити времени с бегущими искрами по краям и тлеющая подпись *Production* с дымом.

[![▶ Смотреть ChatGPT Astra 6.3 High — 10.2 Timelines (MP4)](assets/examples/posters/astra-10.2-timelines.jpg)](assets/examples/astra-10.2-timelines.mp4)

- **[▶ 10.2 Timelines (основной шаблон, MP4)](assets/examples/astra-10.2-timelines.mp4)**
- Дополнительные стили модуля: [▶ 9.1 Stardust (звёзды, MP4)](assets/examples/astra-9.1-stardust.mp4) · [▶ 9.2 Prism (блики на чёрном, MP4)](assets/examples/astra-9.2-prism.mp4)

---

### 2. Gemini Neon High — шаблон `ENIGMAN_Production_red_burn`

Точный 35mm сплит-тон цвет из оригинала, стоп-моушен смена шрифтов в ритме 333 мс, сохранение микродрожания после фиксации, выжигаемая каллиграфическая подпись *Production* (можно менять текст!) с искрами и динамическая громкость музыки (-10% на старте → +10% на входе букв).

[![▶ Смотреть Gemini Neon High — ENIGMAN_Production_red_burn (MP4)](assets/examples/posters/gemini-neon-red-burn.jpg)](assets/examples/gemini-neon-red-burn.mp4)

- **[▶ ENIGMAN_Production_red_burn (`red-burn`, основной шаблон, MP4)](assets/examples/gemini-neon-red-burn.mp4)** — чистый чёрный фон, выразительные буквы, красная выжигаемая подпись с мягким дымком.
- Дополнительные стили модуля:
  - [▶ clean-cinema (`ENIGMAN_Production_clean_cinema`, MP4)](assets/examples/gemini-neon-clean-cinema.mp4) — чистая киношная оптика **Black Pro-Mist 1/4** без дымки и фоновых эффектов.
  - [▶ loki-cosmos (`ENIGMAN_Production_loki_cosmos`, MP4)](assets/examples/gemini-neon-loki-cosmos.mp4) — киношная оптика **Black Pro-Mist 1/4** + статичный космический фон с изумрудно-золотыми нитями Священной линии времени по краям.

---

## Сравнение модулей

| Параметр | 1. ChatGPT Astra 6.3 High | 2. Gemini Neon High |
|---|---|---|
| **Основной шаблон** | `10.2 Timelines` | `red-burn` (`ENIGMAN_Production_red_burn`) |
| **Доп. варианты** | `9.1 Stardust`, `9.2 Prism` | `clean-cinema`, `loki-cosmos` |
| **Разрешение и FPS** | `1920 × 1012`, `60 fps` | `1920 × 1080`, `30 fps` (ритм смены `333 мс`) |
| **Кириллица (RU/UK)** | Да (готовые растровые листы) | Да (автоподбор кириллических шрифтов) |
| **Нижняя подпись** | Готовая *Production* (можно отключить) | По умолчанию *Production* — можно задать любой свой текст |

---

## Как запустить через AI-агента

Передайте этот репозиторий (или ZIP-архив) любому агенту с доступом к Python и FFmpeg и напишите, например:

> Клонируй (или распакуй) `loki-opening-title-generator`, прочитай `SKILL.md`, покажи мне шаблоны и сделай заставку **MYBRAND** по шаблону **Gemini Neon (`red-burn`)** с подписью **Production**.

Или для модуля Astra 6.3:

> Прочитай `SKILL.md` и сделай заставку **MYBRAND** по шаблону **ChatGPT Astra 6.3 (`10.2`)**.

---

## Локальный запуск вручную

Требования: **Python 3.10+**, **FFmpeg** (`libx264` + `aac`) и **ffprobe**.

**Модуль 1 — ChatGPT Astra 6.3 High:**
```bash
python3 -m pip install -r modules/astra-6.3/scripts/requirements.txt
python3 modules/astra-6.3/scripts/render.py --title "ECLIPSE" --version 10.2 --out result_astra
```

**Модуль 2 — Gemini Neon High:**
```bash
python3 -m pip install -r modules/gemini-neon/scripts/requirements.txt
python3 modules/gemini-neon/scripts/render_gemini_neon.py --title "ENIGMAN" --subtitle "Production" --variant red-burn --out result_gemini
```

*Флаг `--preview` в обоих модулях делает быстрый облегчённый ролик 960px, `--audio "track.wav"` подставляет свою музыку, `--silent` убирает звук.*

---

## Что внутри

- `SKILL.md` — единая инструкция для AI-агента с выбором шаблона и командами для обоих модулей.
- `README.md` — это описание с видеопримерами.
- `assets/examples/` — оригинальный референс «Локи» и видеопримеры всех шаблонов обоих модулей.
- `modules/astra-6.3/` — полный офлайн-модуль **ChatGPT Astra 6.3 High** (скрипты, слои, шрифты, рецепт).
- `modules/gemini-neon/` — полный офлайн-модуль **Gemini Neon High** (скрипт, 25 шрифтов, саундтрек, фон Священной линии времени, рецепт).
