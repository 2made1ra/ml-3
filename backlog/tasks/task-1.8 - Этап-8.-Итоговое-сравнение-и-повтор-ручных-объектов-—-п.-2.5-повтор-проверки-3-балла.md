---
id: TASK-1.8
title: >-
  Этап 8. Итоговое сравнение и повтор ручных объектов — п. 2.5 + повтор
  проверки, 3 балла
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
  - lab-1/reports/iterations/v59.md
parent_task_id: TASK-1
ordinal: 9000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
одна таблица всех моделей; сравнить метрики, характер ошибок, стабильность, сложность и время обучения, интерпретируемость, importance; те же ручные объекты на всех моделях, объяснить расхождения (`assignment.md`, 2.5 и «Повторите проверку…»).
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 таблица и сравнение ручных объектов в ноутбуке, числа совпадают с `runs/`, у каждого блока вывод.
<!-- AC:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
В ноутбуке сведены результаты пяти моделей и повторена проверка на ручных объектах. У TabLDM наибольшее среднее test macro F1. На серии alcohol за пределами train модель не продолжила наблюдавшийся тренд.
<!-- SECTION:FINAL_SUMMARY:END -->
