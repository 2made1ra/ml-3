---
id: DRAFT-1
title: Секреты через SOPS + age
status: Draft
assignee: []
created_date: '2026-12-11T11:18:15Z'
labels:
  - инфраструктура
dependencies: []
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
**Статус:** отложено (2026-10-31). Сейчас секреты — в штатных хранилищах инструментов на каждой машине (см. «Секреты» в `AGENTS.md`).

**Когда вернуться:** когда секретов станет больше и их станет неудобно заводить руками на двух машинах (например, креды MLflow-хаба на VPS).

**Идея:** зашифрованный `secrets.enc.yaml` в git (SOPS + age), ключ age один раз переносится на PC; запуск через `sops exec-env secrets.enc.yaml 'uv run ...'`. Сервер не нужен.
<!-- SECTION:DESCRIPTION:END -->
