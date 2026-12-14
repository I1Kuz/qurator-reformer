---
name: daw-task
description: Use when starting or finishing any implementation task for the DAW (milestones M00, M01, … of stages D0–D8, DF1, DM, DC, DW, DN and others in the DAW plan). Covers picking the task, branch, test-first loop and the definition of done.
---

# DAW task workflow

1. **Find the task in the plan.** Open the milestone file in `docs/plans/daw/milestones/` (map, dependencies and status: `docs/plans/daw/README.md`, section «Карта вех»). The milestone file is the single source for its scope («Входит», «Не входит»), tasks («Задачи») and acceptance («Приёмка»). `README.md` also maps every section `§N` to its file. Note the milestone label (`M00`, `M01`, …), your task row and the sections it refers to. Read those sections fully before writing code. Do not start work outside the milestone scope or on a milestone whose «Зависит от» items are not accepted.
   - **Draft milestone** (`**Детализация:** черновик`, no task table): do not write code. First propose the task table in the format of `M04-timeline-player.md` (ID `Mxx-Tnn`, 1–3 days each, «После», artifact, «Готово, когда» tied to an acceptance item), as a separate `docs:` branch for the owner's approval. Every acceptance item must be covered by at least one task.
2. **Branch.** `git switch develop && git pull` then `git switch -c agent/<short-task-name>`. Never work on `main` or `develop`.
3. **Write the test first.**
   - Name the test so it maps to the acceptance criterion it proves.
   - C++ tests are registered in ctest with the milestone label (`gtest_discover_tests(... PROPERTIES LABELS <MILESTONE>)`).
   - Python tests go to `tests/`; GPU-only tests skip without CUDA.
   - Run it and see it fail for the right reason.
4. **Implement the smallest change** that makes the test pass. Keep files under ~400 lines and functions under ~60.
5. **Run the checks** for every part you touched:
   - Python: `uv run ruff check src tests`, `uv run basedpyright`, `uv run pytest -q -p no:cacheprovider -k "not real_cuda"`.
   - C++ (when `native/` exists): `cmake --workflow --preset check` (plan §8.1).
   - Frontend (when the TS frontend exists): `pnpm check` (plan §10.9).
6. **Done means:** all checks green, the acceptance test passes, no new suppressions (`# type: ignore`, `# noqa`, `NOLINT`, `eslint-disable`, skips), no edits to protected files (fixtures, goldens, configs, CI) unless the task asked for it.
7. **Commit** with Conventional Commits and push the `agent/*` branch. Do not open a merge yourself unless asked.
8. **Report:** what changed, which tests prove it, what you could not verify (hardware, listening, GPU), and any plan ambiguity you hit.

If the plan and the code disagree, or the task needs a new dependency or a change to a protected file, stop and ask.
