# CLAUDE.md — Engineering Guide (`QlikHunter-Automation-Engine`)

## Verification & PR Workflow
```bash
python3 -m unittest discover -s tests -p "test_*.py" -v
git checkout -b chore/your-change
git push -u origin chore/your-change
gh pr create --fill
```

Follow [AGENTS.md](AGENTS.md) and [docs/notes/REPO_GOVERNANCE_RULES.md](docs/notes/REPO_GOVERNANCE_RULES.md).
