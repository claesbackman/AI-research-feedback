# Using AI to get feedback on your research

A collection of [Claude Code](https://claude.ai/code) skills for academic research review: a full referee-style review of a paper, a quick check of its argument, a review of the code behind it, a review of a pre-analysis plan, and a review of a grant proposal.

This is a fork of [claesbackman/AI-research-feedback](https://github.com/claesbackman/AI-research-feedback), developed by [Claes Bäckman](https://claesbackman.com). The fork adds two things to the paper reviews:

- **Theory mode.** `review-paper`, `review-paper-light`, and `review-paper-code` can review analytical (game-theoretic, modelling) papers as well as empirical ones.
- **Accounting journals.** `review-paper` knows the standards of `TAR`, `JAR`, `JAE`, `CAR`, `RAST`, and `AOS`.

The original repository contains further skills (slide decks, policy briefs, a paper website, and others) that are not part of this fork.


## Skills in this repo

Each skill lives in its own folder under `Skills/` with a single `SKILL.md` file.

| Command | What it does | Agents | Report |
|---|---|---|---|
| `/review-paper` | Full referee-style review of a paper, including six diagnostic questions on the contribution and a verification pass that removes wrong and marginal findings. Empirical and theory mode | 7 + 1 verification | `PRE_SUBMISSION_REVIEW_[date].md` |
| `/review-paper-light` | Fast check of the contribution and of claims that go beyond the evidence or the proven results. Empirical and theory mode | 2 | `QUICK_REVIEW_[date].md` |
| `/review-paper-code` | Paper–code reproducibility and alignment review. Empirical and theory mode | 2 | `code_review_report.md` |
| `/review-pap` | Pre-analysis plan review covering specification completeness, identification, statistical analysis, and implementation | 6 | `PAP_REVIEW_[date].md` |
| `/review-grant` | Grant proposal panel review covering significance, innovation, design, feasibility, budget logic, and team | 6 | `GRANT_PROPOSAL_REVIEW_[date].md` |


## How the skills work

These are [Claude Code skills](https://code.claude.com/docs/en/skills). A skill is a folder containing a `SKILL.md` file, installed under `~/.claude/skills/<name>/` and invoked by typing `/<name>` (for example, `/review-paper`) inside Claude Code.

A global install (`~/.claude/skills/`) is available in every project. A project-local install (`.claude/skills/`) applies only to that repository.

All five skills set `disable-model-invocation: true`, so they run only when you explicitly type their `/` command. Claude will never launch a multi-agent review on its own.

Each skill launches several specialised review agents in parallel and consolidates their findings into a single prioritised report. Reports are saved under `reviews/` in the project folder, with the date in the filename and `-v2`, `-v3`, and so on appended when a file already exists. Keeping reports in their own subfolder means they cannot contaminate future runs. The skills read only the document's own source files and ignore old drafts, response letters, and previous review reports.


## Installation

### Everything at once

**With a terminal (macOS, Linux, WSL).** One line installs all five skills globally:

```bash
git clone --depth 1 https://github.com/yashoff/AI-research-feedback.git /tmp/airf && mkdir -p ~/.claude/skills && cp -R /tmp/airf/Skills/. ~/.claude/skills/ && rm -rf /tmp/airf
```

Re-run the same line later to update.

**Without a terminal (Windows Explorer, macOS Finder).** [Download the repository as a zip](https://github.com/yashoff/AI-research-feedback/archive/refs/heads/main.zip), unzip it, and copy each folder inside `Skills/` (for example `review-paper`) into `~/.claude/skills/`. That is a hidden folder in your user folder, `C:\Users\you\.claude\skills` on Windows and `/Users/you/.claude/skills` on macOS. Restart Claude Code afterwards.

### One skill at a time

Replace `<name>` with the skill's folder name (`review-paper`, `review-paper-light`, `review-paper-code`, `review-pap`, or `review-grant`):

```bash
mkdir -p ~/.claude/skills/<name> && curl -o ~/.claude/skills/<name>/SKILL.md \
  https://raw.githubusercontent.com/yashoff/AI-research-feedback/main/Skills/<name>/SKILL.md
```

For a project-local install, use `.claude/skills/<name>` as the target instead of `~/.claude/skills/<name>`.

> **Already installed these as slash commands?** Earlier versions of this repo installed each skill as `~/.claude/commands/<name>.md`. Custom commands and skills have merged in Claude Code, so those files keep working and still provide `/<name>`. To avoid two definitions of the same command, delete the old `~/.claude/commands/<name>.md` file after installing the skill version.


## Review mode: theory vs. empirical

`review-paper`, `review-paper-light`, and `review-paper-code` run in one of two modes.

- **Empirical mode** is the original behaviour: identification, causal overclaiming, regression specifications, and tables.
- **Theory mode** retargets the review for analytical papers: whether the prose claims more than the propositions prove, whether proofs and assumptions hold up, and whether the model is the right abstraction for the question.

Set the mode with a `--theory` or `--empirical` flag, which may appear in any position. If no flag is given, the skill auto-detects from the paper (proof and proposition environments and equilibrium language → theory; regression tables and estimation language → empirical) and falls back to empirical when signals are mixed. For reliability, pass the flag explicitly until you have seen auto-detection behave on your papers.


## `review-paper` — Pre-Submission Referee Report

Simulates the scrutiny of a specific journal's editorial board. Seven review agents run in parallel, a verification agent then removes findings that are wrong, marginal, or duplicated, and what remains is consolidated into one report.

| Agent | Empirical mode | Theory mode |
|---|---|---|
| 1 | Spelling, grammar, and academic style | Same |
| 2 | Internal consistency and cross-reference verification | Same |
| 3 | Unsupported claims and identification integrity | Claim discipline: prose that claims more than the results prove, comparative statics without derivation, equilibrium-selection and existence/uniqueness overreach |
| 4 | Mathematics, equations, and notation | Proofs, assumption invocation, boundary cases, and equilibrium-concept consistency |
| 5 | Tables, figures, and their documentation | Same, reinterpreted for calibration plots and region diagrams |
| 6 | Referee assessment: identification, required analyses, literature positioning, journal fit | Referee assessment: modelling credibility, required extensions, literature positioning, journal fit |
| 7 | Contribution assessment (six diagnostic questions) | Same questions, applied to the model and its results |
| Verification | Checks every critical and major finding against the paper and drops, downgrades, or merges it | Same, checked against the stated results and proofs |

**Usage:**

```text
/review-paper
/review-paper QJE
/review-paper JF path/to/main.tex
/review-paper --theory TAR path/to/main.tex
/review-paper JAE --empirical path/to/main.tex
```

**Supported journals:**

| Category | Journals |
|---|---|
| Top-5 economics | `AER`, `QJE`, `JPE`, `Econometrica`, `REStud` |
| Finance | `JF`, `JFE`, `RFS`, `JFQA` |
| Macro | `AEJMacro`, `JME`, `RED` |
| Accounting | `TAR`, `JAR`, `JAE`, `CAR`, `RAST`, `AOS` |

If no journal is specified, the skill applies high general standards without a specific journal persona. If no path is provided, it auto-detects the main `.tex` file and follows its `\input{}` graph.

**Output:** `reviews/PRE_SUBMISSION_REVIEW_[YYYY-MM-DD].md`.

**Source of the contribution questions.** The six questions Agent 7 asks about a paper's contribution are from Jason Fletcher, ["How to Write a Top-5 Paper: A Case Study"](https://jasonmfletcher.substack.com/p/how-to-write-a-top-5-paper-a-case).

**Customization:**

- Add journals or fields by editing the recognized journal names list in the skill file.
- Add project-specific context in your prompt or in a local `CLAUDE.md` file.


## `review-paper-light` — Quick Paper Check

A fast 2-agent check for a paper that is still moving, designed for quick iteration before a full review.

| Agent | Empirical mode | Theory mode |
|---|---|---|
| A | Contribution, identification, and required analyses | Contribution, modelling credibility, and required additions (a missing robustness result, an unproven existence claim) |
| B | Causal overclaiming and unsupported claims | Claim discipline: prose exceeding proven results, comparative statics without derivation, equilibrium-selection and existence/uniqueness overreach |

**Usage:**

```text
/review-paper-light
/review-paper-light path/to/main.tex
/review-paper-light --theory path/to/main.tex
```

**Output:** `reviews/QUICK_REVIEW_[YYYY-MM-DD].md`.


## `review-paper-code` — Paper-Code Reproducibility Review

Discovers the main LaTeX paper and the code behind it, checks reproducibility and code quality, maps the paper's claims to the code, and writes a constructive report with strengths, gaps to verify, and next steps.

In **empirical mode** the code is the analysis code. In **theory mode** the code is the paper's numerical and analytical support: calibration scripts, numerical-example generators, equilibrium and threshold computation, symbolic derivations, and figure-producing scripts.

| Area | Empirical focus | Theory focus |
|---|---|---|
| Paper discovery | Main `.tex` file and included sections | Same |
| Code discovery | Stata, R, Python in analysis folders | Adds Julia, MATLAB, Mathematica/Wolfram, notebooks |
| Reproducibility | Paths, seeds, outputs, dependencies, run order | Parameter values match the paper, seeds for stochastic steps, figures regenerated, numerical-method robustness, symbolic checks, environment capture |
| Code quality | Structure, commented-out code, opaque transforms | Same, plus convergence, tolerance, and multiplicity handling and magic constants |
| Alignment | Tables, variables, sample restrictions, methods, clustering, fixed effects | Propositions, numerical examples, figures, thresholds and equilibria, parameter consistency |

**Usage:**

```text
/review-paper-code
/review-paper-code path/to/main.tex
/review-paper-code path/to/main.tex path/to/code_dir
/review-paper-code path/to/main.tex path/to/code_dir full
/review-paper-code --theory path/to/main.tex path/to/code_dir
```

The default depth, `main`, focuses on the main scripts and core outputs. `full` reviews every detected code file in scope.

**Output:** `reviews/code_review_report.md`.


## `review-pap` — Pre-Analysis Plan Review

A 6-agent review of a pre-analysis plan (PAP). The skill auto-detects the main PAP and supporting files, then evaluates writing quality, specification completeness, internal consistency, identification strategy, statistical analysis, implementation details, and registry or journal fit.

**Usage:**

```text
/review-pap
/review-pap AEA
/review-pap QJE path/to/pap.tex
```

**Supported targets:**

- Trial registries: `AEA`, `EGAP`, `OSF`, `ClinicalTrials`, `ISRCTN`
- Journal standards: `AER`, `QJE`, `JPE`, `RESTUD`, `AEJ`, `JEEA`
- General standards: `top-journal` (default), `working-paper`

**Supporting files it can inspect:** power calculations and sample-size worksheets, survey instruments, randomization protocols and sampling frames, code skeletons and mock tables, data dictionaries, and ethics materials.

**Output:** `reviews/PAP_REVIEW_[YYYY-MM-DD].md`.


## `review-grant` — Grant Proposal Review

A 6-agent panel review of a grant proposal. The skill auto-detects the main proposal and supporting documents, then evaluates clarity, compliance signals, internal consistency, significance, innovation, research design, feasibility, budget logic, team readiness, and fit to the target funder or program.

**Usage:**

```text
/review-grant
/review-grant NSF
/review-grant ERC path/to/proposal.pdf
```

**Supported funders/programs:** `NSF`, `NIH`, `ERC`, `HorizonEurope`, `major-funder` (default), `foundation`.

**Supporting files it can inspect:** budgets and budget justifications, timelines and workplans, biosketches and CVs, data-management and mentoring plans, facilities statements, letters of support, and appendices.

**Output:** `reviews/GRANT_PROPOSAL_REVIEW_[YYYY-MM-DD].md`.


## Requirements

- [Claude Code](https://code.claude.com/docs) with access to the `general-purpose` subagent.
- The paper reviews expect a LaTeX paper. `review-paper-code` also needs the code: Stata, R, or Python in empirical mode; Python, Julia, MATLAB, or Mathematica calibration or symbolic code in theory mode.
- The pre-analysis plan and grant reviews accept `.md`, `.txt`, or `.tex`, and will attempt `.pdf` and `.docx` while noting any accessibility limits.


## Credit and license

The skills were created by [Claes Bäckman](https://claesbackman.com); see the [original repository](https://github.com/claesbackman/AI-research-feedback) for the full collection and how to cite it. Theory mode and the accounting-journal standards were added in this fork.

MIT — free to use, adapt, and share.
