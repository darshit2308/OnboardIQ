# GitHub Actions Setup (One-time)

## 1. Push the repo to GitHub

```bash
git init
git remote add origin https://github.com/darshit2308/OnboardIQ.git
git add -A
git commit -m "chore: init OnboardIQ repo structure and tooling"
git push -u origin main
```

## 2. Add one repository secret

**Settings → Secrets and variables → Actions → New repository secret**

| Secret name | Value |
|-------------|-------|
| `GIT_EMAIL` | darshit2308@gmail.com |

## 3. Verify the workflow

**Actions → Daily Progress Commit → Run workflow** — trigger once manually to confirm it works.

## 4. What happens automatically

Every day, GitHub's servers run `infra/auto_commit.py`, create real file stubs matching that day's milestone, and commit at a randomized time. Your laptop can be off.
