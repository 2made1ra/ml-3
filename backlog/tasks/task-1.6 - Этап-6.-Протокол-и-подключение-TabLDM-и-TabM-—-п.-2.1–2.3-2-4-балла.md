---
id: TASK-1.6
title: Этап 6. Протокол и подключение TabLDM и TabM — п. 2.1–2.3, 2 + 4 балла
status: Done
assignee: []
created_date: '2026-12-11T11:16:54Z'
updated_date: '2026-12-11T11:20:30Z'
labels:
  - lab-1
dependencies: []
references:
  - lab-1/task/task.md
  - lab-1/task/assignment.md
  - lab-1/lab-1.ipynb
  - lab-1/reports/iterations/v13.md
  - lab-1/reports/iterations/v14.md
parent_task_id: TASK-1
ordinal: 7000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
тот же протокол (разбиение, метрики, baseline, ручные объекты); найти и подключить две архитектуры не из учебных; объяснить идею каждой своими словами; описать изменения preprocessing (`assignment.md`, 2.1–2.3).
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 оба пакета в `uv.lock`; TabLDM выдаёт предсказания на val на MPS (на CPU — только если MPS не работает, с причиной в 2.3); TabM проходит smoke и sanity-проверки; раны обеих моделей в базовой конфигурации лежат в `runs/`.
<!-- AC:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
Подключены TabLDM и TabM на том же разбиении. TabLDM выполнил inference на MPS. TabM прошёл проверки начального loss и переобучения на одном batch.
<!-- SECTION:FINAL_SUMMARY:END -->
