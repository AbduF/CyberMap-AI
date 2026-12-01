CyberMap AI - Windows portable build
====================================

WHAT IS THIS FOLDER?
  A zero-install portable dashboard: embedded Python 3.12 runtime + the full
  CyberMap AI app. Nothing is installed, no admin rights, no registry changes.
  All writes stay inside this folder.

HOW TO RUN (Windows 11 x64)
  1. Copy this folder anywhere (USB stick works too).
  2. Double-click  Start-CyberMap.bat
     - a small console window shows the server log
     - your browser opens http://127.0.0.1:8000 automatically
  3. Close the console window (or press Ctrl+C in it) to stop.

  Optional: create a desktop shortcut to Start-CyberMap.bat and give it any
  icon you like - the bat is the "exe" of this bundle.

REQUIREMENTS
  - Windows 10/11 64-bit (bundled runtime is python-3.12.x embeddable, amd64)
  - ~120 MB free disk, ~55 MB RAM for the server
  - Outbound internet only for live news + speed probe (everything else
    works fully offline; cards show their honest Offline/Cached state)

CONFIGURATION (optional)
  - Copy .env.example to .env next to app/ and edit, or set environment
    variables before launching:
      CYBERMAP_AI_API_KEY   - enables the LLM assistant (any OpenAI-compatible)
      CYBERMAP_AI_BASE_URL  - default https://api.openai.com/v1
      CYBERMAP_AI_MODEL     - default gpt-4o-mini
      CYBERMAP_PORT         - default 8000
  - Without a key the assistant uses the built-in bilingual Local Analyst.

DATA HONESTY
  The attack feed is a documented statistical simulation (SIMULATED FEED
  badge in the header). News and the internet-speed card use real live data
  when the network allows.

SECURITY NOTES
  - The dashboard binds to 0.0.0.0 so wall displays on your LAN can open it;
    it is designed for trusted networks. For exposure beyond your LAN, put a
    reverse proxy with authentication in front.
  - Never commit or share a real .env file.

UNINSTALL
  Delete the folder. That's all.
