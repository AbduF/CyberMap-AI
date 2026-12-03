# Publishing CyberMap AI (github.com/AbduF/CyberMap-AI)

The repository now hosts the complete v1.0.3 build: Flask backend (`app.py`,
`core/`), the glass-bento dashboard (`templates/`, `static/`), tests, deploy
kit, Windows packaging and the QA/security review. This guide covers syncing
your local copy with the published repo and the everyday update flow.

> **Windows user?** This guide is written for bash/Linux/macOS. The complete
> PowerShell version of the same flow (identity, auth, venv, push, releases,
> Pi deploy from Windows) lives in
> [docs/GITHUB_UPLOAD_POWERSHELL.md](GITHUB_UPLOAD_POWERSHELL.md), and
> `run_windows.ps1` at the repo root runs the app in one command.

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

## 2. Sync your local copy with the published repo

If your local folder is older than the published build:

```bash
cd CyberMap-AI                # your local project folder
git remote add origin https://github.com/AbduF/CyberMap-AI.git   # once
git fetch origin
git stash                     # park any local edits you want to keep
git pull origin main --rebase
git stash pop                 # re-apply your edits, resolve if prompted
```

If you started from scratch locally, replace the folder contents instead -
clone the published repo to a second directory and copy your changes over.
The included `.gitignore` already excludes virtualenvs, secrets, logs and
caches. Never commit a real `.env` - only `.env.example`.

## 3. Push your changes

```bash
git add .
git status                    # sanity check: no .venv, no .env, no __pycache__
git commit -m "describe your change"
git push origin main
```

## 4. Verify on GitHub

Open https://github.com/AbduF/CyberMap-AI - the README shows the dashboard
screenshots, `app.py`, `core/`, `static/`, `templates/`, `deploy/`, `packaging/`,
`docs/`, `tests/`.

**Screenshots:** `docs/screenshots/dashboard-en.png` / `dashboard-ar.png` /
`dashboard-mobile.png` are referenced by the README. If they are missing in
your local copy, drag-and-drop the PNGs into `docs/screenshots/` via the GitHub
web UI (Add file -> Upload files) - they are binary assets, easiest added
through the browser.

Check the **Actions** tab: the CI workflow runs pytest automatically on every
push (the workflow ships at `packaging/windows/ci.yml`; move it to
`.github/workflows/ci.yml` in your local copy if GitHub has not picked it up
yet - workflow files can only be added by a push from your authenticated git
client).

## 5. Recommended repository settings

- **Description:** `Global cyber attack radar dashboard - Flask + zero-dependency JS canvas UI, EN/AR bilingual, tuned for Raspberry Pi 3 B+`
- **Topics:** `cybersecurity`, `dashboard`, `threat-intelligence`, `flask`, `raspberry-pi`, `data-visualization`, `arabic`, `soc`
- **Branch protection** (optional): require the CI check before merging to `main`
- Create a release tag:

```bash
git tag -a v1.0.3 -m "First public release"
git push origin v1.0.3
```

## 6. Everyday update flow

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
| `repository not found` | Check spelling of `AbduF/CyberMap-AI` and your access rights |
| `! [rejected] main` | Local and remote diverged: `git pull origin main --rebase` then push |
| Large files warning | None expected; the largest file is the 55 KB world map |
