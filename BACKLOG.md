# BACKLOG

Work that is planned but not started in this repo. Supports: Claude Code (the items change Claude Code settings and shared rules).

How to use this file:

- Add one section for each item, with a short ID (`B-001`, `B-002`, ...). Never reuse an ID.
- Give each item a status: `Idea`, `Trial`, `Ready`, `In progress` or `Done`.
- Delete an item when its work is merged to `main`. Move any decision that a reader could not recover into a rule in `instructions/`.
- Keep `HANDOFF.md` for the live state of the current session. Keep this file for work that is still to do.

## Index

| ID | Item | Status |
| --- | --- | --- |
| [B-001](#b-001-remove-the-ask-list-from-project-claudesettingsjson) | Remove the `ask` list from project `.claude/settings.json` | Trial (Preference+) |

---

## B-001: Remove the `ask` list from project `.claude/settings.json`

Move every `ask` entry to `allow`.

**Status:** Trial. Shipped in Preference+ (PR #222 to `staging`, PR #223 to `main`, 2026-11-28). It is ready to roll out to other projects. It is not yet in the Gwin_Shared default rules. Add it to the defaults only if the Preference+ trial works.

**Type:** Permissions config and docs. No app code, database or user-facing change.

**Owner decision:** Yes, for Preference+. The owner asked for it explicitly. Do not apply it to a project without that project owner's yes.

### What the change does

- Move every entry in `permissions.ask` to the end of `permissions.allow`. Keep the original order.
- Remove the `ask` key.
- Do not change `deny`. Deny rules still win over allow rules.

### Effect

These commands run with no permission prompt:

- `git push`
- `gh pr merge` and `gh api`
- `gh pr review --approve`
- `node`, `python`, `npx` and `curl`
- test, dev and install commands
- the GitHub connector tools `merge_pull_request`, `push_files` and `create_or_update_file`

A command that no `allow` or `deny` rule matches still prompts. Examples are `git reset` and `git rebase`.

The `deny` rules still block:

- force pushes
- pushes to `main`
- the `rm -rf` spellings
- destructive connector tools

### Risks to state in the project's `CLAUDE.md`

1. Nothing in the merge or push path prompts. "Author is not promoter" and "owner-only release to `main`" hold by convention only.
2. A push with an option in front, such as `git -c x=y push origin HEAD:main`, does not match a `git push ...` deny rule. It runs with no prompt.
3. An allowed interpreter (`node`, `python3`, `npx`) or the Chrome extension can run any command. That can include the denied commands.
4. The safety classifier can flag a subagent merge as "Merge Without Review" or "Self-Modification". Verify the PR state and the review comment yourself before you act on the subagent's report.

### Steps for each project

1. Get the project owner's explicit yes.
2. Branch off `staging`. Move the entries with a script, not by hand, so that no entry is lost:

   ```bash
   python -c "import json;p='.claude/settings.json';d=json.load(open(p,encoding='utf-8'));pm=d['permissions'];a=pm.pop('ask',[]);pm['allow']+=[x for x in a if x not in pm['allow']];d['permissions']={'allow':pm['allow'],'deny':pm['deny']};open(p,'w',encoding='utf-8',newline='\n').write(json.dumps(d,indent=2,ensure_ascii=False)+'\n')"
   ```

3. Make sure that:
   - the result parses as JSON
   - the new `allow` list is the old `allow` list plus the old `ask` list
   - the `deny` list did not change
4. Rewrite the project's permissions text in `CLAUDE.md` and in any pipeline doc:
   - Say that there is no `ask` list.
   - List what now runs with no prompt and what still prompts.
   - Write out risks 1 to 3.
   - Remove all "`ask`-gated" and "one prompt per merge" wording.
5. Bump the `HANDOFF.md` `Last updated` line if the project has a freshness gate.
6. Open a PR to `staging`. A fresh-context review must re-check step 3. Then do the normal owner-gated promotion to `main`.
7. Remember that the new settings apply only to sessions that start after the merge.

### Gwin_Shared changes to consider

Do these only after the Preference+ trial works.

- **Rule text.** In `instructions/11-github-connector-limits.md`, or in a new permissions rule, write down two things:
  - Removing `ask` is a per-project owner choice.
  - The four risks above.
- **Pipeline kit.** The kit ships an `ask` list and describes it. Update these files in [gwin-claude-agent-pipeline-kit](https://github.com/mylifehealthorg/gwin-claude-agent-pipeline-kit): `pipeline-kit/SETUP.md`, `CLAUDE-pipeline-block.md`, `KNOWN-GAPS.md` and `INSTALL-PROMPT.md`. Decide one of two options:
  - The kit keeps `ask` as the default.
  - The kit offers the no-`ask` setup as an option.
- **Install prompt.** Update `INSTALL-PROMPT.md` in this repo if the kit changes its default.
- **New rule for all projects.** Always verify a subagent's merge independently. Check the PR state, the review comment and the deploy status.

### Rollback

Restore `.claude/settings.json` and the docs text from the commit before the change. Do it in a PR through `staging`.

### Open decisions

- Does the Preference+ trial last long enough to judge? Suggested: one full release cycle with no unreviewed merge.
- Which option does the kit use: keep `ask` as the default, or offer no-`ask` as an option?
