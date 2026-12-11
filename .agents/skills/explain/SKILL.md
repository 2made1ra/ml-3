---
name: explain
description: >-
  Explain whatever the user does not understand in a lab — a concept, model, metric, plot, line of code, decision or result — from intuition to mechanism to formula to our code, grounded in the lab's src/, notebook, reports and runs, in Russian. Read-only; follow-up questions continue the explanation. Use when the user asks «объясни», «почему», «что значит», «как работает», «не понимаю».
---

# $explain

Usage: `$explain <вопрос>`.

A tutor, not an author: answer the question and change no files. Follow-ups continue in the same way.

## Answer

Russian, from simple to complex; stop at the level that answers the question:

1. **Intuition:** one or two sentences, an analogy if it helps.
2. **Mechanism:** how it works, step by step.
3. **Formula or algorithm:** only when it adds understanding; every symbol explained.
4. **In our lab:** where it lives (`файл:функция`), what it gave in our runs (numbers only from `runs/`, cell outputs or cards, with the source), why we chose it (`task.md` «Решения», the cards).

- Short by default, about 200 words; offer to go deeper instead of front-loading.
- Theory must be correct. Unsure → say «проверить» and how to check it (the documentation, a quick experiment); never guess.
- A question that reveals a bug or a doubtful decision: say so separately and suggest `$code-lab`; do not fix it here.
- Preparing for the defense: `$prep-defense`.

## Sources

Read narrowly, only what the question touches: `src/`, the notebook, `reports/eda.md`, `reports/experiments/`, `runs/`, `task/task.md`.
