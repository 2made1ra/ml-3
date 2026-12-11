---
name: backlog-sync
description: Sync an approved lab stage plan to Backlog.md. Use after $plan-lab creates or revises a plan, when $code-lab or $lab-flow starts or closes a stage, and when the user asks to inspect or reconcile lab tasks.
---

# Backlog.md tasks

Read the plan in `lab-N/task/task.md` and inspect the board from the repository root.
Use the CLI version in `README.md`. The examples below use `backlog` for that command.
Task text is in Russian. Ask before changing the plan or board unless the current request already covers those changes.

## Find or create tasks

1. Read existing tasks with `backlog task list -l lab-N --plain`. Open each saved ID with `backlog task <ID> --plain`; inspect a parent's children with `backlog task list --parent <ID> --plain`.
2. Keep one parent per lab. Use the lab title, goal and grading from the plan. Add the deadline, when known, with `--due-date YYYY-MM-DD`. Add root-relative references to the plan, assignment, assignment originals and notebook as they become available.
3. Keep one child per stage, in plan order. Copy the stage heading, requirement and acceptance criteria. Use `--ref` for the plan, assignment and result cards. Leave detailed procedures, results and metrics at their source. For example:

   ```sh
   backlog task create "ЛР2. Название из задания" -l lab-2 --ref lab-2/task/task.md --plain
   backlog task create "Этап 1. Название из плана" -l lab-2 --parent <parent-id> --ac "Критерий из плана" --ref lab-2/task/task.md --plain
   ```

4. Use the returned IDs. Store the parent in the plan header and each child at the end of its stage under `Доска: <ID>`. If a link is missing after a partial sync, match by lab label, parent and stage before creating. Ask about multiple matches, unknown IDs or tasks from another branch. Update changed fields only. Keep user notes, comments and acceptance checks on retry.

## Update status and close a stage

- New stages start in `To Do`. When approved work starts, use `backlog task edit <ID> -s "In Progress"` for the stage and its parent.
- An unchecked stage keeps its current open status. If the board says `Done` while the plan is unchecked, show the discrepancy and ask. Update the plan first when the user confirms a change to its scope or completion.
- Verify «Готово, когда» against files or runs. Record «Результаты» in the plan and tick the stage. Use `backlog task edit <ID> --check-ac 1 -s Done --final-summary "..."` with the actual criterion indices. Write a short Russian summary of work, hypotheses and verdicts, decisions, deviations and extra work. Link the relevant cards and results with `--add-ref`. Keep measured values in the referenced reports. Reuse the final summary on repeat sync. Close the parent once all stages are complete.
- List unlinked tasks. Offer a new planned stage via `$plan-lab` or a one-off via `$code-lab`. Preserve tasks when a stage vanishes until the user decides.
- Report the IDs, fields changed and any unresolved differences. Track `backlog/` with the plan in the approved commit. If the CLI fails, report the command and unfinished sync; the plan remains available.
