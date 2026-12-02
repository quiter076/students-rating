#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Генератор синтетических данных для БД «Рейтинг достижений студентов».

Пункт 3 проекта: запросы для создания и заполнения базы данных.
Скрипт создаёт файлы data/*.csv, которые затем загружаются в PostgreSQL
скриптом base_part/03_create_and_fill_db/02_load_data.sql.

Данные синтетические: ФИО, названия вузов и мероприятий вымышлены,
совпадения случайны. Модель и полный промпт генерации — prompts/llm_data_prompt.md.

Запуск:  python generate_data.py
Результат детерминирован (фиксированный seed).
"""

import csv
import datetime as dt
import random
from collections import Counter, defaultdict
from pathlib import Path

SEED = 20261203
random.seed(SEED)

ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = ROOT / "data"
DATA_DIR.mkdir(parents=True, exist_ok=True)

NOW = dt.datetime(2026, 12, 2, 10, 0, 0)
TZ = "+05:00"

# Последние 12 рейтинговых периодов, в которых есть активность.
FIRST_ACTIVE_PERIOD = 38


# --------------------------------------------------------------------------
# Вспомогательные функции
# --------------------------------------------------------------------------
def ts(value: dt.datetime) -> str:
    return value.strftime("%Y-%m-%d %H:%M:%S") + TZ


def ds(value: dt.date) -> str:
    return value.strftime("%Y-%m-%d")


def bs(value: bool) -> str:
    return "true" if value else "false"


def num(value: float) -> str:
    return f"{value:.2f}"


def rand_date(start: dt.date, end: dt.date) -> dt.date:
    return start + dt.timedelta(days=random.randint(0, (end - start).days))


def write_csv(name: str, header: list, rows: list) -> None:
    path = DATA_DIR / f"{name}.csv"
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(header)
        writer.writerows(rows)
    print(f"  {name + '.csv':32s} {len(rows):5d} строк")


TRANSLIT = {
    "а": "a", "б": "b", "в": "v", "г": "g", "д": "d", "е": "e", "ё": "e",
    "ж": "zh", "з": "z", "и": "i", "й": "y", "к": "k", "л": "l", "м": "m",
    "н": "n", "о": "o", "п": "p", "р": "r", "с": "s", "т": "t", "у": "u",
    "ф": "f", "х": "kh", "ц": "ts", "ч": "ch", "ш": "sh", "щ": "shch",
    "ъ": "", "ы": "y", "ь": "", "э": "e", "ю": "yu", "я": "ya", " ": "",
    "-": "",
}


def translit(text: str) -> str:
    return "".join(TRANSLIT.get(ch, ch) for ch in text.lower())


# --------------------------------------------------------------------------
# Справочники
# --------------------------------------------------------------------------
FACULTIES = [
    ("Факультет прикладной математики и информатики", "ФПМиИ"),
    ("Факультет вычислительной математики и кибернетики", "ФВМиК"),
    ("Факультет информационных технологий", "ФИТ"),
    ("Факультет компьютерных наук", "ФКН"),
    ("Факультет программной инженерии", "ФПИ"),
    ("Факультет искусственного интеллекта", "ФИИ"),
    ("Факультет радиотехники и электроники", "ФРТиЭ"),
    ("Факультет телекоммуникаций", "ФТК"),
    ("Факультет энергетики", "ФЭн"),
    ("Факультет теплоэнергетики", "ФТЭ"),
    ("Факультет электроэнергетики", "ФЭЭ"),
    ("Факультет машиностроения", "ФМС"),
    ("Факультет мехатроники и робототехники", "ФМиР"),
    ("Факультет авиастроения", "ФАС"),
    ("Факультет кораблестроения", "ФКС"),
    ("Факультет строительства", "ФСТ"),
    ("Факультет архитектуры", "ФАР"),
    ("Факультет дизайна", "ФДЗ"),
    ("Физический факультет", "ФФ"),
    ("Химический факультет", "ХФ"),
    ("Биологический факультет", "БФ"),
    ("Факультет экологии", "ФЭК"),
    ("Геологический факультет", "ГФ"),
    ("Географический факультет", "ГГФ"),
    ("Факультет математики и механики", "ФМиМ"),
    ("Экономический факультет", "ЭФ"),
    ("Финансовый факультет", "ФинФ"),
    ("Факультет менеджмента", "ФМ"),
    ("Факультет маркетинга", "ФМК"),
    ("Факультет бухгалтерского учёта и аудита", "ФБУиА"),
    ("Юридический факультет", "ЮФ"),
    ("Факультет международных отношений", "ФМО"),
    ("Факультет политологии", "ФП"),
    ("Факультет социологии", "ФС"),
    ("Факультет психологии", "ФПс"),
    ("Факультет педагогики", "ФПед"),
    ("Факультет лингвистики", "ФЛ"),
    ("Факультет иностранных языков", "ФИЯ"),
    ("Факультет журналистики", "ФЖ"),
    ("Исторический факультет", "ИФ"),
    ("Философский факультет", "ФилФ"),
    ("Факультет культурологии", "ФК"),
    ("Факультет физической культуры и спорта", "ФФКиС"),
    ("Медицинский факультет", "МФ"),
    ("Фармацевтический факультет", "ФармФ"),
    ("Факультет ветеринарии", "ФВ"),
    ("Факультет агрономии", "ФАг"),
    ("Факультет пищевых технологий", "ФПТ"),
    ("Факультет нефтегазового дела", "ФНГ"),
    ("Факультет металлургии", "ФМТ"),
    ("Факультет транспорта", "ФТр"),
    ("Факультет туризма и гостиничного дела", "ФТиГД"),
    ("Факультет искусств", "ФИск"),
    ("Факультет музыкального образования", "ФМуз"),
]
assert len(FACULTIES) == 54

SURNAMES = [
    "Иванов", "Смирнов", "Кузнецов", "Попов", "Васильев", "Петров", "Соколов",
    "Михайлов", "Новиков", "Фёдоров", "Морозов", "Волков", "Алексеев",
    "Лебедев", "Семёнов", "Егоров", "Павлов", "Козлов", "Степанов",
    "Николаев", "Орлов", "Андреев", "Макаров", "Никитин", "Захаров",
    "Зайцев", "Соловьёв", "Борисов", "Яковлев", "Григорьев", "Романов",
    "Воробьёв", "Сергеев", "Кузьмин", "Фролов", "Александров", "Дмитриев",
    "Королёв", "Гусев", "Киселёв",
]
NAMES_M = [
    "Александр", "Алексей", "Андрей", "Антон", "Артём", "Владимир",
    "Дмитрий", "Егор", "Иван", "Игорь", "Кирилл", "Максим", "Михаил",
    "Никита", "Николай", "Павел", "Роман", "Сергей", "Степан", "Тимур",
]
NAMES_F = [
    "Анастасия", "Анна", "Валерия", "Виктория", "Дарья", "Евгения",
    "Екатерина", "Елена", "Ирина", "Ксения", "Людмила", "Марина", "Мария",
    "Наталья", "Ольга", "Полина", "Светлана", "София", "Татьяна", "Юлия",
]
PATR_M = [
    "Александрович", "Алексеевич", "Андреевич", "Антонович", "Владимирович",
    "Дмитриевич", "Евгеньевич", "Иванович", "Игоревич", "Кириллович",
    "Максимович", "Михайлович", "Николаевич", "Олегович", "Павлович",
    "Петрович", "Романович", "Сергеевич", "Фёдорович", "Юрьевич",
]
PATR_F = [
    "Александровна", "Алексеевна", "Андреевна", "Антоновна", "Владимировна",
    "Дмитриевна", "Евгеньевна", "Ивановна", "Игоревна", "Кирилловна",
    "Максимовна", "Михайловна", "Николаевна", "Олеговна", "Павловна",
    "Петровна", "Романовна", "Сергеевна", "Фёдоровна", "Юрьевна",
]

SUBJ_DATIVE = ["математике", "информатике", "физике", "химии", "биологии",
               "экономике", "юриспруденции", "психологии", "лингвистике", "дизайну"]
SUBJ_GENITIVE = ["математики", "информатики", "физики", "химии", "биологии",
                 "экономики", "юриспруденции", "психологии", "лингвистики", "дизайна"]
TYPE_FORMATS = [
    ("Олимпиада по {d}", "олимпиада"),
    ("Конкурс по {d}", "конкурс"),
    ("Научная конференция по {d}", "конференция"),
    ("Стажировка в области {g}", "стажировка"),
    ("Волонтёрская программа в сфере {g}", "волонтёрство"),
]

LEVEL_BASES = ["Международный", "Всероссийский", "Межрегиональный",
               "Региональный", "Городской", "Вузовский", "Факультетский",
               "Корпоративный", "Сетевой", "Открытый"]
LEVEL_DEGREES = ["1 степень", "2 степень", "3 степень", "финалист", "участник"]

ORGANIZERS = [
    "Министерство науки и высшего образования РФ",
    "Фонд «Талант и успех»",
    "Ассоциация студенческих олимпиад",
    "Национальный исследовательский университет ИТМО",
    "МГУ имени М. В. Ломоносова",
    "Фонд развития интернет-инициатив",
    "Российское общество «Знание»",
    "АНО «Россия — страна возможностей»",
    "Уральский федеральный университет",
    "Санкт-Петербургский государственный университет",
    "Фонд «Сколково»",
    "Росмолодёжь",
]


def person(gender: str) -> str:
    if gender == "m":
        return f"{random.choice(SURNAMES)} {random.choice(NAMES_M)} {random.choice(PATR_M)}"
    return (f"{random.choice(SURNAMES)}а {random.choice(NAMES_F)} "
            f"{random.choice(PATR_F)}")


def unique_email(base: str, domain: str, used: set) -> str:
    email = f"{base}@{domain}"
    counter = 1
    while email in used:
        counter += 1
        email = f"{base}{counter}@{domain}"
    used.add(email)
    return email


# --------------------------------------------------------------------------
# 1. Факультеты
# --------------------------------------------------------------------------
faculty = []
for index, (name, short) in enumerate(FACULTIES, start=1):
    faculty.append({
        "id": index,
        "name": name,
        "short": short,
        "created_at": dt.datetime.combine(
            rand_date(dt.date(2005, 1, 10), dt.date(2021, 12, 20)),
            dt.time(random.randint(9, 17), random.randint(0, 59))),
    })

# --------------------------------------------------------------------------
# 2. Учебные группы (60): у первых шести факультетов по две группы
# --------------------------------------------------------------------------
group_specs = []
for index in range(54):
    group_specs.append((index, 2019 + index % 7))
for index in range(6):
    group_specs.append((index, 2020 + index))
assert len(group_specs) == 60

groups = []
group_name_counter = Counter()
for number, (faculty_index, year) in enumerate(group_specs, start=1):
    fac = faculty[faculty_index]
    group_name_counter[(fac["id"], year)] += 1
    groups.append({
        "id": number,
        "name": f"{fac['short']}-{year % 100:02d}-{group_name_counter[(fac['id'], year)]}",
        "enrollment_year": year,
        "is_active": year >= 2024,
        "faculty_id": fac["id"],
    })

# --------------------------------------------------------------------------
# 3. Студенты (120): в группе 1 — восемь человек (связь 1:M)
# --------------------------------------------------------------------------
student_emails = set()
students = []
for index in range(120):
    gender = "m" if index % 2 == 0 else "f"
    group_index = 0 if index < 8 else random.randrange(len(groups))
    group = groups[group_index]
    # person() вызывается дважды намеренно: данные в CSV зафиксированы
    # относительно текущего порядка обращений к random.
    surname = person(gender).split()[0]
    full_name = person(gender)
    base = f"{translit(full_name.split()[0])}.{translit(full_name.split()[1])[0]}{translit(full_name.split()[2])[0]}"
    students.append({
        "id": index + 1,
        "name": full_name,
        "email": unique_email(base, "student.urfu.ru", student_emails),
        "card_number": f"2{200000 + index * 37 % 700000:06d}",
        "is_active": group["enrollment_year"] >= 2023 or random.random() < 0.15,
        "created_at": dt.datetime.combine(
            dt.date(group["enrollment_year"], 9, 1) + dt.timedelta(days=random.randint(0, 10)),
            dt.time(random.randint(9, 17), random.randint(0, 59))),
        "group_id": group["id"],
    })

# --------------------------------------------------------------------------
# 4. Типы достижений (50 = 5 форматов × 10 направлений)
# --------------------------------------------------------------------------
types = []
for format_index, (template, kind) in enumerate(TYPE_FORMATS):
    for subject_index, subject in enumerate(SUBJ_DATIVE):
        name = template.format(d=subject, g=SUBJ_GENITIVE[subject_index])
        shape = "направление" if format_index < 3 else "сфера"
        types.append({
            "id": len(types) + 1,
            "name": name,
            "description": f"{kind.capitalize()}: {shape} «{subject}».",
            "is_active": len(types) < 46,
        })
assert len(types) == 50

# --------------------------------------------------------------------------
# 5. Уровни достижений (50 = 10 уровней × 5 степеней), вес 50..1
# --------------------------------------------------------------------------
levels = []
for base_index, base in enumerate(LEVEL_BASES):
    for degree_index, degree in enumerate(LEVEL_DEGREES):
        position = base_index * 5 + degree_index
        levels.append({
            "id": len(levels) + 1,
            "name": f"{base} уровень — {degree}",
            "weight_order": 50 - position,
            "description": f"{base} уровень, {degree}; вес {50 - position} из 50.",
        })
assert len(levels) == 50
level_weight = {level["id"]: level["weight_order"] for level in levels}

# --------------------------------------------------------------------------
# 6. Проверяющие (50): 6 администраторов и 44 эксперта
# --------------------------------------------------------------------------
admin_emails = set()
admins = []
for index in range(50):
    gender = "m" if index % 3 else "f"
    full_name = person(gender)
    base = f"{translit(full_name.split()[0])}.{translit(full_name.split()[1])[0]}{translit(full_name.split()[2])[0]}"
    admins.append({
        "id": index + 1,
        "name": full_name,
        "email": unique_email(base, "urfu.ru", admin_emails),
        "role": "admin" if index < 6 else "reviewer",
        "is_active": index % 17 != 0,
        "created_at": dt.datetime.combine(
            rand_date(dt.date(2015, 3, 1), dt.date(2023, 12, 20)),
            dt.time(random.randint(9, 17), random.randint(0, 59))),
    })

# --------------------------------------------------------------------------
# 7. Рейтинговые периоды (50 семестров: весна 2002 — осень 2026)
# --------------------------------------------------------------------------
periods = []
for year in range(2002, 2027):
    periods.append({
        "id": len(periods) + 1,
        "title": f"Весенний семестр {year - 1}/{year}",
        "start_date": dt.date(year, 2, 7),
        "end_date": dt.date(year, 6, 30),
        "is_closed": True,
    })
    periods.append({
        "id": len(periods) + 1,
        "title": f"Осенний семестр {year}/{year + 1}",
        "start_date": dt.date(year, 9, 1),
        "end_date": dt.date(year, 12, 31),
        "is_closed": year < 2026,
    })
assert len(periods) == 50
active_periods = periods[FIRST_ACTIVE_PERIOD:]

# --------------------------------------------------------------------------
# 8. Достижения (60): первые 50 покрывают все типы
# --------------------------------------------------------------------------
achievements = []
for index in range(60):
    type_id = index % 50 + 1
    level = random.choice(levels)
    event_date = rand_date(dt.date(2021, 1, 15), dt.date(2026, 10, 20))
    title = f"{types[type_id - 1]['name']} — {event_date.year}"
    is_team = any(word in title for word in ("Конкурс", "Олимпиада", "Стажировка")) and random.random() < 0.6
    achievements.append({
        "id": index + 1,
        "title": title,
        "organizer": random.choice(ORGANIZERS),
        "event_date": event_date,
        "is_team": is_team,
        "description": f"Мероприятие уровня «{level['name']}»."
                       + (" Командное участие." if is_team else " Личное участие."),
        "created_at": dt.datetime.combine(
            event_date - dt.timedelta(days=random.randint(10, 60)),
            dt.time(random.randint(9, 18), random.randint(0, 59))),
        "type_id": type_id,
        "level_id": level["id"],
    })

# --------------------------------------------------------------------------
# 9. Заявки на достижение (180)
# --------------------------------------------------------------------------
N_APPLICATIONS = 180


def try_make_application(force_student=None, force_achievement=None):
    for _ in range(600):
        student = force_student or random.choice(students)
        achievement = force_achievement or random.choice(achievements)
        if (student["id"], achievement["id"]) in used_pairs:
            continue
        period = random.choice(active_periods)
        if student["created_at"].date() >= period["end_date"]:
            continue
        low = max(period["start_date"],
                  achievement["event_date"] + dt.timedelta(days=5),
                  student["created_at"].date() + dt.timedelta(days=1))
        high = min(period["end_date"], dt.date(2026, 11, 25))
        if low >= high:
            continue
        created_at = dt.datetime.combine(
            low + dt.timedelta(days=random.randint(0, (high - low).days)),
            dt.time(random.randint(9, 18), random.randint(0, 59)))
        used_pairs.add((student["id"], achievement["id"]))
        return {"student": student, "achievement": achievement,
                "period": period, "created_at": created_at}
    return None


applications = []
used_pairs = set()
# Иллюстрация связи 1:M: у первого студента пять заявок...
while len([a for a in applications if a["student"]["id"] == 1]) < 5:
    item = try_make_application(force_student=students[0])
    if item:
        applications.append(item)
# ...у первого достижения — восемь заявок от разных студентов.
while len([a for a in applications if a["achievement"]["id"] == 1]) < 8:
    item = try_make_application(force_achievement=achievements[0])
    if item:
        applications.append(item)
while len(applications) < N_APPLICATIONS:
    item = try_make_application()
    if item is None:
        break
    applications.append(item)

for index, application in enumerate(applications, start=1):
    application["id"] = index

# Статусы: свежие заявки ещё не рассмотрены.
recent_cutoff = NOW - dt.timedelta(days=25)
for application in applications:
    if application["created_at"] > recent_cutoff:
        application["status"] = random.choice(["submitted", "in_review"])
    else:
        application["status"] = random.choices(
            ["approved", "rejected", "needs_revision"],
            weights=[0.60, 0.25, 0.15])[0]

approved = [a for a in applications if a["status"] == "approved"]
# Гарантируем достаточное число подтверждённых заявок для рейтинга.
for application in applications:
    if len(approved) >= 75:
        break
    if application["status"] == "rejected":
        application["status"] = "approved"
        approved.append(application)

# --------------------------------------------------------------------------
# 10. Правила начисления баллов (55+ записей)
# --------------------------------------------------------------------------
rule_points = {}


def rule_value(type_id: int, level_id: int) -> float:
    base = 10 + (level_weight[level_id] - 1) * 1.8
    factor = 0.9 + 0.2 * ((type_id % 5) / 4)
    return round(base * factor, 2)


for application in approved:
    key = (application["period"]["id"], application["achievement"]["type_id"],
           application["achievement"]["level_id"])
    if key not in rule_points:
        rule_points[key] = rule_value(application["achievement"]["type_id"],
                                      application["achievement"]["level_id"])

while len(rule_points) < 55:
    period = random.choice(active_periods)
    type_id = random.randint(1, 50)
    level_id = random.randint(1, 50)
    key = (period["id"], type_id, level_id)
    if key not in rule_points:
        rule_points[key] = rule_value(type_id, level_id)

rules = [{"id": index + 1, "points": points, "period_id": key[0],
          "type_id": key[1], "level_id": key[2]}
         for index, (key, points) in enumerate(sorted(rule_points.items()))]

# --------------------------------------------------------------------------
# 11. Проверки заявок (все решённые заявки)
# --------------------------------------------------------------------------
APPROVE_COMMENTS = ["Заявка подтверждена документами.",
                    "Достижение соответствует правилам начисления баллов.",
                    "Баллы начислены в полном объёме."]
REJECT_COMMENTS = ["Документы не подтверждают достижение.",
                   "Нарушен срок подачи заявки.",
                   "Достижение не соответствует заявленному уровню."]
REVISION_COMMENTS = ["Требуется читаемая копия диплома.",
                     "Не указан организатор мероприятия.",
                     "Требуется уточнить дату проведения."]
COMMENTS = {"approved": APPROVE_COMMENTS, "rejected": REJECT_COMMENTS,
            "needs_revision": REVISION_COMMENTS}

reviews = []
for application in sorted(applications, key=lambda item: item["created_at"]):
    if application["status"] not in ("approved", "rejected", "needs_revision"):
        continue
    reviewed_at = application["created_at"] + dt.timedelta(
        days=random.randint(2, 18), hours=random.randint(0, 5))
    if reviewed_at > NOW:
        continue
    awarded = None
    if application["status"] == "approved":
        key = (application["period"]["id"], application["achievement"]["type_id"],
               application["achievement"]["level_id"])
        awarded = rule_points[key]
    comment = random.choice(COMMENTS[application["status"]]) if random.random() < 0.7 else ""
    reviews.append({
        "id": len(reviews) + 1,
        "decision": application["status"],
        "awarded_points": awarded,
        "comment": comment,
        "reviewed_at": reviewed_at,
        "application_id": application["id"],
        "admin_id": random.choice(admins)["id"],
    })

# --------------------------------------------------------------------------
# 12. Подтверждающие документы (1–2 на заявку, у первой — три)
# --------------------------------------------------------------------------
DOC_TYPES = [("диплом", "diplom", "pdf"), ("сертификат", "sertifikat", "pdf"),
             ("грамота", "gramota", "jpg"), ("протокол", "protokol", "pdf"),
             ("скан-заявки", "skan-zayavki", "png")]
documents = []
for application in applications:
    count = 3 if application["id"] == 1 else (2 if random.random() < 0.45 else 1)
    for position in range(count):
        doc_type, slug, extension = random.choice(DOC_TYPES)
        documents.append({
            "id": len(documents) + 1,
            "doc_type": doc_type,
            "file_url": f"/data/evidence/app_{application['id']:04d}_{slug}_{position + 1}.{extension}",
            "description": f"Документ по заявке №{application['id']}.",
            "uploaded_at": application["created_at"] + dt.timedelta(
                days=random.randint(0, 4), hours=random.randint(0, 6)),
            "application_id": application["id"],
        })

# --------------------------------------------------------------------------
# 13. Рейтинг студентов (сумма подтверждённых баллов по периодам)
# --------------------------------------------------------------------------
totals = defaultdict(float)
for application in approved:
    totals[(application["student"]["id"], application["period"]["id"])] += \
        rule_points[(application["period"]["id"], application["achievement"]["type_id"],
                     application["achievement"]["level_id"])]

ratings = []
by_period = defaultdict(list)
for (student_id, period_id), points in totals.items():
    by_period[period_id].append((student_id, points))
for period_id in sorted(by_period):
    rows = sorted(by_period[period_id], key=lambda item: (-item[1], item[0]))
    for rank, (student_id, points) in enumerate(rows, start=1):
        ratings.append({"id": len(ratings) + 1, "total_points": points,
                        "rank_position": rank, "student_id": student_id,
                        "period_id": period_id})

# --------------------------------------------------------------------------
# Проверки и запись CSV
# --------------------------------------------------------------------------
student_ids = {student["id"] for student in students}
group_ids = {group["id"] for group in groups}
faculty_ids = {item["id"] for item in faculty}
achievement_ids = {item["id"] for item in achievements}
period_ids = {item["id"] for item in periods}
type_ids = {item["id"] for item in types}
level_ids = {item["id"] for item in levels}
admin_ids = {item["id"] for item in admins}
application_ids = {application["id"] for application in applications}

assert {student["group_id"] for student in students} <= group_ids
assert {group["faculty_id"] for group in groups} <= faculty_ids
assert {application["student"]["id"] for application in applications} <= student_ids
assert {application["achievement"]["id"] for application in applications} <= achievement_ids
assert {application["period"]["id"] for application in applications} <= period_ids
assert {review["application_id"] for review in reviews} <= application_ids
assert {review["admin_id"] for review in reviews} <= admin_ids
assert {document["application_id"] for document in documents} <= application_ids
assert {rating["student_id"] for rating in ratings} <= student_ids
assert {rating["period_id"] for rating in ratings} <= period_ids
assert {rule["period_id"] for rule in rules} <= period_ids
assert {rule["type_id"] for rule in rules} <= type_ids
assert {rule["level_id"] for rule in rules} <= level_ids
assert len({(rule["period_id"], rule["type_id"], rule["level_id"]) for rule in rules}) == len(rules)
assert len({(rating["student_id"], rating["period_id"]) for rating in ratings}) == len(ratings)
assert len({(application["student"]["id"], application["achievement"]["id"])
            for application in applications}) == len(applications)
assert len(approved) == len({review["application_id"] for review in reviews
                             if review["decision"] == "approved"})

# Проверка баланса рейтинга: сумма баллов = сумма подтверждённых начислений.
check = defaultdict(float)
for review in reviews:
    if review["decision"] != "approved":
        continue
    application = next(item for item in applications if item["id"] == review["application_id"])
    check[(application["student"]["id"], application["period"]["id"])] += review["awarded_points"]
for rating in ratings:
    assert abs(check[(rating["student_id"], rating["period_id"])]
               - rating["total_points"]) < 0.005

print("Запись CSV в", DATA_DIR)
write_csv("faculty", ["faculty_id", "name", "short_name", "created_at"], [
    [item["id"], item["name"], item["short"], ts(item["created_at"])] for item in faculty])
write_csv("student_group", ["group_id", "name", "enrollment_year", "is_active", "faculty_id"], [
    [item["id"], item["name"], item["enrollment_year"], bs(item["is_active"]),
     item["faculty_id"]] for item in groups])
write_csv("student", ["student_id", "name", "email", "card_number", "is_active",
                      "created_at", "group_id"], [
    [item["id"], item["name"], item["email"], item["card_number"], bs(item["is_active"]),
     ts(item["created_at"]), item["group_id"]] for item in students])
write_csv("type_of_achievement", ["type_id", "name", "description", "is_active"], [
    [item["id"], item["name"], item["description"], bs(item["is_active"])] for item in types])
write_csv("level_of_achievement", ["level_id", "name", "weight_order", "description"], [
    [item["id"], item["name"], item["weight_order"], item["description"]] for item in levels])
write_csv("administrator", ["admin_id", "name", "email", "role", "is_active", "created_at"], [
    [item["id"], item["name"], item["email"], item["role"], bs(item["is_active"]),
     ts(item["created_at"])] for item in admins])
write_csv("rating_period", ["period_id", "title", "start_date", "end_date", "is_closed"], [
    [item["id"], item["title"], ds(item["start_date"]), ds(item["end_date"]),
     bs(item["is_closed"])] for item in periods])
write_csv("achievement", ["achievement_id", "title", "organizer", "event_date", "is_team",
                          "description", "created_at", "type_id", "level_id"], [
    [item["id"], item["title"], item["organizer"], ds(item["event_date"]), bs(item["is_team"]),
     item["description"], ts(item["created_at"]), item["type_id"], item["level_id"]]
    for item in achievements])
write_csv("application_of_achievement", ["application_id", "status", "created_at",
                                         "student_id", "achievement_id", "period_id"], [
    [item["id"], item["status"], ts(item["created_at"]), item["student"]["id"],
     item["achievement"]["id"], item["period"]["id"]] for item in applications])
write_csv("doc_evidence", ["document_id", "doc_type", "file_url", "description",
                           "uploaded_at", "application_id"], [
    [item["id"], item["doc_type"], item["file_url"], item["description"],
     ts(item["uploaded_at"]), item["application_id"]] for item in documents])
write_csv("review", ["review_id", "decision", "awarded_points", "comment", "reviewed_at",
                     "application_id", "admin_id"], [
    [item["id"], item["decision"], num(item["awarded_points"]) if item["awarded_points"]
     is not None else "", item["comment"], ts(item["reviewed_at"]),
     item["application_id"], item["admin_id"]] for item in reviews])
write_csv("student_rating", ["rating_id", "total_points", "rank_position", "student_id",
                             "period_id"], [
    [item["id"], num(item["total_points"]), item["rank_position"], item["student_id"],
     item["period_id"]] for item in ratings])
write_csv("rule_of_score", ["rule_id", "points", "period_id", "type_id", "level_id"], [
    [item["id"], num(item["points"]), item["period_id"], item["type_id"],
     item["level_id"]] for item in rules])

# --------------------------------------------------------------------------
# Сводка по иллюстрациям связей (используется в README)
# --------------------------------------------------------------------------
per_group = Counter(student["group_id"] for student in students)
per_faculty = Counter(group["faculty_id"] for group in groups)
per_student = Counter(application["student"]["id"] for application in applications)
per_achievement = Counter(application["achievement"]["id"] for application in applications)
per_period = Counter(application["period"]["id"] for application in applications)
per_application_docs = Counter(document["application_id"] for document in documents)
per_admin = Counter(review["admin_id"] for review in reviews)
per_type = Counter(achievement["type_id"] for achievement in achievements)

print("\nСводка:")
print(f"  групп у одного факультета: максимум {max(per_faculty.values())}")
print(f"  студентов в одной группе:  максимум {max(per_group.values())}")
print(f"  заявок у одного студента:  максимум {max(per_student.values())}")
print(f"  заявок на одно достижение: максимум {max(per_achievement.values())}")
print(f"  заявок в одном периоде:    максимум {max(per_period.values())}")
print(f"  документов у одной заявки: максимум {max(per_application_docs.values())}")
print(f"  проверок у одного админа:  максимум {max(per_admin.values())}")
print(f"  достижений по одному типу: максимум {max(per_type.values())}")
print(f"  студентов без заявок:      {len(student_ids) - len(per_student)}")
print(f"  периодов с рейтингом:      {len(by_period)} из {len(periods)}")
print(f"  подтверждённых заявок:     {len(approved)}")
