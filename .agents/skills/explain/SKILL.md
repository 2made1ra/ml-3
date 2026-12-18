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

- Keep quick chat answers focused (about 200 words by default). For a first encounter, build up from one example. The chat length guideline does not apply to study notes.
- Theory must be correct. Unsure → say «проверить» and how to check it (the documentation, a quick experiment); never guess.
- A question that reveals a bug or a doubtful decision: say so separately and suggest `$code-lab`; do not fix it here.
- Preparing for the defense: `$prep-defense`.

## Study notes

During the lab, preserve each substantive explanation or worked example while its evidence is in context. Combine related follow-ups in one note. Skip logistics and transient debugging output. For a standalone question, offer to save the explanation if a write has not been approved.

Agree on the note, index and asset paths at the start of the point. Within that scope, write and check the material as the discussion unfolds. Add results, limitations and clarifications to the same topic. At point close, link the note and summarize the addition in one sentence. Do not request a separate read-through or wait for prose approval of each note. Respect any feedback the user volunteers. Approval of the notebook conclusion remains separate.

- Check `notes/index.md` for an existing topic. Create or update `notes/lab-N/<topic>.md` with a stable descriptive filename. Add one relative Markdown link and a sentence about the question to the index. Use ordinary relative links between related notes. Keep local links inside `notes/` so the whole directory can be copied together.
- Write in Russian for someone solving their first ML problem. Each note is a standalone source for later ingestion into the user's own knowledge base. Use a short YAML header with `lab: lab-N` and a list of topic `tags`. Give the question as the title. State the task, define new terms, and give enough local context to read the note without the chat or earlier chapters.
- Build a path in the index from inputs and target through splitting, metrics, training and selection to interpretation and a check on saved results. Follow one real example across steps when possible. Explain why each framework is used, what goes in and comes out, and how the relevant calls work using annotated excerpts from the lab. Label partial snippets and any required context. Explain the alternatives and tradeoffs behind actual decisions.
- Teach the math from intuition to a worked calculation. Define symbols and units near `$...$` or `$$...$$`, trace one prediction or error, discuss limits and include a short exercise with a reasoned answer. Link a deeper topic instead of copying a full derivation. Adapt the path to the assignment.
- Label invented examples explicitly. Ground measured claims in original evidence. Cite the source title or lab section, notebook cell IDs, run IDs or code functions. For committed evidence prefer GitHub links pinned to the actual commit. For unpublished work record the repository path and ID as text. Verify links and numbers before closing the point.
- When a chart helps, reuse the approved static PNG from the notebook under `notes/lab-N/assets/`. Embed it as `![описание](assets/figure.png)` and explain what to notice. Leave interactive outputs in the notebook. If a figure is unavailable, explain the finding with a small table or seek approval for export.
- Keep personal reflections in the user's own approved words. Omit chat transcripts, credentials, machine-specific paths, raw datasets and private details. Keep the notes in Git under the normal approval rules. The user will import the files as sources. Leave vault structure, ingestion, synthesis and the wiki log to their own workflow.

## Final review with the user

At `$write-conclusion final`, use the lab's section in `notes/index.md` as the reading list. Check coverage of the topics actually discussed, navigation and assets. Reuse earlier checks of unchanged facts. Flag gaps and unresolved questions. Give the user the ordered links and invite feedback on the whole set alongside the overall conclusion. Apply requested edits within the approved scope, recheck affected material and show the revised portions. Wait for explicit acceptance of the notes before marking their review complete. Keep the source files in the repository for the user to import.

## Sources

Read narrowly, only what the question touches: `src/`, the notebook, `reports/eda.md`, `reports/experiments/`, `runs/`, `task/task.md`.
