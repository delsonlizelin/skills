# Skills

A personal collection of reusable agent skills.

| Skill | Purpose |
| --- | --- |
| [IBM design](ibm-design/SKILL.md) | IBM Design Language and Carbon styling, with tokens, templates, rendering, and audit helpers. Imported from `ibm-design-v1.0.0.zip` (v1.0.0). |
| [Visual design principles](visual-design-principles/SKILL.md) | Create and critique visual compositions using hierarchy, grouping, spacing, typography, color, and imagery. Imported from `visual-design-principles.zip`. |
| [Grilling](grilling/SKILL.md) | Stress-test a plan or conduct an explicit decision interview, one consequential question at a time. Includes the [grill-me alias](grill-me/SKILL.md). |
| [Tufte data visualization](tufte-data-viz/SKILL.md) | Design truthful, concise charts and tables with a locked white-ground serif house style (`scripts/tufte_mpl.py`), Cobalt Clarity + A-share tokens, warn-only QC, and optional IBM styling. |
| [Clear writing](clear-writing/SKILL.md) | Write, revise, review, and explain while preserving meaning, evidence, and the intended voice. |
| [Wait-what](wait-what/SKILL.md) | Diagnose a reader's stopping point and repair the explanation through clear-writing. |
| [Copilot session](copilot-session/SKILL.md) | Find, inspect, create, and relay to Copilot conversations, with optional persistent Bark monitoring. |
| [Model audit](model-audit/SKILL.md) | Review instructions, settings, and personal skills after a model upgrade. Uses the current session model and defaults to a read-only audit. |

## Install

Clone the repository and copy the skill folders into your agent’s skills directory. For Claude Code, using the path expected by the IBM skill:

```sh
git clone https://github.com/delsonlizelin/skills.git
mkdir -p ~/.claude/skills
cp -R skills/ibm-design skills/visual-design-principles skills/grilling skills/grill-me skills/tufte-data-viz skills/clear-writing skills/wait-what skills/copilot-session skills/model-audit ~/.claude/skills/
```

For Codex, copy the same folders into `${CODEX_HOME:-$HOME/.codex}/skills/`. The supplied IBM instructions contain `~/.claude/skills/ibm-design` paths; when using another location, resolve those paths against the actual installed `ibm-design` folder.

Read each `SKILL.md` for usage. IBM design is intended for explicit IBM / Carbon / Plex requests. Its font installer and rendering helpers have additional setup requirements documented in the skill; visual design principles uses only its bundled references.

Keep `wait-what` beside `clear-writing`, and `grill-me` beside `grilling`. The aliases route to the shared workflows rather than introducing separate editing or interview passes. Tufte works without IBM; when both are requested, keep `ibm-design` beside `tufte-data-viz`.

Tufte bundles its Matplotlib styling and warn-only QC engine at `tufte-data-viz/scripts/tufte_mpl.py`, so it requires no private machine paths. Tested on Python 3.11+ with `matplotlib` 3.10+, `numpy`, and `Pillow`. From the installed `tufte-data-viz` directory, run the minimal example and synthetic regression suite with:

```sh
PYTHONPATH="$PWD/scripts${PYTHONPATH:+:$PYTHONPATH}" python examples/matplotlib-minimal.py
PYTHONPATH="$PWD/scripts${PYTHONPATH:+:$PYTHONPATH}" python -m unittest discover -s tests -v
```

Exact house typography expects `Noto Serif CJK` installed locally; when absent, `tufte_mpl` falls back to `DejaVu Serif` and emits a `font-fallback` warning (pass custom font paths via `tufte_style(extra_font_paths=[...])`). Explicit HTML/SVG/JS guidance lives in the opt-in `tufte-data-viz/references/web.md`.

Copilot session requires Python 3.11+ and PyYAML for transcript discovery and reading. Set the examples’ `skill_dir` to its actual installation directory. Live VS Code relay additionally uses `websockets` and depends on the installed agent-host protocol. Phone alerts require a separately installed and configured adjacent `bark-notify` skill and its `requests` dependency; it is not bundled here. The monitoring service example uses Linux user systemd. Read-only snapshots do not require Bark. The watcher detects user questions, tool/path/URL permissions and plan-review prompts immediately; its focused tests run with `python -m unittest discover -s copilot-session/tests -v`. Project-session access and safe CLI relaying are covered in `copilot-session/references/cli-relay.md`.

## Contents and maintenance

Each root-level skill folder includes a `SKILL.md` entry point and its supporting resources. The original design-skill archive contents are preserved; the ZIP files themselves are not duplicated in the repository. The four additional workflows come from the maintained shared skills, with the Matplotlib helper bundled and host-specific references adapted for distribution. Copilot session is also adapted from the maintained shared skill, with portable example paths and private session details removed. Add future skills as separate folders using the same layout.

Third-party assets and sources retain their respective terms and attribution; see the bundled references and file headers.
