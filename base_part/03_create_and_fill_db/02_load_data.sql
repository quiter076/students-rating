-- ============================================================================
--  Проект: «Рейтинг достижений студентов»
--  Пункт 3. Запросы для заполнения базы данных
--
--  Данные лежат в ./data/*.csv и загружаются командой \copy — она читает
--  файлы на стороне клиента, поэтому путь задаётся относительно текущего
--  каталога psql. Запускать скрипт ИЗ КОРНЯ репозитория:
--
--      psql -U postgres -d students_rating -f base_part/03_create_and_fill_db/02_load_data.sql
--
--  Порядок загрузки соответствует порядку внешних ключей.
--  Во всех файлах первая строка — заголовок с именами столбцов.
--  Пустое неэкранированное поле (NULL '') читается как NULL.
-- ============================================================================

\set ON_ERROR_STOP on

-- Файлы data/*.csv записаны в UTF-8. Кодировка клиента задаётся явно, иначе
-- psql на Windows берёт её из консоли (например, WIN1251) и \copy не может
-- прочитать кириллицу из CSV.
\encoding UTF8

BEGIN;

-- 1. Факультеты (54 строки)
\copy faculty (faculty_id, name, short_name, created_at) FROM 'data/faculty.csv' WITH (FORMAT csv, HEADER true, NULL '')

-- 2. Учебные группы (60 строк)
\copy student_group (group_id, name, enrollment_year, is_active, faculty_id) FROM 'data/student_group.csv' WITH (FORMAT csv, HEADER true, NULL '')

-- 3. Студенты (120 строк)
\copy student (student_id, name, email, card_number, is_active, created_at, group_id) FROM 'data/student.csv' WITH (FORMAT csv, HEADER true, NULL '')

-- 4. Типы достижений (50 строк)
\copy type_of_achievement (type_id, name, description, is_active) FROM 'data/type_of_achievement.csv' WITH (FORMAT csv, HEADER true, NULL '')

-- 5. Уровни достижений (50 строк)
\copy level_of_achievement (level_id, name, weight_order, description) FROM 'data/level_of_achievement.csv' WITH (FORMAT csv, HEADER true, NULL '')

-- 6. Администраторы (50 строк)
\copy administrator (admin_id, name, email, role, is_active, created_at) FROM 'data/administrator.csv' WITH (FORMAT csv, HEADER true, NULL '')

-- 7. Рейтинговые периоды (50 строк)
\copy rating_period (period_id, title, start_date, end_date, is_closed) FROM 'data/rating_period.csv' WITH (FORMAT csv, HEADER true, NULL '')

-- 8. Достижения (60 строк)
\copy achievement (achievement_id, title, organizer, event_date, is_team, description, created_at, type_id, level_id) FROM 'data/achievement.csv' WITH (FORMAT csv, HEADER true, NULL '')

-- 9. Заявки на достижение (180 строк)
\copy application_of_achievement (application_id, status, created_at, student_id, achievement_id, period_id) FROM 'data/application_of_achievement.csv' WITH (FORMAT csv, HEADER true, NULL '')

-- 10. Подтверждающие документы (256 строк)
\copy doc_evidence (document_id, doc_type, file_url, description, uploaded_at, application_id) FROM 'data/doc_evidence.csv' WITH (FORMAT csv, HEADER true, NULL '')

-- 11. Проверки заявок (173 строки)
\copy review (review_id, decision, awarded_points, comment, reviewed_at, application_id, admin_id) FROM 'data/review.csv' WITH (FORMAT csv, HEADER true, NULL '')

-- 12. Правила начисления баллов (97 строк)
\copy rule_of_score (rule_id, points, period_id, type_id, level_id) FROM 'data/rule_of_score.csv' WITH (FORMAT csv, HEADER true, NULL '')

-- 13. Рейтинг студентов (100 строк)
\copy student_rating (rating_id, total_points, rank_position, student_id, period_id) FROM 'data/student_rating.csv' WITH (FORMAT csv, HEADER true, NULL '')

-- ----------------------------------------------------------------------------
-- COPY вставляет явные значения идентификаторов, но не двигает связанные
-- последовательности. Выставляем их на максимальный загруженный id, иначе
-- первый же INSERT получит ошибку дублирования первичного ключа.
-- ----------------------------------------------------------------------------
SELECT setval(pg_get_serial_sequence('faculty', 'faculty_id'), (SELECT MAX(faculty_id) FROM faculty));
SELECT setval(pg_get_serial_sequence('student_group', 'group_id'), (SELECT MAX(group_id) FROM student_group));
SELECT setval(pg_get_serial_sequence('student', 'student_id'), (SELECT MAX(student_id) FROM student));
SELECT setval(pg_get_serial_sequence('type_of_achievement', 'type_id'), (SELECT MAX(type_id) FROM type_of_achievement));
SELECT setval(pg_get_serial_sequence('level_of_achievement', 'level_id'), (SELECT MAX(level_id) FROM level_of_achievement));
SELECT setval(pg_get_serial_sequence('administrator', 'admin_id'), (SELECT MAX(admin_id) FROM administrator));
SELECT setval(pg_get_serial_sequence('rating_period', 'period_id'), (SELECT MAX(period_id) FROM rating_period));
SELECT setval(pg_get_serial_sequence('achievement', 'achievement_id'), (SELECT MAX(achievement_id) FROM achievement));
SELECT setval(pg_get_serial_sequence('application_of_achievement', 'application_id'), (SELECT MAX(application_id) FROM application_of_achievement));
SELECT setval(pg_get_serial_sequence('doc_evidence', 'document_id'), (SELECT MAX(document_id) FROM doc_evidence));
SELECT setval(pg_get_serial_sequence('review', 'review_id'), (SELECT MAX(review_id) FROM review));
SELECT setval(pg_get_serial_sequence('rule_of_score', 'rule_id'), (SELECT MAX(rule_id) FROM rule_of_score));
SELECT setval(pg_get_serial_sequence('student_rating', 'rating_id'), (SELECT MAX(rating_id) FROM student_rating));

COMMIT;

ANALYZE;
