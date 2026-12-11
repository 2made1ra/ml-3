---
id: TASK-1.4
title: Этап 4. Сравнение, ошибки, importance — п. 1.5, 3 балла вместе с этапом 5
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
  - lab-1/reports/iterations/v10.md
  - lab-1/reports/iterations/v11.md
  - lab-1/reports/iterations/v12.md
parent_task_id: TASK-1
ordinal: 5000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
сравнить baseline и две нейросети: метрики, распределение ошибок, крупные ошибки, причины различий, поведение на разных объектах; feature importance: общий permutation importance и встроенные механизмы моделей (`assignment.md`, 1.5).
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 таблица, confusion matrix и importance для трёх моделей в ноутбуке, у каждого блока вывод с числами из `runs/`.
<!-- AC:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
Сопоставлены CatBoost, GANDALF и FT-Transformer на test. В ноутбуке разобраны ошибки, согласие моделей и важность признаков. Наибольший macro F1 показал CatBoost.
<!-- SECTION:FINAL_SUMMARY:END -->
