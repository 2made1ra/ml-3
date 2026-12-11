---
id: TASK-1.3
title: Этап 3. Исследование гиперпараметров — п. 1.4, 3 балла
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
  - lab-1/reports/iterations/v4.md
  - lab-1/reports/iterations/v5.md
  - lab-1/reports/iterations/v6.md
  - lab-1/reports/iterations/v7.md
  - lab-1/reports/iterations/v8.md
  - lab-1/reports/iterations/v9.md
parent_task_id: TASK-1
ordinal: 4000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
несколько осмысленных экспериментов на модель: какой параметр меняем → зачем → что получили (`assignment.md`, 1.4).
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 ≥ 3 гипотезы на модель, у каждой — ран в `runs/` и вывод; лучшие конфигурации выбраны по val.
<!-- AC:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
Для обеих моделей подобран learning rate. Веса классов ухудшили результат. Для финального сравнения выбраны конфигурации по validation.
<!-- SECTION:FINAL_SUMMARY:END -->
