-- ============================================================================
--  Проект: «Рейтинг достижений студентов»
--  Пункт 3. Проверка полноты и целостности загруженных данных
--
--  Запуск после 01_create_tables.sql и 02_load_data.sql:
--      psql -U postgres -d students_rating -f base_part/03_create_and_fill_db/03_check_data.sql
--
--  Все проверки целостности должны вернуть 0 нарушений.
-- ============================================================================

-- ----------------------------------------------------------------------------
-- 1. Количество строк в таблицах (требование пункта: не менее 50 в каждой)
-- ----------------------------------------------------------------------------
WITH counts AS (
    SELECT 1 AS ord, 'faculty'                     AS table_name, COUNT(*) AS rows FROM faculty
    UNION ALL SELECT 2, 'student_group',                   COUNT(*) FROM student_group
    UNION ALL SELECT 3, 'student',                         COUNT(*) FROM student
    UNION ALL SELECT 4, 'type_of_achievement',             COUNT(*) FROM type_of_achievement
    UNION ALL SELECT 5, 'level_of_achievement',            COUNT(*) FROM level_of_achievement
    UNION ALL SELECT 6, 'administrator',                   COUNT(*) FROM administrator
    UNION ALL SELECT 7, 'rating_period',                   COUNT(*) FROM rating_period
    UNION ALL SELECT 8, 'achievement',                     COUNT(*) FROM achievement
    UNION ALL SELECT 9, 'application_of_achievement',      COUNT(*) FROM application_of_achievement
    UNION ALL SELECT 10, 'doc_evidence',                   COUNT(*) FROM doc_evidence
    UNION ALL SELECT 11, 'review',                         COUNT(*) FROM review
    UNION ALL SELECT 12, 'student_rating',                 COUNT(*) FROM student_rating
    UNION ALL SELECT 13, 'rule_of_score',                  COUNT(*) FROM rule_of_score
)
SELECT table_name,
       rows,
       CASE WHEN rows >= 50 THEN 'OK' ELSE 'меньше 50' END AS requirement
FROM counts
ORDER BY ord;

-- ----------------------------------------------------------------------------
-- 2. Ссылочная целостность (все значения должны быть 0)
-- ----------------------------------------------------------------------------
SELECT 'студент без группы'                  AS check_name, COUNT(*) AS violations
FROM student s
WHERE NOT EXISTS (SELECT 1 FROM student_group g WHERE g.group_id = s.group_id)
UNION ALL
SELECT 'заявка без студента', COUNT(*)
FROM application_of_achievement a
WHERE NOT EXISTS (SELECT 1 FROM student s WHERE s.student_id = a.student_id)
UNION ALL
SELECT 'заявка без достижения', COUNT(*)
FROM application_of_achievement a
WHERE NOT EXISTS (SELECT 1 FROM achievement h WHERE h.achievement_id = a.achievement_id)
UNION ALL
SELECT 'заявка без периода', COUNT(*)
FROM application_of_achievement a
WHERE NOT EXISTS (SELECT 1 FROM rating_period p WHERE p.period_id = a.period_id)
UNION ALL
SELECT 'документ без заявки', COUNT(*)
FROM doc_evidence d
WHERE NOT EXISTS (SELECT 1 FROM application_of_achievement a
                  WHERE a.application_id = d.application_id)
UNION ALL
SELECT 'проверка без заявки', COUNT(*)
FROM review r
WHERE NOT EXISTS (SELECT 1 FROM application_of_achievement a
                  WHERE a.application_id = r.application_id)
UNION ALL
SELECT 'проверка без администратора', COUNT(*)
FROM review r
WHERE NOT EXISTS (SELECT 1 FROM administrator ad WHERE ad.admin_id = r.admin_id)
UNION ALL
SELECT 'рейтинг без студента', COUNT(*)
FROM student_rating sr
WHERE NOT EXISTS (SELECT 1 FROM student s WHERE s.student_id = sr.student_id)
UNION ALL
SELECT 'рейтинг без периода', COUNT(*)
FROM student_rating sr
WHERE NOT EXISTS (SELECT 1 FROM rating_period p WHERE p.period_id = sr.period_id)
UNION ALL
SELECT 'правило без периода/типа/уровня', COUNT(*)
FROM rule_of_score rs
WHERE NOT EXISTS (SELECT 1 FROM rating_period p WHERE p.period_id = rs.period_id)
   OR NOT EXISTS (SELECT 1 FROM type_of_achievement t WHERE t.type_id = rs.type_id)
   OR NOT EXISTS (SELECT 1 FROM level_of_achievement l WHERE l.level_id = rs.level_id);

-- ----------------------------------------------------------------------------
-- 3. Согласованность бизнес-данных (все значения должны быть 0)
-- ----------------------------------------------------------------------------
-- 3.1. Решение проверки совпадает со статусом заявки
SELECT 'решение проверки не совпадает со статусом заявки' AS check_name,
       COUNT(*) AS violations
FROM review r
JOIN application_of_achievement a ON a.application_id = r.application_id
WHERE r.decision <> a.status
UNION ALL
-- 3.2. Баллы рейтинга равны сумме подтверждённых начислений
SELECT 'баллы рейтинга не совпадают с суммой подтверждённых заявок', COUNT(*)
FROM student_rating sr
WHERE sr.total_points <> (
    SELECT COALESCE(SUM(v.awarded_points), 0)
    FROM review v
    JOIN application_of_achievement a ON a.application_id = v.application_id
    WHERE v.decision = 'approved'
      AND a.student_id = sr.student_id
      AND a.period_id = sr.period_id)
UNION ALL
-- 3.3. Начисленные баллы совпадают с правилом начисления
SELECT 'баллы не совпадают с правилом начисления', COUNT(*)
FROM review v
JOIN application_of_achievement a ON a.application_id = v.application_id
JOIN achievement h ON h.achievement_id = a.achievement_id
LEFT JOIN rule_of_score rs
       ON rs.period_id = a.period_id
      AND rs.type_id = h.type_id
      AND rs.level_id = h.level_id
WHERE v.decision = 'approved'
  AND (rs.rule_id IS NULL OR v.awarded_points <> rs.points)
UNION ALL
-- 3.4. Места в рейтинге внутри периода не повторяются
SELECT 'повторяющиеся места в рейтинге периода', COUNT(*)
FROM (SELECT period_id, rank_position
      FROM student_rating
      GROUP BY period_id, rank_position
      HAVING COUNT(*) > 1) duplicates
UNION ALL
-- 3.5. У каждой подтверждённой заявки есть проверка и хотя бы один документ
SELECT 'подтверждённая заявка без проверки', COUNT(*)
FROM application_of_achievement a
WHERE a.status = 'approved'
  AND NOT EXISTS (SELECT 1 FROM review r WHERE r.application_id = a.application_id)
UNION ALL
SELECT 'заявка без подтверждающего документа', COUNT(*)
FROM application_of_achievement a
WHERE NOT EXISTS (SELECT 1 FROM doc_evidence d WHERE d.application_id = a.application_id);
