# Метаданные LLM-генерации синтетических данных

Файл фиксирует сведения о модели и полный промпт, по которому создавались
синтетические данные для пункта 3 (требование: «необходимо также сохранить
метаданные используемой модели и полный промпт запроса»).

## Метаданные модели

| Параметр | Значение |
|---|---|
| Провайдер | DeepSeek |
| Модель | DeepSeek (`deepseek-flash`) |
| Среда / инструмент | DeepSeek Harness (CLI-агент), рабочая папка `D:\курсач` |
| Дата генерации | 02.12.2026 |
| Назначение | Синтетические данные и SQL-скрипты пункта 3 |
| Температура | Значение по умолчанию среды |
| Seed генератора | `20261203` (см. `generate_data.py`) |
| Воспроизводимость | Полная: скрипт с тем же seed создаёт те же CSV |
| Постобработка | Данные проверены независимым скриптом `validate_data.py` и загрузкой в PostgreSQL 18 |

## Запрос пользователя (дословно)

> нужно сделать третий пункт проекта: запросы для создания и заполнения базы данных, сделай просто, но полностью выполни требования пункта

## Материалы, переданные модели

К запросу прилагались файл требований `Требования к проекту - 1 семестр.docx`
и схемы БД (`Conceptual_schema.png`, `Logical_schema.png`, `Physical_schema.png`).
Ниже — их содержание в том виде, в каком оно вошло в промпт.

### Требования к пункту 3

> **Запросы для создания и заполнения базы.** Тексты запросов должны быть
> зафиксированы в виде SQL-скрипта. Данные должны быть сохранены в файл формата
> csv. Каждая таблица должна быть заполнена не менее чем 50 строками данных.
> Все виды связей, указанных при проектировании, должны быть проиллюстрированы
> данными (например, если сущности связаны как 1 ко многим, то должен быть
> пример экземпляра сущности, которому соответствует несколько экземпляров
> связанной сущности). Допускается использование LLM для создания синтетических
> данных; в этом случае необходимо также сохранить метаданные используемой
> модели и полный промпт запроса. При этом проверяющий может сделать замечания
> к промпту, которые необходимо будет исправить.

### Физическая схема (13 таблиц, PostgreSQL)

| Таблица | Атрибуты (тип, ограничения) |
|---|---|
| Faculty | faculty_id BIGINT PK IDENTITY; name VARCHAR(255) NOT NULL; short_name VARCHAR(50) NOT NULL; created_at TIMESTAMPTZ NOT NULL DEFAULT now() |
| StudentGroup | group_id BIGINT PK IDENTITY; name VARCHAR(50) NOT NULL; enrollment_year SMALLINT NOT NULL CHECK (2000..2100); is_active BOOLEAN NOT NULL DEFAULT false; faculty_id BIGINT FK → Faculty |
| Student | student_id BIGINT PK IDENTITY; name VARCHAR(255) NOT NULL; email VARCHAR(254) NOT NULL UNIQUE; card_number VARCHAR(50) NOT NULL UNIQUE; is_active BOOLEAN NOT NULL DEFAULT true; created_at TIMESTAMPTZ; group_id BIGINT FK → StudentGroup |
| TypeOfAchievement | type_id BIGINT PK IDENTITY; name VARCHAR(255) NOT NULL UNIQUE; description TEXT; is_active BOOLEAN DEFAULT true |
| LevelOfAchievement | level_id BIGINT PK IDENTITY; name VARCHAR(255) NOT NULL UNIQUE; weight_order INTEGER NOT NULL CHECK (>= 0); description TEXT |
| Administrator | admin_id BIGINT PK IDENTITY; name VARCHAR(255) NOT NULL; email VARCHAR(254) NOT NULL UNIQUE; role VARCHAR(50) NOT NULL CHECK (admin/reviewer); is_active BOOLEAN DEFAULT true; created_at TIMESTAMPTZ |
| RatingPeriod | period_id BIGINT PK IDENTITY; title VARCHAR(255) NOT NULL; start_date DATE NOT NULL; end_date DATE NOT NULL CHECK (end_date > start_date); is_closed BOOLEAN DEFAULT false |
| Achievement | achievement_id BIGINT PK IDENTITY; title VARCHAR(255) NOT NULL; organizer VARCHAR(255) NOT NULL; event_date DATE NOT NULL; is_team BOOLEAN DEFAULT false; description TEXT; created_at TIMESTAMPTZ; type_id FK → TypeOfAchievement; level_id FK → LevelOfAchievement |
| ApplicationOfAchievement | application_id BIGINT PK IDENTITY; status VARCHAR(50) NOT NULL DEFAULT 'submitted' CHECK (submitted/in_review/needs_revision/approved/rejected); created_at TIMESTAMPTZ; student_id FK → Student; achievement_id FK → Achievement; period_id FK → RatingPeriod |
| DocEvidence | document_id BIGINT PK IDENTITY; doc_type VARCHAR(100) NOT NULL; file_url TEXT NOT NULL; description TEXT; uploaded_at TIMESTAMPTZ; application_id FK → ApplicationOfAchievement |
| Review | review_id BIGINT PK IDENTITY; decision VARCHAR(50) NOT NULL CHECK (approved/rejected/needs_revision); awarded_points NUMERIC(10,2); comment TEXT; reviewed_at TIMESTAMPTZ; application_id FK → ApplicationOfAchievement; admin_id FK → Administrator |
| StudentRating | rating_id BIGINT PK IDENTITY; total_points NUMERIC(10,2) NOT NULL CHECK (>= 0); rank_position INTEGER CHECK (> 0); student_id FK → Student; period_id FK → RatingPeriod |
| RuleOfScore | rule_id BIGINT PK IDENTITY; points NUMERIC(10,2) NOT NULL CHECK (>= 0); period_id FK → RatingPeriod; type_id FK → TypeOfAchievement; level_id FK → LevelOfAchievement |

## Полный промпт

Ниже — текст задания, переданного модели (пользовательский запрос +
требования и схема из блока выше; в промпте они приведены полностью).

```text
Ты помогаешь студенту выполнить третий обязательный пункт курсового проекта
«Рейтинг достижений студентов»: «Запросы для создания и заполнения базы данных».

Предметная область: студенты подают заявки на подтверждение достижений
(олимпиад, конкурсов, конференций и т. п.), проверяющие рассматривают заявки и
начисляют баллы по правилам, за рейтинговый период (семестр) считается рейтинг
студентов.

СУБД — PostgreSQL. Схема БД (13 таблиц) и все ограничения приведены в
физической схеме проекта; отступать от неё нельзя.

Требования пункта:
1. Все запросы создания БД оформить SQL-скриптом.
2. Данные сохранить в CSV-файлы (по файлу на таблицу).
3. Каждая таблица должна содержать не менее 50 строк.
4. Данные должны иллюстрировать все виды связей из схемы: для связи
   «один ко многим» нужен экземпляр, которому соответствует несколько
   связанных экземпляров; для «многие ко многим» — записи в таблице-связке.
5. Данные синтетические; использовать LLM разрешено при условии сохранения
   метаданных модели и полного промпта.
6. Нужно простое, но полностью соответствующее требованиям решение: скрипт
   создания таблиц, скрипт загрузки CSV, сами CSV и проверка целостности.

Дополнительно: данные должны быть внутренне согласованы — сумма баллов в
рейтинге равна сумме подтверждённых начислений, решение проверки совпадает со
статусом заявки, начисленные баллы соответствуют правилу начисления для
комбинации «период + тип + уровень», места в рейтинге внутри периода не
повторяются, у каждой заявки есть подтверждающий документ.
```

## Что именно сделала модель

1. Спроектировала генератор `generate_data.py`: справочники (факультеты,
   группы, типы и уровни достижений, проверяющие, периоды), затем заявки,
   документы, проверки, правила начисления и рейтинг — в порядке внешних ключей.
2. Сгенерировала CSV в `data/` (13 файлов, 1300 строк) и проверила связи и
   согласованность отдельным скриптом.
3. Написала `01_create_tables.sql`, `02_load_data.sql`, `03_check_data.sql`.
4. Проверила работу скриптов на PostgreSQL 18: создание, загрузка, повторный
   запуск, проверки целостности (0 нарушений), корректность sequence после COPY.

Все ФИО, названия вузов, мероприятий и документов — вымышленные.
