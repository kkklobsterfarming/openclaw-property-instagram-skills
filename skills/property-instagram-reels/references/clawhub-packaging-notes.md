# ClawHub Packaging Notes

Use this skill as a portable package.

## Recommended structure
- keep `SKILL.md` concise
- move execution details into `references/` and `scripts/`
- avoid extra README files inside the skill folder itself when packaging for skill marketplaces

## Marketplace readiness checklist
- clear trigger description in frontmatter
- references only for things that should be loaded on demand
- scripts for deterministic repeated tasks
- no redundant docs
- examples should be short and practical

## Publishing notes
If packaging for a public skill catalog, include only the skill directories and required bundled resources.
