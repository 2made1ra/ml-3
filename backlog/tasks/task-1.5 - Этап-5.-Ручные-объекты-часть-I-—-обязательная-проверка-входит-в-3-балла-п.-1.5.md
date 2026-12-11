---
id: TASK-1.5
title: >-
  Этап 5. Ручные объекты, часть I — обязательная проверка (входит в 3 балла п.
  1.5)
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
  - lab-1/runs/v10/manual.csv
  - lab-1/runs/v11/manual.csv
  - lab-1/runs/v12/manual.csv
parent_task_id: TASK-1
ordinal: 6000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
≥ 10 новых объектов разных типов, предсказания baseline и двух нейросетей, комментарии (`assignment.md`, «Обязательная проверка на новых данных, созданных вручную»).
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 ≥ 10 объектов в `src/` (обычные; серия с изменением одного признака, например `alcohol`; необычные вне диапазона train); предсказания трёх моделей в `runs/`.
<!-- AC:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
Собраны обычные и необычные объекты и серия с изменением alcohol. На этой серии ожидаемая оценка росла у всех моделей. За пределами train предсказания расходились.
<!-- SECTION:FINAL_SUMMARY:END -->
