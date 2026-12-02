-- ============================================================================
--  Проект: «Рейтинг достижений студентов»
--  Пункт 3. Запросы для создания базы данных
--  СУБД: PostgreSQL 14+
--
--  Скрипт создаёт 13 таблиц схемы public со всеми ограничениями физической
--  модели: первичные и внешние ключи, NOT NULL, UNIQUE, CHECK.
--
--  Имена таблиц записаны в нижнем регистре (snake_case): PostgreSQL без
--  кавычек приводит идентификаторы к нижнему регистру, поэтому
--  Faculty -> faculty, StudentGroup -> student_group и т. д.
--  Соответствие физической схеме описано в README.md.
--
--  Запуск (база должна быть создана заранее):
--      createdb -U postgres students_rating
--      psql -U postgres -d students_rating -f 01_create_tables.sql
-- ============================================================================

BEGIN;

DROP TABLE IF EXISTS review                   CASCADE;
DROP TABLE IF EXISTS doc_evidence             CASCADE;
DROP TABLE IF EXISTS student_rating           CASCADE;
DROP TABLE IF EXISTS rule_of_score            CASCADE;
DROP TABLE IF EXISTS application_of_achievement CASCADE;
DROP TABLE IF EXISTS achievement              CASCADE;
DROP TABLE IF EXISTS student                  CASCADE;
DROP TABLE IF EXISTS student_group            CASCADE;
DROP TABLE IF EXISTS faculty                  CASCADE;
DROP TABLE IF EXISTS rating_period            CASCADE;
DROP TABLE IF EXISTS level_of_achievement     CASCADE;
DROP TABLE IF EXISTS type_of_achievement      CASCADE;
DROP TABLE IF EXISTS administrator            CASCADE;

-- ----------------------------------------------------------------------------
-- 1. Факультет
-- ----------------------------------------------------------------------------
CREATE TABLE faculty (
    faculty_id BIGINT       GENERATED ALWAYS AS IDENTITY,
    name       VARCHAR(255) NOT NULL,
    short_name VARCHAR(50)  NOT NULL,
    created_at TIMESTAMPTZ  NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT pk_faculty PRIMARY KEY (faculty_id)
);

COMMENT ON TABLE faculty IS 'Факультет: справочник факультетов';

-- ----------------------------------------------------------------------------
-- 2. Учебная группа
-- ----------------------------------------------------------------------------
CREATE TABLE student_group (
    group_id        BIGINT      GENERATED ALWAYS AS IDENTITY,
    name            VARCHAR(50) NOT NULL,
    enrollment_year SMALLINT    NOT NULL,
    is_active       BOOLEAN     NOT NULL DEFAULT FALSE,
    faculty_id      BIGINT      NOT NULL,
    CONSTRAINT pk_student_group PRIMARY KEY (group_id),
    CONSTRAINT ck_student_group_enrollment_year
        CHECK (enrollment_year BETWEEN 2000 AND 2100),
    CONSTRAINT fk_student_group_faculty
        FOREIGN KEY (faculty_id) REFERENCES faculty (faculty_id)
);

COMMENT ON TABLE student_group IS 'Учебная группа: группа студентов одного факультета';

-- ----------------------------------------------------------------------------
-- 3. Студент
-- ----------------------------------------------------------------------------
CREATE TABLE student (
    student_id  BIGINT       GENERATED ALWAYS AS IDENTITY,
    name        VARCHAR(255) NOT NULL,
    email       VARCHAR(254) NOT NULL,
    card_number VARCHAR(50)  NOT NULL,
    is_active   BOOLEAN      NOT NULL DEFAULT TRUE,
    created_at  TIMESTAMPTZ  NOT NULL DEFAULT CURRENT_TIMESTAMP,
    group_id    BIGINT       NOT NULL,
    CONSTRAINT pk_student PRIMARY KEY (student_id),
    CONSTRAINT uq_student_email UNIQUE (email),
    CONSTRAINT uq_student_card_number UNIQUE (card_number),
    CONSTRAINT fk_student_group
        FOREIGN KEY (group_id) REFERENCES student_group (group_id)
);

COMMENT ON TABLE student IS 'Студент: обучающийся, подающий заявки на достижения';

-- ----------------------------------------------------------------------------
-- 4. Тип достижения
-- ----------------------------------------------------------------------------
CREATE TABLE type_of_achievement (
    type_id     BIGINT       GENERATED ALWAYS AS IDENTITY,
    name        VARCHAR(255) NOT NULL,
    description TEXT,
    is_active   BOOLEAN      NOT NULL DEFAULT TRUE,
    CONSTRAINT pk_type_of_achievement PRIMARY KEY (type_id),
    CONSTRAINT uq_type_of_achievement_name UNIQUE (name)
);

COMMENT ON TABLE type_of_achievement IS 'Тип достижения: олимпиада, конкурс, конференция и т. п.';

-- ----------------------------------------------------------------------------
-- 5. Уровень достижения
-- ----------------------------------------------------------------------------
CREATE TABLE level_of_achievement (
    level_id     BIGINT       GENERATED ALWAYS AS IDENTITY,
    name         VARCHAR(255) NOT NULL,
    weight_order INTEGER      NOT NULL,
    description  TEXT,
    CONSTRAINT pk_level_of_achievement PRIMARY KEY (level_id),
    CONSTRAINT uq_level_of_achievement_name UNIQUE (name),
    CONSTRAINT ck_level_of_achievement_weight_order CHECK (weight_order >= 0)
);

COMMENT ON TABLE level_of_achievement IS 'Уровень достижения: чем больше weight_order, тем выше уровень';

-- ----------------------------------------------------------------------------
-- 6. Администратор (в роли проверяющего)
-- ----------------------------------------------------------------------------
CREATE TABLE administrator (
    admin_id   BIGINT       GENERATED ALWAYS AS IDENTITY,
    name       VARCHAR(255) NOT NULL,
    email      VARCHAR(254) NOT NULL,
    role       VARCHAR(50)  NOT NULL,
    is_active  BOOLEAN      NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ  NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT pk_administrator PRIMARY KEY (admin_id),
    CONSTRAINT uq_administrator_email UNIQUE (email),
    CONSTRAINT ck_administrator_role CHECK (role IN ('admin', 'reviewer'))
);

COMMENT ON TABLE administrator IS 'Администратор: сотрудник, проверяющий заявки';

-- ----------------------------------------------------------------------------
-- 7. Рейтинговый период
-- ----------------------------------------------------------------------------
CREATE TABLE rating_period (
    period_id  BIGINT       GENERATED ALWAYS AS IDENTITY,
    title      VARCHAR(255) NOT NULL,
    start_date DATE         NOT NULL,
    end_date   DATE         NOT NULL,
    is_closed  BOOLEAN      NOT NULL DEFAULT FALSE,
    CONSTRAINT pk_rating_period PRIMARY KEY (period_id),
    CONSTRAINT ck_rating_period_dates CHECK (end_date > start_date)
);

COMMENT ON TABLE rating_period IS 'Рейтинговый период: семестр, за который считается рейтинг';

-- ----------------------------------------------------------------------------
-- 8. Достижение
-- ----------------------------------------------------------------------------
CREATE TABLE achievement (
    achievement_id BIGINT       GENERATED ALWAYS AS IDENTITY,
    title          VARCHAR(255) NOT NULL,
    organizer      VARCHAR(255) NOT NULL,
    event_date     DATE         NOT NULL,
    is_team        BOOLEAN      NOT NULL DEFAULT FALSE,
    description    TEXT,
    created_at     TIMESTAMPTZ  NOT NULL DEFAULT CURRENT_TIMESTAMP,
    type_id        BIGINT       NOT NULL,
    level_id       BIGINT       NOT NULL,
    CONSTRAINT pk_achievement PRIMARY KEY (achievement_id),
    CONSTRAINT fk_achievement_type
        FOREIGN KEY (type_id) REFERENCES type_of_achievement (type_id),
    CONSTRAINT fk_achievement_level
        FOREIGN KEY (level_id) REFERENCES level_of_achievement (level_id)
);

COMMENT ON TABLE achievement IS 'Достижение: мероприятие, за которое начисляются баллы';

-- ----------------------------------------------------------------------------
-- 9. Заявка на достижение
-- ----------------------------------------------------------------------------
CREATE TABLE application_of_achievement (
    application_id BIGINT      GENERATED ALWAYS AS IDENTITY,
    status         VARCHAR(50) NOT NULL DEFAULT 'submitted',
    created_at     TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    student_id     BIGINT      NOT NULL,
    achievement_id BIGINT      NOT NULL,
    period_id      BIGINT      NOT NULL,
    CONSTRAINT pk_application_of_achievement PRIMARY KEY (application_id),
    CONSTRAINT ck_application_status
        CHECK (status IN ('submitted', 'in_review', 'needs_revision',
                          'approved', 'rejected')),
    CONSTRAINT fk_application_student
        FOREIGN KEY (student_id) REFERENCES student (student_id),
    CONSTRAINT fk_application_achievement
        FOREIGN KEY (achievement_id) REFERENCES achievement (achievement_id),
    CONSTRAINT fk_application_period
        FOREIGN KEY (period_id) REFERENCES rating_period (period_id)
);

COMMENT ON TABLE application_of_achievement IS 'Заявка студента на подтверждение достижения';

-- ----------------------------------------------------------------------------
-- 10. Подтверждающий документ
-- ----------------------------------------------------------------------------
CREATE TABLE doc_evidence (
    document_id  BIGINT      GENERATED ALWAYS AS IDENTITY,
    doc_type     VARCHAR(100) NOT NULL,
    file_url     TEXT        NOT NULL,
    description  TEXT,
    uploaded_at  TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    application_id BIGINT    NOT NULL,
    CONSTRAINT pk_doc_evidence PRIMARY KEY (document_id),
    CONSTRAINT fk_doc_evidence_application
        FOREIGN KEY (application_id) REFERENCES application_of_achievement (application_id)
);

COMMENT ON TABLE doc_evidence IS 'Подтверждающий документ: диплом, сертификат, протокол и т. п.';

-- ----------------------------------------------------------------------------
-- 11. Проверка заявки
-- ----------------------------------------------------------------------------
CREATE TABLE review (
    review_id      BIGINT        GENERATED ALWAYS AS IDENTITY,
    decision       VARCHAR(50)   NOT NULL,
    awarded_points NUMERIC(10,2),
    comment        TEXT,
    reviewed_at    TIMESTAMPTZ   NOT NULL DEFAULT CURRENT_TIMESTAMP,
    application_id BIGINT        NOT NULL,
    admin_id       BIGINT        NOT NULL,
    CONSTRAINT pk_review PRIMARY KEY (review_id),
    CONSTRAINT ck_review_decision
        CHECK (decision IN ('approved', 'rejected', 'needs_revision')),
    CONSTRAINT ck_review_awarded_points CHECK (awarded_points >= 0),
    CONSTRAINT ck_review_points_by_decision
        CHECK ((decision = 'approved' AND awarded_points IS NOT NULL)
            OR (decision <> 'approved' AND awarded_points IS NULL)),
    CONSTRAINT fk_review_application
        FOREIGN KEY (application_id) REFERENCES application_of_achievement (application_id),
    CONSTRAINT fk_review_admin
        FOREIGN KEY (admin_id) REFERENCES administrator (admin_id)
);

COMMENT ON TABLE review IS 'Проверка заявки: решение проверяющего и начисленные баллы';

-- ----------------------------------------------------------------------------
-- 12. Рейтинг студента
-- ----------------------------------------------------------------------------
CREATE TABLE student_rating (
    rating_id     BIGINT        GENERATED ALWAYS AS IDENTITY,
    total_points  NUMERIC(10,2) NOT NULL,
    rank_position INTEGER,
    student_id    BIGINT        NOT NULL,
    period_id     BIGINT        NOT NULL,
    CONSTRAINT pk_student_rating PRIMARY KEY (rating_id),
    CONSTRAINT uq_student_rating_student_period UNIQUE (student_id, period_id),
    CONSTRAINT ck_student_rating_total_points CHECK (total_points >= 0),
    CONSTRAINT ck_student_rating_rank_position CHECK (rank_position > 0),
    CONSTRAINT fk_student_rating_student
        FOREIGN KEY (student_id) REFERENCES student (student_id),
    CONSTRAINT fk_student_rating_period
        FOREIGN KEY (period_id) REFERENCES rating_period (period_id)
);

COMMENT ON TABLE student_rating IS 'Рейтинг студента: накопленные баллы и место в периоде';

-- ----------------------------------------------------------------------------
-- 13. Правило начисления баллов
-- ----------------------------------------------------------------------------
CREATE TABLE rule_of_score (
    rule_id   BIGINT        GENERATED ALWAYS AS IDENTITY,
    points    NUMERIC(10,2) NOT NULL,
    period_id BIGINT        NOT NULL,
    type_id   BIGINT        NOT NULL,
    level_id  BIGINT        NOT NULL,
    CONSTRAINT pk_rule_of_score PRIMARY KEY (rule_id),
    CONSTRAINT uq_rule_of_score_combination UNIQUE (period_id, type_id, level_id),
    CONSTRAINT ck_rule_of_score_points CHECK (points >= 0),
    CONSTRAINT fk_rule_of_score_period
        FOREIGN KEY (period_id) REFERENCES rating_period (period_id),
    CONSTRAINT fk_rule_of_score_type
        FOREIGN KEY (type_id) REFERENCES type_of_achievement (type_id),
    CONSTRAINT fk_rule_of_score_level
        FOREIGN KEY (level_id) REFERENCES level_of_achievement (level_id)
);

COMMENT ON TABLE rule_of_score IS 'Правило начисления баллов за тип и уровень достижения в периоде';

COMMIT;
