# Uploading CyberMap AI to GitHub (github.com/AbduF/CyberMap-AI)

The repository exists and is currently **empty** - these steps do the first push.
All commands run from inside the project folder.

## 0. One-time Git identity (if not configured yet)

```bash
git config --global user.name  "AbduF"
git config --global user.email "AbduF@users.noreply.github.com"
```

## 1. Authenticate (choose one)

**Option A - GitHub CLI (easiest):**

```bash
sudo apt install -y gh        # or: brew install gh / winget install GitHub.cli
gh auth login                 # choose GitHub.com -> HTTPS -> browser login
```

**Option B - Personal Access Token:**

1. GitHub -> Settings -> Developer settings -> Personal access tokens -> **Tokens (classic)**
2. Generate new token, scope: `repo`
3. Copy it - Git will ask for it as your password on push (username: `AbduF`).

**Option C - SSH key** (if you already use SSH with GitHub): switch the remote to
`git@github.com:AbduF/CyberMap-AI.git` in step 3.

## 2. Initialize the repository

```bash
cd CyberMap-AI                # the project folder
git init -b main
git add .
git status                    # sanity check: no .venv, no .env, no __pycache__
git commit -m "CyberMap AI v1.0.3 - global cyber threat radar (2026 dashboard, EN/AR, Pi-ready)"
```

The included `.gitignore` already excludes virtualenvs, secrets, logs and caches.
Never commit a real `.env` - only `.env.example`.

## 3. Connect your repo and push

```bash
git remote add origin https://github.com/AbduF/CyberMap-AI.git
git push -u origin main
```

If you use SSH instead:

```bash
git remote set-url origin git@github.com:AbduF/CyberMap-AI.git
git push -u origin main
```

## 4. Verify on GitHub

Open https://github.com/AbduF/CyberMap-AI - you should see the README with the
screenshots, `app.py`, `core/`, `static/`, `templates/`, `deploy/`, `docs/`, `tests/`.

Check the **Actions** tab: the CI workflow runs pytest automatically on every push
(the workflow file is included at `.github/workflows/ci.yml`).

## 5. Recommended repository settings

- **Description:** `Global cyber attack radar dashboard - Flask + zero-dependency JS canvas UI, EN/AR bilingual, tuned for Raspberry Pi 3 B+`
- **Topics:** `cybersecurity`, `dashboard`, `threat-intelligence`, `flask`, `raspberry-pi`, `data-visualization`, `arabic`, `soc`
- **Branch protection** (optional): require the CI check before merging to `main`
- Create a release tag:

```bash
git tag -a v1.0.3 -m "First public release"
git push origin v1.0.3
```

## 6. Everyday update flow (after the first push)

```bash
git add .
git commit -m "describe your change"
git push
```

Bump the asset version when you edit CSS/JS (`templates/index.html`,
`?v=1.0.x` strings) so browsers pick up the new files.

## 7. Deploying updates to the Pi

```bash
ssh pi@cybermap
cd ~/CyberMap-AI && git pull
sudo systemctl restart cybermap-ai
```

## Troubleshooting

| Problem | Fix |
| --- | --- |
| `support for password authentication was removed` | Use a PAT (option B) or `gh auth login` (option A) |
| `repository not found` | Create the repo on GitHub first (it must exist), check spelling of `AbduF/CyberMap-AI` |
| `! [rejected] main` | Repo is not empty anymore: `git pull origin main --rebase` then push |
| Large files warning | None expected; the largest file is the 79 KB world map |
