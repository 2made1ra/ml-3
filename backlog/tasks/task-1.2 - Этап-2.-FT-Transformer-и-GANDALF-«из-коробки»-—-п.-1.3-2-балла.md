---
id: TASK-1.2
title: Этап 2. FT-Transformer и GANDALF «из коробки» — п. 1.3, 2 балла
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
  - lab-1/reports/iterations/v2.md
  - lab-1/reports/iterations/v3.md
parent_task_id: TASK-1
ordinal: 3000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
две архитектуры в разумной базовой конфигурации (`assignment.md`, 1.3).
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 по рану на модель в `runs/`; smoke пройден; loss на старте ≈ ln 6 ≈ 1.79; одна batch переобучается.
<!-- AC:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
Запущены FT-Transformer и GANDALF с базовыми параметрами. Обе модели прошли проверку переобучения на одном batch и уступили CatBoost на validation.
<!-- SECTION:FINAL_SUMMARY:END -->
