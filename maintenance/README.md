# Skills maintenance

Checks that keep the skills, the README and the citation in step, and remind you when a skill is due for a test run.

## What happens automatically

**On every push and pull request** (`.github/workflows/maintenance.yml`), `check.py` makes sure that:

- every folder in `Skills/` has a `SKILL.md` with valid frontmatter, a `name` that matches the folder, and a `description`;
- every skill appears in the README's "Skills in this repo" list, and every skill named there has a folder;
- every file a `SKILL.md` points to (`scripts/…`, `references/…`, `template/…`, `assets/…`) is in the skill's folder;
- every skill has an entry in `skills.yml`;
- `CITATION.cff` parses.

If any of these fails, the run fails and GitHub emails you.

**Every Monday morning**, the same check runs and adds:

- skills whose review is overdue or due within 30 days;
- a mismatch between the number of agents in a skill's description and in the README table;
- skills changed since the release date in `CITATION.cff`, as a reminder to make a new release so that Zenodo archives the current version.

The result appears as one GitHub issue labelled `maintenance`. The issue is updated weekly and closed automatically when nothing is left to do. To run it now, open **Actions**, choose **Skills maintenance**, and click **Run workflow**.

## What you do

**Review a skill** when it comes up: run it on a real test document in the current Claude Code, check that it works and that the output is still good, and fix the `SKILL.md` if not. Then set its `last_reviewed` in `skills.yml` to today's date.

**Add a new skill** in three places: its folder under `Skills/`, a line in the README list, and an entry in `skills.yml`. If you forget one, the check tells you.

## Running the check yourself

```bash
pip install pyyaml
python3 maintenance/check.py
```
