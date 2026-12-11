---
id: TASK-1.1
title: Этап 1. Данные, preprocessing, CatBoost baseline — п. 1.1–1.2, 2 балла
status: Done
assignee: []
created_date: '2026-12-11T11:16:53Z'
updated_date: '2026-12-11T11:20:30Z'
labels:
  - lab-1
dependencies: []
references:
  - lab-1/task/task.md
  - lab-1/task/assignment.md
  - lab-1/lab-1.ipynb
  - lab-1/reports/iterations/v1.md
parent_task_id: TASK-1
ordinal: 2000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
набор данных, адекватный preprocessing, разбиение train/val/test, классический tabular baseline (`assignment.md`, 1.1–1.2).
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 размеры 1023 / 256 / 320; test совпадает с ml-2 ЛР1 (распределение классов как в `ml-2/LAB_I/docs/context/lab_1_memory.md`); CatBoost-ран в `runs/` с val- и test-метриками.
<!-- AC:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
Подготовлены признаки и воспроизводимое разбиение. Test построчно совпал с прошлой лабораторной. CatBoost превзошёл Dummy по macro F1.
<!-- SECTION:FINAL_SUMMARY:END -->
