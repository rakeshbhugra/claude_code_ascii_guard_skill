# Claude Code ASCII Guard Skill

A test repo for the [ASCII Guard](https://github.com/anthropics/claude-code/tree/main/skills/ascii-guard) skill in Claude Code. Contains sample ASCII diagrams to validate and fix alignment.

## What is ASCII Guard?

ASCII Guard fixes and validates alignment issues in ASCII box-drawing diagrams inside markdown code blocks. It ensures borders, corners, and content lines are consistently aligned.

## Try It Out

`auth-flow.md` contains a user authentication flow diagram using Unicode box-drawing characters. To test ASCII Guard:

**1. Break the diagram** — open `auth-flow.md` and delete or add characters inside a box border:

```
# Before (aligned)
┌───────────────────┐
│   User / Client   │
└───────────────────┘

# After (broken — right border misaligned)
┌───────────────────┐
│   User / Client  │
└───────────────────┘
```

**2. Detect the issue**

```bash
/ascii-guard --check auth-flow.md
```

**3. Fix it**

```bash
/ascii-guard auth-flow.md
```

> **Note:** ASCII Guard only works with Unicode box-drawing characters (`┌┐└┘│─`), not ASCII-style boxes (`+-|`).

## Adding Skills to Claude Code

Skills are custom extensions invoked as slash commands (e.g., `/ascii-guard`). They follow the [Agent Skills](https://agentskills.io) open standard.

### Installing ASCII Guard

Skills live in `~/.claude/skills/` (personal) or `.claude/skills/` (project-level). ASCII Guard uses the personal scope:

```
~/.claude/skills/ascii-guard/
├── SKILL.md                    # Main instructions
└── scripts/
    └── ascii_guard.py          # Python script (zero dependencies)
```

**1. Create the directory**

```bash
mkdir -p ~/.claude/skills/ascii-guard/scripts
```

**2. Add `SKILL.md`**

```yaml
---
name: ascii-guard
description: Fix and validate ASCII box-drawing diagram alignment in markdown files.
argument-hint: "[file.md]"
---

## How to Run

python3 ${SKILL_DIR}/scripts/ascii_guard.py <file.md>
python3 ${SKILL_DIR}/scripts/ascii_guard.py --check <file.md>
python3 ${SKILL_DIR}/scripts/ascii_guard.py --diff <file.md>
```

**3. Add the script**

Place `ascii_guard.py` in `~/.claude/skills/ascii-guard/scripts/`. It's pure Python 3 with no dependencies.

**4. Restart Claude Code**

After adding the skill, restart Claude Code so it picks up the new skill. Exit and re-launch `claude` in your terminal.

**5. Invoke it**

```
/ascii-guard auth-flow.md
```

Claude can also invoke the skill automatically when it detects you're working with ASCII diagrams.

### More Info

- [Claude Code Skills Docs](https://docs.anthropic.com/en/docs/claude-code/skills)
- [Agent Skills Standard](https://agentskills.io)
