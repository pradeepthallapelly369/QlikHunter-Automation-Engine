# Universal Repository, Worktree, Commit & Privacy Governance Rules

Applies to **ALL** repositories, worktrees, AI agents (Antigravity, Claude Code, Codex), and scripts on this machine (`~/.config/git/hooks/pre-push` enforces rules automatically via `git config --global core.hooksPath`).

## 1. Domain Separation & Visibility (Zero Mix-Ups)
- **One Domain = One Repo:** NEVER mix Trading, Career/Job Search, personal automation, Media, and Upstream tools in the same repository.
- **Strictly Private Domains:** Personal/private automation stays strictly isolated in private repositories and is NEVER pushed into public portfolio repositories.
- **No non-fork third-party mirrors:** Keep third-party mirrors private or in `~/repos/vendor/` rather than cluttering public portfolio listings.
- **No recursive self-submodules & no mismatched `.gitmodules` URLs.**

## 2. Standard Directory Layout (`~/repos/` & Inside Every Repo)
Inside every repository:
- `.github/workflows/` — Automated hygiene, syntax, and unit-test CI
- `tests/` — Repo hygiene, secret isolation, and unit test suite
- `docs/notes/` — Shared architecture and governance notes (`REPO_GOVERNANCE_RULES.md`)
- `.env.example`, `.gitignore`, `AGENTS.md`, `CLAUDE.md`, `README.md` at root
- **Zero loose outputs in repo root** (no `.html`, `.csv`, `.xlsx`, `.pdf`, `*_backup*.py`, dated notes).
- **Zero secrets or PII in Git** (`.env`, `*chrome_data/`, `.wwebjs_auth/`, `*.db`, `*.sqlite`, API keys, `+91` phone numbers).

## 3. Branch, Commit & PR Rules
1. **PR-only `main`/`master`:** Never push directly, never force-push, never delete `main`.
2. **Branch names:** `feat/<scope>-<desc>`, `fix/<scope>-<desc>`, `chore/<scope>-<desc>`, `docs/<scope>-<desc>`.
3. **Conventional Commits:** `<type>(<scope>): <imperative summary>` — single-purpose, clean diff, tests passing.
4. **Before every PR:** Verify `git remote -v` matches the task domain, run secret/PII scan, syntax check, unit tests, and inspect `git status`.
5. **Global Pre-Push Enforcement:** `/home/upc/.config/git/hooks/pre-push` enforces domain isolation, PR-only `main`, visibility checks, and secret/PII blocks on every repo and worktree.

## 4. Worktree & Scheduler Rules
1. Check `git remote -v` BEFORE creating a worktree, committing, or opening a PR.
2. Temporary sprint worktrees live ONLY under `~/repos/_worktrees/<repo>-<branch>`.
3. NEVER point `crontab`, `systemd`, or MCP configs at a temporary worktree; production schedules point only to canonical checkouts under `~/repos/<domain>/<repo>/`.
4. Remove/prune finished worktrees only after merge and user confirmation (`git worktree prune`).
