#!/usr/bin/env python3
"""Consistency and review checks for the skills in this repo.

Usage (from the repository root):
  python3 maintenance/check.py                 # print the report
  python3 maintenance/check.py --out FILE      # write it to FILE (used by the workflow)

Errors (exit status 1, the workflow fails):
  - a skill folder without a SKILL.md, or whose frontmatter is not valid YAML
  - a frontmatter `name` that differs from the folder name, or no `description`
  - a skill missing from the README's "Skills in this repo" list, or a name in
    that list with no folder
  - a file the SKILL.md refers to (scripts/..., references/..., template/...,
    assets/...) that is not in the skill's folder
  - a skill missing from maintenance/skills.yml, or a skills.yml entry with no folder
  - CITATION.cff that is not valid YAML or repeats a key

Warnings (reported, do not fail):
  - the number of agents in a skill's description differs from the README table
  - reviews overdue or due within 30 days
  - skills changed after the release date in CITATION.cff (time for a new release)

Needs Python 3.9+ and PyYAML.
"""
from __future__ import annotations

import argparse
import datetime as dt
import os
import re
import subprocess
import sys

import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKILLS = os.path.join(ROOT, "Skills")
TODAY = dt.date.today()
DUE_SOON_DAYS = 30


class UniqueKeyLoader(yaml.SafeLoader):
    """A YAML loader that rejects repeated keys instead of silently keeping the last."""


def _no_duplicates(loader, node, deep=False):
    seen = set()
    for key_node, _ in node.value:
        key = loader.construct_object(key_node, deep=deep)
        if key in seen:
            raise yaml.constructor.ConstructorError(
                None, None, f"key '{key}' appears more than once", key_node.start_mark)
        seen.add(key)
    return loader.construct_mapping(node, deep)


UniqueKeyLoader.add_constructor(yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, _no_duplicates)


def git_last_changed(path: str) -> dt.date | None:
    try:
        out = subprocess.run(["git", "log", "-1", "--format=%cs", "--", path], cwd=ROOT,
                             capture_output=True, text=True, check=True).stdout.strip()
    except (subprocess.CalledProcessError, FileNotFoundError):
        return None
    return dt.date.fromisoformat(out) if out else None


def add_months(d: dt.date, months: int) -> dt.date:
    y, m = divmod(d.month - 1 + months, 12)
    for day in (d.day, 30, 29, 28):
        try:
            return dt.date(d.year + y, m + 1, day)
        except ValueError:
            continue
    raise ValueError(d)


def frontmatter(text: str):
    m = re.match(r"^---\s*\n(.*?)\n---\s*(\n|$)", text, re.S)
    if not m:
        return None, "no frontmatter (the file must start with a --- block)"
    try:
        data = yaml.load(m.group(1), Loader=UniqueKeyLoader)
    except yaml.YAMLError as e:
        return None, f"frontmatter is not valid YAML: {str(e).splitlines()[0]}"
    if not isinstance(data, dict):
        return None, "frontmatter is not a mapping"
    return data, None


def readme_skill_list(readme: str) -> set[str]:
    """Names in backticks on the bullet lines of the 'Skills in this repo' section."""
    m = re.search(r"^## Skills in this repo\s*$(.*?)^## ", readme, re.S | re.M)
    if not m:
        return set()
    names = set()
    for line in m.group(1).splitlines():
        if line.lstrip().startswith("- "):
            names.update(re.findall(r"`([a-z0-9][a-z0-9-]*)`", line))
    return names


def readme_agent_counts(readme: str) -> dict[str, int]:
    """From the review table: | `/name` | what | agents | report |"""
    counts = {}
    for m in re.finditer(r"^\|\s*`/([a-z0-9-]+)`\s*\|[^|]*\|\s*(\d+)\s*\|", readme, re.M):
        counts[m.group(1)] = int(m.group(2))
    return counts


REF_RE = re.compile(r"^((?:scripts|references|template|assets)/[A-Za-z0-9_.\-/]*[A-Za-z0-9_\-/])")


def file_refs(text: str) -> set[str]:
    """Paths into the skill folder, written in `backticks` or as a markdown link target.
    Plain prose such as "trim at references/appendix" is not a path."""
    fenced = re.findall(r"^```[^\n]*\n(.*?)^```", text, re.S | re.M)
    rest = re.sub(r"^```[^\n]*\n.*?^```", "", text, flags=re.S | re.M)
    spans = fenced + re.findall(r"`([^`\n]+)`", rest) + re.findall(r"\]\(([^)\s]+)\)", rest)
    refs = set()
    for span in spans:
        for word in re.split(r"[\s=]+", span):
            # "<this skill's folder>/scripts/install.py" -> "scripts/install.py"
            word = word.split(">/")[-1].strip("\"'(),;:")
            m = REF_RE.match(word)
            if m:
                refs.add(m.group(1))
    return refs


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out")
    args = ap.parse_args()

    errors: list[str] = []
    warnings: list[str] = []
    overdue: list[str] = []
    due_soon: list[str] = []

    folders = sorted(d for d in os.listdir(SKILLS) if os.path.isdir(os.path.join(SKILLS, d)))
    readme = open(os.path.join(ROOT, "README.md"), encoding="utf-8").read()
    listed = readme_skill_list(readme)
    agent_counts = readme_agent_counts(readme)

    # --- SKILL.md files ----------------------------------------------------
    for name in folders:
        path = os.path.join(SKILLS, name, "SKILL.md")
        if not os.path.isfile(path):
            errors.append(f"`Skills/{name}/` has no SKILL.md.")
            continue
        text = open(path, encoding="utf-8").read()
        fm, problem = frontmatter(text)
        if problem:
            errors.append(f"`{name}`: {problem}.")
            continue
        if fm.get("name") != name:
            errors.append(f"`{name}`: frontmatter name is `{fm.get('name')}`, but the folder is `{name}`. "
                          "Claude Code uses the name, so the two must match.")
        desc = fm.get("description")
        if not desc or not str(desc).strip():
            errors.append(f"`{name}`: frontmatter has no description, so Claude cannot tell when to use it.")
        for ref in sorted(file_refs(text)):
            if not os.path.exists(os.path.join(SKILLS, name, ref)):
                errors.append(f"`{name}`: SKILL.md refers to `{ref}`, which is not in `Skills/{name}/`.")
        m = re.search(r"\b(\d+)-agent\b", str(desc or ""))
        if m and name in agent_counts and int(m.group(1)) != agent_counts[name]:
            warnings.append(f"`{name}`: the description says {m.group(1)} agents, the README table says "
                            f"{agent_counts[name]}. Make them agree (if the extra one is the verification "
                            "pass, say so in one of them).")

    # --- README ------------------------------------------------------------
    for name in folders:
        if name not in listed:
            errors.append(f"`{name}` is not in the README's \"Skills in this repo\" list.")
    for name in sorted(listed - set(folders)):
        errors.append(f"The README lists `{name}`, but there is no `Skills/{name}/` folder.")

    # --- Review dates --------------------------------------------------------
    inv_path = os.path.join(ROOT, "maintenance", "skills.yml")
    inv = (yaml.safe_load(open(inv_path, encoding="utf-8")) or {}).get("skills", {}) or {}
    for name in folders:
        if name not in inv:
            errors.append(f"`{name}` is not in `maintenance/skills.yml`. Add it with a review_every "
                          "and last_reviewed date.")
    for name, entry in inv.items():
        if name not in folders:
            errors.append(f"`maintenance/skills.yml` has `{name}`, but there is no `Skills/{name}/` folder.")
            continue
        last, every = (entry or {}).get("last_reviewed"), (entry or {}).get("review_every")
        if not isinstance(last, dt.date) or not isinstance(every, int):
            errors.append(f"`maintenance/skills.yml`: `{name}` needs last_reviewed (YYYY-MM-DD) and "
                          "review_every (months).")
            continue
        due = add_months(last, every)
        if due < TODAY:
            overdue.append(f"- [ ] **{name}**: due {due.isoformat()}, last reviewed {last.isoformat()}")
        elif (due - TODAY).days <= DUE_SOON_DAYS:
            due_soon.append(f"- [ ] {name}: due {due.isoformat()}")

    # --- CITATION.cff --------------------------------------------------------
    cff_path = os.path.join(ROOT, "CITATION.cff")
    if os.path.exists(cff_path):
        try:
            cff = yaml.load(open(cff_path, encoding="utf-8"), Loader=UniqueKeyLoader) or {}
        except yaml.YAMLError as e:
            errors.append(f"`CITATION.cff` is not valid: {' '.join(str(e).split())}. GitHub's "
                          "\"Cite this repository\" button and Zenodo need it to parse.")
            cff = {}
        released = cff.get("date-released")
        if isinstance(released, str):
            try:
                released = dt.date.fromisoformat(released)
            except ValueError:
                released = None
        if isinstance(released, dt.date):
            changed = [n for n in folders if (git_last_changed(f"Skills/{n}") or released) > released]
            if changed:
                warnings.append(
                    f"Skills changed since the release in CITATION.cff (version {cff.get('version')}, "
                    f"{released.isoformat()}): {', '.join(f'`{n}`' for n in changed)}. When you are happy "
                    "with them, make a new GitHub release so Zenodo archives the current version, and "
                    "update version and date-released in CITATION.cff.")

    # --- Report --------------------------------------------------------------
    lines = [f"# Skills maintenance report, {TODAY.isoformat()}", ""]
    if not (errors or warnings or overdue or due_soon):
        lines += ["Everything checks out: the skills, README and citation agree, and nothing is due for review.", ""]
    if errors:
        lines += ["## Problems to fix", ""] + [f"- {e}" for e in errors] + [""]
    if overdue or due_soon:
        lines += ["## Reviews", ""]
        if overdue:
            lines += ["Overdue:", ""] + overdue + [""]
        if due_soon:
            lines += [f"Due in the next {DUE_SOON_DAYS} days:", ""] + due_soon + [""]
        lines += ["A review means running the skill on a real test document in the current Claude Code. "
                  "Afterwards, set its `last_reviewed` in `maintenance/skills.yml` to today's date.", ""]
    if warnings:
        lines += ["## Worth a look", ""] + [f"- {w}" for w in warnings] + [""]
    lines += ["---", "_Generated by `maintenance/check.py`. See `maintenance/README.md`._"]
    text = "\n".join(lines) + "\n"

    needs_action = bool(errors or warnings or overdue or due_soon)
    if args.out:
        with open(args.out, "w", encoding="utf-8") as f:
            f.write(text)
        gh_out = os.environ.get("GITHUB_OUTPUT")
        if gh_out:
            with open(gh_out, "a") as f:
                f.write(f"needs_action={'true' if needs_action else 'false'}\n")
    else:
        print(text)
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
