# 🛠️ Deaf-Mute Assistance Device — Software Guide

This document covers the setup, execution, and troubleshooting for the software components of the project, including the Raspberry Pi edge device, the backend server, and the mobile companion application.

---

## ⚙️ Installation & Setup

### 1. Repository Synchronization
Use this script to deploy code from your development machine to the Raspberry Pi.
```bash
cd /Deaf-Mute-Assistance-Device/Software
./sync_to_pi.sh
# password: <pi password>
```

### 2. Pi Side Setup (Edge)
Run these commands on the Raspberry Pi after syncing the code.
```bash
cd PI-Side/
python3 -m venv venv                # create venv
source venv/bin/activate            # activate venv
pip install -r requirements.txt     # install requirements 
```

### 3. Server Side Setup (Backend)
Recommended environment: Python 3.12.9 managed via `pyenv`.
```bash
# Install pyenv (Simple Python Version Management)
curl https://pyenv.run | bash

# Add to fish config (adjust if using bash/zsh)
echo 'set -gx PATH "$HOME/.pyenv/bin" $PATH' >> ~/.config/fish/config.fish
echo 'pyenv init - | source' >> ~/.config/fish/config.fish
exec fish

# Install and set local python version
pyenv install 3.12.9
pyenv local 3.12.9

# Setup virtual environment
python3 -m venv venv                # create venv
source venv/bin/activate.fish       # activate venv
pip install -r requirements.txt     # install requirements

# Optional: Remove pyenv from config if needed
# nano ~/.config/fish/config.fish
```

### 4. Mobile App Setup
Ensure you have `bun` and `expo-cli` installed.
```bash
cd MobileApp
bun install
```

---

## 🚀 Running the Project

### Phase 1: Start the Backend Server
```bash
cd Server-Side
python3 pipeline.py
```

### Phase 2: Start the Raspberry Pi Pipeline
First, sync the latest code and SSH into the Pi.
```bash
# Sync from your laptop
cd PI-Side
PI=smartglass-pi@192.168.1.65 ./sync_to_pi.sh

# SSH into Pi
ssh smartglass-pi@192.168.1.65
# password: <pi password>

# Execute pipeline
cd ~/PI-Side
source venv/bin/activate

# Option A: Normal Operation (Requires Backend Server IP)
python3 pipeline.py --server-ip 192.168.1.12

# Option B: Run without Sign Language features
python3 pipeline.py --no-asl
```

### Phase 3: Run the Mobile Application
```bash
cd MobileApp

# Option A: Run preview on connected mobile device
npx expo run:android

# Option B: Build the production APK
cd android && ./gradlew assembleRelease -x lint -x lintVitalAnalyzeRelease -PreactNativeArchitectures=arm64-v8a
```

---

## 🔧 Raspberry Pi Operations

### Access & File Transfer
*   **SSH Access:** `ssh smartglass-pi@192.168.1.65`
#### from local machine to pi
*   **Transfer File:** `scp /path/to/local/file.txt smartglass-pi@192.168.1.65:/home/smartglass-pi/`
*   **Transfer Folder:** `scp -r /path/to/local/folder smartglass-pi@192.168.1.65:/home/smartglass-pi/`
#### from pi to local machine
*   **Transfer File:** `scp smartglass-pi@192.168.1.65:/path/to/remote/file.txt /path/to/local/destination/`
*   **Transfer Folder:** `scp -r smartglass-pi@192.168.1.65:/path/to/remote/folder /path/to/local/destination/`

### System Configuration
*   **Interface Management:** `sudo raspi-config` (Go to **Interface Options**)
    *   Enable **VNC** (Remote Desktop)
    *   Enable **SSH** (Terminal Access)
    *   Enable **Camera**, **SPI** (for 2.4" OLED), **I2C** (for 0.96" OLED)
*   **Get IPv4 Address:** `ip -4 addr`

### Troubleshooting & Credentials
*   **Check Username:** `whoami`
*   **Reset Password:** `sudo passwd username`

---

## 🧪 Hardware Testing & Features

### Camera
*   **Capture Photo:** `rpicam-still -o test.jpg`
*   **Live Stream Video:** `python live-feed/main.py` (Access at `http://192.168.1.65:5000/`)

### OLED Display
*   **Single Device Test:** `python3 OLED/OLED.py`
*   **Run Clock with Parameters:**
    ```bash
    python3 clock.py --display ssd1306 --interface i2c --i2c-port 1 --i2c-address 0x3C
    ```
*   **Concurrent Run (Cam + LCD):**
    ```bash
    python3 CAM/CAM.py & python3 OLED/OLED.py
    ```

### Audio (Microphone Array)
*   **Record Stereo (2 mics):**
    ```bash
    arecord -D hw:0,0 -c 2 -r 16000 -f S32_LE -d 5 stereo_test.wav
    ```

### Edge Pipeline Verification
Run these commands on the Pi to verify the split architecture constraints:
*   **Should fail (missing IP):**
    ```bash
    python3 PI-Side/pipeline.py
    ```
*   **Should succeed (no ASL):**
    ```bash
    python3 PI-Side/pipeline.py --no-asl
    ```
*   **Should succeed (normal):**
    ```bash
    python3 PI-Side/pipeline.py --server-ip 192.168.1.12
    ```

---

## 🛠️ Development Utilities

### Local Servers (Bun)
```bash
# Hot-reload development servers
bun --hot server/src/index.ts
bun --hot web/server.ts
```

### Process Management
```bash
# Kill server running on port 8001
lsof -ti:8001 | xargs kill 
```

---

## 🔗 Useful Links

| Topic | Link |
| :--- | :--- |
| **Pi Setup** | [How to setup pi using imager](https://www.youtube.com/watch?v=RV0saVGXQ5k) |
| **Pi Zero 2W Pinout** | [GPIO pinout & specs](https://www.etechnophiles.com/rpi-zero-2w-board-layout-pinout-specs-price/) |
| **OLED (I2C)** | [Enable I2C Guide](https://robu.in/raspberry-pi-zero-2w-how-to-enable-i2c) \| [Video](https://www.youtube.com/watch?v=3IhnewigIqk) |
| **ASR Model** | [Whisper-large-v3 (HuggingFace)](https://huggingface.co/openai/whisper-large-v3?utm_source=chatgpt.com) |
| **Pi Networking** | [Connect Pi using LAN](https://www.youtube.com/watch?v=F5OYpPUJiOw) |
| **Live Stream** | [Flask Live Feed GitHub](https://github.com/shashank-shark/rasp-live-feed-flask) \| [Video](https://www.youtube.com/watch?v=j8AsTq0R2yg) |
