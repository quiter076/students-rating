#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Независимая проверка CSV-файлов пункта 3 (без обращения к БД)."""

import csv
from collections import Counter, defaultdict
from pathlib import Path

D = Path(__file__).resolve().parents[2] / "data"

EXPECTED = {
    "faculty": ["faculty_id", "name", "short_name", "created_at"],
    "student_group": ["group_id", "name", "enrollment_year", "is_active", "faculty_id"],
    "student": ["student_id", "name", "email", "card_number", "is_active", "created_at", "group_id"],
    "type_of_achievement": ["type_id", "name", "description", "is_active"],
    "level_of_achievement": ["level_id", "name", "weight_order", "description"],
    "administrator": ["admin_id", "name", "email", "role", "is_active", "created_at"],
    "rating_period": ["period_id", "title", "start_date", "end_date", "is_closed"],
    "achievement": ["achievement_id", "title", "organizer", "event_date", "is_team",
                    "description", "created_at", "type_id", "level_id"],
    "application_of_achievement": ["application_id", "status", "created_at", "student_id",
                                   "achievement_id", "period_id"],
    "doc_evidence": ["document_id", "doc_type", "file_url", "description",
                     "uploaded_at", "application_id"],
    "review": ["review_id", "decision", "awarded_points", "comment", "reviewed_at",
               "application_id", "admin_id"],
    "rule_of_score": ["rule_id", "points", "period_id", "type_id", "level_id"],
    "student_rating": ["rating_id", "total_points", "rank_position", "student_id", "period_id"],
}


def load(name):
    with open(D / f"{name}.csv", encoding="utf-8", newline="") as stream:
        reader = csv.DictReader(stream)
        header = reader.fieldnames
        rows = list(reader)
    assert header == EXPECTED[name], f"{name}: {header}"
    return rows


T = {name: load(name) for name in EXPECTED}
print("Строк в таблицах:")
for name, rows in T.items():
    mark = "" if len(rows) >= 50 else "  <-- МЕНЬШЕ 50"
    print(f"  {name:32s} {len(rows):4d}{mark}")

errors = []
ids = {name: {row[EXPECTED[name][0]] for row in T[name]} for name in T}


def check(condition, message):
    if not condition:
        errors.append(message)


for row in T["student_group"]:
    check(row["faculty_id"] in ids["faculty"], f"группа без факультета: {row['group_id']}")
for row in T["student"]:
    check(row["group_id"] in ids["student_group"], f"студент без группы: {row['student_id']}")
for row in T["application_of_achievement"]:
    check(row["student_id"] in ids["student"], f"заявка без студента: {row['application_id']}")
    check(row["achievement_id"] in ids["achievement"], f"заявка без достижения: {row['application_id']}")
    check(row["period_id"] in ids["rating_period"], f"заявка без периода: {row['application_id']}")
for row in T["doc_evidence"]:
    check(row["application_id"] in ids["application_of_achievement"], "документ без заявки")
for row in T["review"]:
    check(row["application_id"] in ids["application_of_achievement"], "проверка без заявки")
    check(row["admin_id"] in ids["administrator"], "проверка без администратора")
for row in T["student_rating"]:
    check(row["student_id"] in ids["student"], "рейтинг без студента")
    check(row["period_id"] in ids["rating_period"], "рейтинг без периода")
for row in T["rule_of_score"]:
    check(row["period_id"] in ids["rating_period"]
          and row["type_id"] in ids["type_of_achievement"]
          and row["level_id"] in ids["level_of_achievement"], "правило без ссылок")

applications = {row["application_id"]: row for row in T["application_of_achievement"]}
for row in T["review"]:
    application = applications[row["application_id"]]
    check(row["decision"] == application["status"], f"решение != статус: {row['review_id']}")
    check((row["awarded_points"] != "") == (row["decision"] == "approved"),
          f"баллы/решение: {row['review_id']}")

rating_sums = defaultdict(float)
for row in T["review"]:
    if row["decision"] == "approved":
        application = applications[row["application_id"]]
        rating_sums[(application["student_id"], application["period_id"])] += float(row["awarded_points"])
for row in T["student_rating"]:
    key = (row["student_id"], row["period_id"])
    check(abs(float(row["total_points"]) - rating_sums[key]) < 0.005,
          f"сумма рейтинга: {row['rating_id']}")

check(len({(row["student_id"], row["period_id"]) for row in T["student_rating"]})
      == len(T["student_rating"]), "дубли рейтинга")
check(len({(row["period_id"], row["type_id"], row["level_id"]) for row in T["rule_of_score"]})
      == len(T["rule_of_score"]), "дубли правил")
check(all(count == 1 for count in Counter(
    (row["period_id"], row["rank_position"]) for row in T["student_rating"]).values()),
    "повтор мест в рейтинге")

print("\nПримеры связей:")
groups_per_faculty = Counter(row["faculty_id"] for row in T["student_group"])
print("  1:M факультет -> группа: максимум", max(groups_per_faculty.values()),
      "; факультет 1 ->",
      [row["group_id"] + ":" + row["name"] for row in T["student_group"]
       if row["faculty_id"] == "1"])
students_per_group = Counter(row["group_id"] for row in T["student"])
print("  1:M группа -> студент: максимум", max(students_per_group.values()),
      "; группа 1 ->", students_per_group["1"])
apps_per_student = Counter(row["student_id"] for row in T["application_of_achievement"])
print("  1:M студент -> заявка: максимум", max(apps_per_student.values()),
      "; студент 1 ->", apps_per_student["1"])
apps_per_achievement = Counter(row["achievement_id"] for row in T["application_of_achievement"])
print("  1:M достижение -> заявка: максимум", max(apps_per_achievement.values()),
      "; достижение 1 ->", apps_per_achievement["1"])
apps_per_period = Counter(row["period_id"] for row in T["application_of_achievement"])
print("  1:M период -> заявка: максимум", apps_per_period.most_common(1)[0][1],
      "в периоде", apps_per_period.most_common(1)[0][0])
docs_per_application = Counter(row["application_id"] for row in T["doc_evidence"])
print("  1:M заявка -> документ: максимум", max(docs_per_application.values()),
      "; заявка 1 ->", docs_per_application["1"])
reviews_per_admin = Counter(row["admin_id"] for row in T["review"])
print("  1:M администратор -> проверка: максимум", max(reviews_per_admin.values()))
print("  M:N студент <-> период (student_rating):", len(T["student_rating"]), "записей")
print("  M:N студент <-> достижение (application):", len(T["application_of_achievement"]), "записей")
print("  студентов без заявок:", len(ids["student"]) - len(apps_per_student))
print("  периодов с рейтингом:", len({row["period_id"] for row in T["student_rating"]}),
      "из", len(T["rating_period"]))
print("\nПроверки целостности:", "ОК" if not errors else "ОШИБКИ: " + "; ".join(errors[:10]))
