# Publishing CyberMap AI from Windows PowerShell (github.com/AbduF/CyberMap-AI)

This is the Windows-native version of [GITHUB_UPLOAD_STEPS.md](GITHUB_UPLOAD_STEPS.md).
Every command runs in **PowerShell 5.1** (built into Windows 10/11) or
**PowerShell 7+** (`winget install Microsoft.PowerShell`). Git for Windows ships
Git Credential Manager, so authentication on push is a browser popup instead of
a terminal password prompt.

## 0. One-time setup

### Git identity

```powershell
git config --global user.name  "AbduF"
git config --global user.email "AbduF@users.noreply.github.com"
```

### Allow the virtualenv activation script (one-time, per user)

PowerShell blocks scripts by default. Allow locally created scripts (no admin
rights required):

```powershell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
```

### Verify the toolchain (optional GitHub CLI)

```powershell
git --version                       # 2.30+ recommended
winget install --id GitHub.cli      # optional, but easiest for auth
gh auth login                       # GitHub.com -> HTTPS -> Login with a web browser
```

## 1. Get the code

**Option A - clone the published repo (recommended):**

```powershell
Set-Location $HOME\Documents
git clone https://github.com/AbduF/CyberMap-AI.git
Set-Location CyberMap-AI
```

**Option B - publish an existing local project over the repo:**

```powershell
Set-Location <your-local-project-folder>
git init
git branch -M main
git remote add origin https://github.com/AbduF/CyberMap-AI.git
```

The included `.gitignore` already excludes virtualenvs, secrets, logs and
caches. Never commit a real `.env` - only `.env.example`.

## 2. Virtual environment + dependencies (PowerShell)

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item .env.example .env         # then edit .env with your settings
```

Run the test suite (recommended before every push):

```powershell
pip install pytest
python -m pytest tests/ -q
```

## 3. Sync your local copy with the published repo

If your local folder is older than the published build:

```powershell
git remote add origin https://github.com/AbduF/CyberMap-AI.git   # once
git fetch origin
git stash                                                        # park local edits
git pull origin main --rebase
git stash pop                                                    # re-apply your edits
```

## 4. Everyday update flow

```powershell
git add .
git status --short                # sanity check: no .venv, no .env, no __pycache__
git commit -m "describe your change"
git push origin main
```

Extra PowerShell safety net - make sure no secrets or junk are staged:

```powershell
git diff --cached --name-only | Select-String -Pattern "\.env$|\.venv|__pycache__|reports"
```

If `.env` was ever committed by mistake:

```powershell
git rm --cached .env
git commit -m "remove .env from tracking"
git push origin main
```

## 5. First publish (fresh local history)

```powershell
git add .
git commit -m "Initial commit: CyberMap AI"
git branch -M main
git push -u origin main
```

On the first push a **Git Credential Manager** window opens - sign in once with
your GitHub account. If a terminal password prompt appears instead, use a
Personal Access Token: username `AbduF`, token with `repo` scope as the password
(GitHub -> Settings -> Developer settings -> Personal access tokens).

**Screenshots and other binary assets:** commit them from PowerShell with
`git add docs/screenshots/*.png`, or drag-and-drop through the GitHub web UI
(Add file -> Upload files) - whichever is faster for you.

## 6. Release tags

```powershell
git tag -a v1.0.5 -m "Windows PowerShell tooling"
git push origin v1.0.5
```

With the GitHub CLI you can also publish the release page directly:

```powershell
gh release create v1.0.5 --title "v1.0.5 - Windows PowerShell tooling" --notes "PowerShell upload guide + run_windows.ps1 launcher"
```

## 7. Deploy updates to the Pi (from Windows)

Windows 10/11 ship a built-in OpenSSH client, so the Pi deploy runs from the
same PowerShell window:

```powershell
ssh pi@cybermap
# on the Pi:
cd ~/CyberMap-AI && git pull
sudo systemctl restart cybermap-ai
exit
```

Copy screenshots or files to the Pi without leaving PowerShell:

```powershell
scp .\docs\screenshots\dashboard-en.png pi@cybermap:/home/pi/CyberMap-AI/docs/screenshots/
```

## 8. Run the dashboard on Windows

```powershell
.\run_windows.ps1                 # venv + deps + start, all in one command
# or manually:
.\.venv\Scripts\Activate.ps1
python app.py                     # dashboard: http://localhost:8000
```

`run_windows.ps1` accepts `-Port 8010` to change the port and `-SkipInstall`
to skip the dependency check when it is already current.

## 9. PowerShell troubleshooting

| Problem | Fix |
| --- | --- |
| `running scripts is disabled on this system` | `Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser` (section 0), then re-run the activation script |
| `python` / `pip` is not recognized | Install Python 3.9+ from python.org or `winget install Python.Python.3.12`, then **reopen** the terminal |
| `support for password authentication was removed` | Use Git Credential Manager (`gh auth login`) or a PAT instead of the account password |
| `! [rejected] main` | Local and remote diverged: `git pull origin main --rebase`, resolve, push again |
| `repository not found` | Check the spelling of `AbduF/CyberMap-AI` and your access rights |
| CRLF/LF warnings on `git add` | Harmless; standardize with `git config --global core.autocrlf true` |
| Corporate proxy blocks the push | `git config --global http.proxy http://proxy.company:port` |
| `Filename too long` on checkout | `git config --global core.longpaths true` |

## 10. Recommended repository settings

Same checklist as the bash guide: description
(`Global cyber attack radar dashboard - Flask + zero-dependency JS canvas UI, EN/AR bilingual, tuned for Raspberry Pi 3 B+`),
topics (`cybersecurity`, `dashboard`, `threat-intelligence`, `flask`,
`raspberry-pi`, `data-visualization`, `arabic`, `soc`), optional branch
protection on `main`, and release tags as in section 6.
