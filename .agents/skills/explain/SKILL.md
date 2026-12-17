---
name: explain
description: >-
  Explain lab concepts, code, decisions and results in Russian. Use for «объясни», «почему», «как работает» or a worked example. Preserve reusable explanations as approved Markdown notes for Obsidian.
---

# $explain

Usage: `$explain <вопрос>`.

Answer immediately in chat. A question alone authorizes reading and discussion. Include any note writes in the current point's scope or request approval for the specific paths. Respect chat-only requests.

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

## Study notes

During the lab, preserve each substantive explanation or worked example while its evidence is in context. Combine related follow-ups in one note. Skip logistics and transient debugging output. For a standalone question, offer to save the explanation if a write has not been approved.

- Check `notes/index.md` for an existing topic. Create or update `notes/lab-N/<topic>.md` with a stable descriptive filename. Add one relative Markdown link and a sentence about the question to the index. Use ordinary relative links between related notes. Keep local links inside `notes/` so the whole directory can be copied together.
- Write in Russian for someone returning without the chat. Use a short YAML header with `lab: lab-N` and a list of topic `tags`. Give the question as the title, explain the intuition, walk through a concrete example, then explain the practical decision and its limits. Define symbols near the formula. Use `$...$` or `$$...$$` for math. Add a self-check or open question only when useful.
- Label invented examples explicitly. Ground measured claims in original evidence. Cite the source title or lab section, notebook cell IDs, run IDs or code functions. For committed evidence prefer GitHub links pinned to the actual commit. For unpublished work record the repository path and ID as text. Verify links and numbers before closing the point.
- When a chart helps, reuse the approved static PNG from the notebook under `notes/lab-N/assets/`. Embed it as `![описание](assets/figure.png)` and explain what to notice. Leave interactive outputs in the notebook. If a figure is unavailable, explain the finding with a small table or seek approval for export.
- Keep personal reflections in the user's own approved words. Omit chat transcripts, credentials, machine-specific paths, raw datasets and private details. Keep the notes in Git under the normal approval rules. Leave ingestion, synthesis and the wiki log to the user's Obsidian workflow.

## Sources

Read narrowly, only what the question touches: `src/`, the notebook, `reports/eda.md`, `reports/experiments/`, `runs/`, `task/task.md`.
