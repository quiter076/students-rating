# Пункт 3. Запросы для создания и заполнения базы данных

Предметная область — **«Рейтинг достижений студентов»**: студенты подают заявки
на подтверждение достижений (олимпиад, конкурсов, конференций и т. д.),
проверяющие начисляют баллы, за период считается рейтинг студентов.

СУБД — **PostgreSQL** (скрипты проверены на PostgreSQL 18, требуют версии 14+:
используются `GENERATED ALWAYS AS IDENTITY` и `\copy`).

## Состав каталога

| Файл | Назначение |
|---|---|
| `01_create_tables.sql` | Создание 13 таблиц со всеми ограничениями физической модели |
| `02_load_data.sql` | Загрузка данных из `../../data/*.csv` командой `\copy` |
| `03_check_data.sql` | Проверка количества строк и целостности загруженных данных |
| `generate_data.py` | Генератор синтетических данных (создаёт CSV, фиксированный seed) |
| `validate_data.py` | Проверка CSV без подключения к БД (связи, суммы, дубли) |

Данные лежат в каталоге `../../data` — так требует предполагаемая структура
репозитория (`./data` — данные для загрузки в БД).

## Как развернуть базу

```bash
# 1. Создать базу
createdb -U postgres students_rating

# 2. Создать таблицы (запускать можно из любого каталога)
psql -U postgres -d students_rating -f base_part/03_create_and_fill_db/01_create_tables.sql

# 3. Загрузить данные — ТОЛЬКО из корня репозитория:
#    \copy читает файлы на клиенте, пути заданы относительно текущего каталога psql
psql -U postgres -d students_rating -f base_part/03_create_and_fill_db/02_load_data.sql

# 4. Проверить результат
psql -U postgres -d students_rating -f base_part/03_create_and_fill_db/03_check_data.sql
```

Скрипт `02_load_data.sql` после загрузки выставляет последовательности
identity-столбцов на максимальные id (`setval`), поэтому следующие `INSERT`
получают корректные номера (проверено: после загрузки новый факультет получает
`faculty_id = 55`). Оба скрипта можно запускать повторно: `01` пересоздаёт
таблицы (`DROP ... CASCADE`), `02` загружает данные заново.

### Если запускаете из VS Code

Расширение PostgreSQL выполняет скрипт внутри собственной транзакции, поэтому
`BEGIN` в начале файла даёт предупреждение «транзакция уже выполняется», а
`DROP TABLE IF EXISTS` — «таблица ... не существует, пропускается». На пустой
базе это нормально: скрипт доходит до создания 13 таблиц и `COMMIT`.

А вот `02_load_data.sql` из расширения запускать нельзя: `\copy` — команда
клиента `psql`, расширение отправляет текст на сервер и получит синтаксическую
ошибку. Загрузку и проверку выполняйте в терминале VS Code.

Терминал по умолчанию в VS Code — **cmd**, синтаксис PowerShell (`$env:Path`)
там не работает:

```cmd
set "PATH=C:\Program Files\PostgreSQL\18\bin;%PATH%"
cd /d D:\курсач
createdb -U postgres students_rating
psql -U postgres -d students_rating -f base_part\03_create_and_fill_db\01_create_tables.sql
psql -U postgres -d students_rating -f base_part\03_create_and_fill_db\02_load_data.sql
psql -U postgres -d students_rating -f base_part\03_create_and_fill_db\03_check_data.sql
```

В PowerShell те же команды, но путь добавляется иначе:

```powershell
$env:Path = 'C:\Program Files\PostgreSQL\18\bin;' + $env:Path
cd D:\курсач
createdb -U postgres students_rating
psql -U postgres -d students_rating -f base_part\03_create_and_fill_db\01_create_tables.sql
psql -U postgres -d students_rating -f base_part\03_create_and_fill_db\02_load_data.sql
psql -U postgres -d students_rating -f base_part\03_create_and_fill_db\03_check_data.sql
```

Кодировка: CSV-файлы в UTF-8, а psql на Windows берёт клиентскую кодировку
из консоли (часто WIN1251). Поэтому `02_load_data.sql` начинается с
`\encoding UTF8` — без этой команды `\copy` падает с ошибкой
«для символа с последовательностью байт 0x98 из кодировки "WIN1251" нет
эквивалента в "UTF8"». Если запускаете `03_check_data.sql`, который печатает
русские подписи, можно заранее выполнить `set PGCLIENTENCODING=UTF8` — на
загрузку это уже не влияет, только на вывод.

Служебные сообщения psql вроде «(1 строка)» могут выглядеть абракадаброй
(«1 ёЁйюь»): это консоль печатает UTF-8 как cp866. На данные не влияет;
лечится командой `chcp 65001` перед запуском psql.

## Выполнение требований пункта

| Требование | Как выполнено |
|---|---|
| Тексты запросов зафиксированы в виде SQL-скрипта | `01_create_tables.sql` (DDL) и `02_load_data.sql` (загрузка) |
| Данные сохранены в файл формата CSV | 13 файлов в `../../data`, по одному на таблицу |
| Каждая таблица заполнена не менее чем 50 строками | Минимум 50 строк в каждой таблице, всего 1300 строк; проверяется запросом в `03_check_data.sql` |
| Все виды связей проиллюстрированы данными | Связи 1:M и M:N (через таблицы-связки) — конкретные примеры ниже |
| Данные для БД созданы с помощью LLM | Модель, дата и полный промпт — в `../../prompts/llm_data_prompt.md` |

## Таблицы и соответствие физической схеме

Имена таблиц в БД записаны в нижнем регистре: PostgreSQL без кавычек приводит
идентификаторы к нижнему регистру, поэтому `StudentGroup` в скрипте стало бы
`studentgroup`. Соответствие физической схеме:

| Физическая схема | Таблица в БД | Строк |
|---|---|---|
| Faculty | `faculty` | 54 |
| StudentGroup | `student_group` | 60 |
| Student | `student` | 120 |
| TypeOfAchievement | `type_of_achievement` | 50 |
| LevelOfAchievement | `level_of_achievement` | 50 |
| Administrator | `administrator` | 50 |
| RatingPeriod | `rating_period` | 50 |
| Achievement | `achievement` | 60 |
| ApplicationOfAchievement | `application_of_achievement` | 180 |
| DocEvidence | `doc_evidence` | 256 |
| Review | `review` | 173 |
| StudentRating | `student_rating` | 100 |
| RuleOfScore | `rule_of_score` | 97 |
| **Итого** | | **1300** |

## Ограничения целостности

В `01_create_tables.sql` у всех ограничений заданы имена (`pk_*`, `fk_*`,
`uq_*`, `ck_*`), чтобы их было удобно называть на защите.

* **Первичные ключи** — во всех 13 таблицах (identity-столбцы `BIGINT`).
* **Внешние ключи** — 15 штук, повторяют все связи физической схемы:
  `student_group → faculty`, `student → student_group`, `achievement → type_of_achievement`,
  `achievement → level_of_achievement`, `application_of_achievement → student | achievement | rating_period`,
  `doc_evidence → application_of_achievement`, `review → application_of_achievement | administrator`,
  `student_rating → student | rating_period`, `rule_of_score → rating_period | type_of_achievement | level_of_achievement`.
* **UNIQUE** — естественные ключи: `student.email`, `student.card_number`,
  `type_of_achievement.name`, `level_of_achievement.name`, `administrator.email`.
  Дополнительно добавлены два уникальных ограничения, которых нет на физической
  схеме, но без которых модель противоречива: `student_rating (student_id, period_id)`
  — у студента не может быть двух рейтингов за один период, и
  `rule_of_score (period_id, type_id, level_id)` — правило начисления одно на
  комбинацию «период + тип + уровень». Данные этим ограничениям удовлетворяют.
* **CHECK** — `enrollment_year BETWEEN 2000 AND 2100`, `role IN ('admin','reviewer')`,
  `end_date > start_date`, `status IN ('submitted','in_review','needs_revision','approved','rejected')`,
  `decision IN ('approved','rejected','needs_revision')`, неотрицательные баллы,
  `weight_order >= 0`, `rank_position > 0`, а также согласованность проверки:
  баллы заполнены только при решении `approved` и пусты в остальных случаях.

## Связи, проиллюстрированные данными

Связей «один к одному» в модели нет — используются «один ко многим» и
«многие ко многим» (через таблицы-связки).

**Один ко многим:**

| Связь | Пример в данных |
|---|---|
| Факультет → учебные группы | факультет 1 (`ФПМиИ`) — группы 1 и 55; максимум 2 группы у факультета |
| Учебная группа → студенты | группа 1 `ФПМиИ-19-1` — 8 студентов (id 1–8); максимум 8 в группе |
| Студент → заявки | студент 1 — 5 заявок; максимум 7 заявок у одного студента |
| Достижение → заявки | достижение 1 — 14 заявок от разных студентов |
| Период → заявки | период 50 (осенний семестр 2026/2027) — 28 заявок |
| Заявка → документы | заявка 1 — 3 документа (диплом, сертификат, протокол); у остальных 1–2 |
| Администратор → проверки | один проверяющий рассмотрел до 9 заявок |

**Многие ко многим (разрешены через таблицы-связки):**

| Связь | Через таблицу | Записей |
|---|---|---|
| Студент ↔ рейтинговый период | `student_rating` | 100 |
| Студент ↔ достижение | `application_of_achievement` | 180 |

В данных 12 периодов с посчитанным рейтингом (последние 12 семестров) и
31 студент без заявок — это нормально для предметной области: не каждый студент
участвует в мероприятиях.

## Согласованность данных

Данные не просто «случайные строки», а согласованы между таблицами
(проверяется запросами 3.1–3.6 в `03_check_data.sql`, все возвращают 0 нарушений):

* сумма `student_rating.total_points` равна сумме `review.awarded_points` по
  подтверждённым заявкам этого студента в этом периоде;
* `review.decision` совпадает со статусом заявки;
* начисленные баллы равны баллам правила `rule_of_score` для комбинации
  «период + тип + уровень» достижения;
* места в рейтинге внутри периода не повторяются;
* у каждой заявки есть хотя бы один подтверждающий документ.

## Синтетические данные и LLM

Все данные синтетические: ФИО, названия вузов и мероприятий вымышлены,
совпадения случайны. Они сгенерированы скриптом `generate_data.py`
(seed `20261203`, поэтому результат воспроизводим) с помощью LLM.

* Модель: **DeepSeek** (идентификатор `deepseek-flash`), среда DeepSeek Harness,
  дата генерации 02.12.2026.
* Полный промпт и параметры генерации: `../../prompts/llm_data_prompt.md`.

Перегенерировать данные (нужен только Python 3.8+, внешних библиотек нет):

```bash
python base_part/03_create_and_fill_db/generate_data.py
python base_part/03_create_and_fill_db/validate_data.py
```
