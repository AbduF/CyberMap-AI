# CyberMap AI on Raspberry Pi 3 Model B+ - complete setup

Target: Raspberry Pi 3 Model B+ (BCM2837B0, 4x Cortex-A53 @ 1.4 GHz, 1 GB RAM, 100 Mbit Ethernet).
Result: a 24/7 SOC wall dashboard at ~55 MB server RAM with smooth 24 fps canvas animation.

## Step 1 - Flash the OS

1. Download **Raspberry Pi Imager**: https://www.raspberrypi.com/software/
2. Choose **Raspberry Pi OS (64-bit) - Lite** (no desktop; kiosk optional later).
   64-bit is recommended: the same image also runs on Pi 4/5.
3. In Imager press `Ctrl+Shift+X` (OS customization):
   - set hostname, e.g. `cybermap`
   - enable SSH and set username/password
   - configure Wi-Fi if you will not use Ethernet (Ethernet preferred: real 100 Mbit)
4. Flash the microSD card (8 GB class 10 is enough), insert, boot.

## Step 2 - First login and base packages

```bash
ssh pi@cybermap          # or ssh pi@<ip>
sudo apt update && sudo apt full-upgrade -y
sudo apt install -y python3-venv git
```

Optional but recommended on 1 GB RAM:

```bash
# 16 MB GPU memory is plenty for headless; frees ~100 MB
echo "gpu_mem=16" | sudo tee /etc/rpi-eeprom-overrides.conf >/dev/null 2>&1
sudo raspi-config nonint do_memory_split 16 2>/dev/null || true
```

## Step 3 - Get CyberMap AI

```bash
cd ~
git clone https://github.com/AbduF/CyberMap-AI.git
cd CyberMap-AI
```

## Step 4 - One-shot install (recommended)

```bash
bash deploy/install_pi.sh
```

This creates `.venv`, installs requirements, runs the test suite, installs the systemd
service (`deploy/cybermap-ai.service`), enables it on boot, and prints the dashboard URL:

```
http://<pi-ip>:8000
```

Find the IP with `hostname -I`.

## Step 4b - Manual install (if you prefer each step)

```bash
cd ~/CyberMap-AI
python3 -m venv .venv
.venv/bin/pip install --upgrade pip
.venv/bin/pip install -r requirements.txt
.venv/bin/python -m pytest tests/ -q        # 12 tests should pass
./run_pi.sh                                 # foreground test run
# Ctrl+C to stop, then install the service:
sudo cp deploy/cybermap-ai.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now cybermap-ai
journalctl -u cybermap-ai -f                # watch logs
```

> The bundled systemd unit assumes user `pi` and path `/home/pi/CyberMap-AI`.
> Different? Edit `User=` and `WorkingDirectory=`/`ExecStart=` paths.

## Step 5 - Service management

```bash
sudo systemctl status cybermap-ai
sudo systemctl restart cybermap-ai
sudo systemctl disable --now cybermap-ai    # remove from boot
```

## Step 6 (optional) - Kiosk mode: dashboard on a TV/monitor at boot

Installs a minimal desktop + Chromium in fullscreen kiosk mode.

```bash
sudo apt install -y --no-install-recommends xserver-xorg raspberrypi-ui-mods chromium-browser
sudo raspi-config nonint do_boot_behaviour B4      # boot to desktop
sudo tee /etc/xdg/lxsession/LXDE-pi/autostart >/dev/null <<'EOF'
@xset s off
@xset -dpms
@xset s noblank
@chromium-browser --kiosk --noerrdialogs --disable-infobars \
  --disable-gpu-compositing --check-for-update-interval=31536000 \
  http://127.0.0.1:8000
EOF
```

Reboot. Chromium eats ~300-400 MB, so keep the server limits already set in the
service file (`MemoryMax=350M`, 2 gunicorn workers). With `zram` enabled the
1 GB unit handles server + kiosk comfortably:

```bash
sudo apt install -y zram-tools
```

On first boot of the kiosk, the dashboard auto-detects the Pi (4 CPU cores)
and switches itself into `perf-low` mode: backdrop blur off, 24 fps cap,
reduced animations.

## Step 7 - Verify performance on YOUR unit

```bash
sudo apt install -y python3-pip
python3 -m pip install --user requests
python3 scripts/benchmark.py --base http://127.0.0.1:8000
```

Paste the results into docs/PERFORMANCE.md to keep the project record updated.

## Practical limits of the Pi 3 B+

| Resource | Budget on this device |
| --- | --- |
| Server RAM | ~55 MB (2 gunicorn workers, SSE stream included) |
| CPU | ~1-3% idle ticking, ~40-80 req/s burst for JSON APIs |
| Network | 1 MB speed test takes ~0.1-3 s depending on link (Ethernet/Wi-Fi) |
| Chromium kiosk | +300-400 MB - use zram, close other apps |

## Updating

```bash
cd ~/CyberMap-AI
git pull
sudo systemctl restart cybermap-ai
```

If you edited `.env`, it survives updates (gitignored).
