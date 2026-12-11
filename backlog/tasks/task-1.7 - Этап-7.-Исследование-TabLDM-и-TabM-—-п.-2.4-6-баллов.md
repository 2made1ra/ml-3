---
id: TASK-1.7
title: Этап 7. Исследование TabLDM и TabM — п. 2.4, 6 баллов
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
  - lab-1/reports/iterations/v15.md
  - lab-1/reports/iterations/v59.md
  - lab-1/reports/iterations/v104.md
  - lab-1/reports/iterations/v84.md
  - lab-1/reports/iterations/v16.md
  - lab-1/reports/iterations/v17.md
  - lab-1/reports/iterations/v18.md
  - lab-1/reports/iterations/v19.md
  - lab-1/reports/iterations/v20.md
  - lab-1/reports/iterations/v21.md
  - lab-1/reports/iterations/v47.md
  - lab-1/reports/iterations/v50.md
  - lab-1/reports/iterations/v55.md
  - lab-1/reports/iterations/v58.md
parent_task_id: TASK-1
ordinal: 8000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
baseline с разумными параметрами, затем эксперименты по схеме «предположил → проверил → получил → интерпретирую»; при плохом результате пройти чек-лист из условия; для сильной работы — несколько seeds, разброс, sensitivity, время обучения и inference (`assignment.md`, 2.4).
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 ≥ 3 гипотезы на модель с ранами и выводами; раны 5 seeds для всех финальных моделей в `runs/`.
<!-- AC:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
Проверены гипотезы для TabLDM и TabM, финальные модели сравнены на нескольких seeds. Удаление эмбеддингов ухудшило TabM на validation. Проверка нормализации TabLDM сохранила исходный выбор модели.
<!-- SECTION:FINAL_SUMMARY:END -->
