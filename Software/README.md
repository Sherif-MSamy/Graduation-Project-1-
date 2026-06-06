# Deaf-Mute Assistance Device — Software

# Prerequisites
```bash
# copy codes to PI side
cd /Deaf-Mute-Assistance-Device/Software

./sync_to_pi.sh
# password: <pi password>

---------------------------------

# PI Side
cd PI-Side/

python3 -m venv venv                # create venv

source venv/bin/activate            # active venv

pip install -r requirements.txt     # install requirements 

---------------------------------

# Server Side
curl https://pyenv.run | bash       # Simple Python Version Management: pyenv

echo 'set -gx PATH "$HOME/.pyenv/bin" $PATH' >> ~/.config/fish/config.fish

echo 'pyenv init - | source' >> ~/.config/fish/config.fish

exec fish

pyenv install 3.12.9

pyenv local 3.12.9

python3 -m venv venv                # create venv

source venv/bin/activate.fish       # active venv

pip install -r requirements.txt     # install requirements

nano ~/.config/fish/config.fish     # remove the pyenv from fish if u need
```

# Run Project

### Server Side
```bash
cd Server-Side

cp Sign2Speech-Server/.env.example Sign2Speech-Server/.env
# Edit .env and add your GEMINI_API_KEY

python3 pipeline.py
```

| Service | Port | URL |
|---|---|---|
| ASL (sign language) | 8001 | `ws://0.0.0.0:8001/ws` |
| STT (speech-to-text) | 3000 | `ws://0.0.0.0:3000` |
| MJPEG stream | 5000 | `http://0.0.0.0:5000/video_feed` |

### Pi Side (Raspberry Pi)
```bash
# Sync code to Pi first (run from your laptop)
cd PI-Side
PI=smartglass-pi@192.168.1.65 ./sync_to_pi.sh

# Then SSH into Pi
ssh smartglass-pi@192.168.1.65
# password: <pi password>

cd ~/PI-Side
source venv/bin/activate

# Run all Pi services locally (ASL runs on Pi too)
python3 pipeline.py

# Or run PiCam pointing to a remote ASL server
python3 pipeline.py --asl-remote 192.168.1.12
```

### Mobile APP
```bash
cd MobileApp

# run preview on mobile
bun install
npx expo run:android

# build the apk
bun install
npx expo prebuild
cd android && ./gradlew assembleRelease -x lint -x lintVitalAnalyzeRelease -PreactNativeArchitectures=arm64-v8a
```

## Useful Links

- How to setup pi using imager [LINK](https://www.youtube.com/watch?v=RV0saVGXQ5k)
- RPI Zero 2W GPIO pinout [LINK](https://www.etechnophiles.com/rpi-zero-2w-board-layout-pinout-specs-price/)
- The 0.96inch LCD uses 4PIN interface [LINK](https://robu.in/raspberry-pi-zero-2w-how-to-enable-i2c) [Video](https://www.youtube.com/watch?v=3IhnewigIqk)
- Whisper-large-v3 [LINK](https://huggingface.co/openai/whisper-large-v3?utm_source=chatgpt.com)
- Connect Pi using LAN [LINK](https://www.youtube.com/watch?v=F5OYpPUJiOw)
- Cam as live stream [LINK](https://github.com/shashank-shark/rasp-live-feed-flask) [Video](https://www.youtube.com/watch?v=j8AsTq0R2yg)

---
# Raspberry Pi Notes

### Forgotten Username on Pi:
```bash
whoami
```

### Forgotten Password on Pi:
```bash
sudo passwd username
```

### Get IPv4 on Pi:
```bash
ip -4 addr
```

### Enable VNC & Interfaces (Virtual Control):
```bash
sudo raspi-config
```
You will see a blue menu screen select **Interface Options**. Select what you want to enable, For example:
- **VNC** → Enable (for remote desktop)
- **SSH** → Enable (for terminal access)
- **Camera**
- **SPI** → Enable for 2.4 inch OLED
- **I2C** → Enable for 0.96 inch OLED

---

## SSH Access

```bash
ssh smartglass-pi@192.168.1.65
```

---

## File Transfer (SCP)

### Send from local machine to Pi OS:
```bash
scp /path/to/local/file.txt smartglass-pi@192.168.1.65:/home/smartglass-pi/
```

### Send a whole folder:
```bash
scp -r /path/to/local/folder smartglass-pi@192.168.1.65:/home/smartglass-pi/
```

## Pi Camera

### Take a photo:
```bash
rpicam-still -o test.jpg
```

### Take a video (live feed):
```bash
python live-feed/main.py
```
From local machine open `http://192.168.1.65:5000/`.

---

## OLED Display

### Run python code on 0.96 inch OLED:
```bash
python3 clock.py --display ssd1306 --interface i2c --i2c-port 1 --i2c-address 0x3C
```

---

## Local Server

```bash
bun --hot server/src/index.ts
bun --hot web/server.ts
```

---

## Run Camera & LCD Codes Simultaneously

```bash
python3 CAM/CAM.py & python3 OLED/OLED.py
```

## Record from two mics

```bash
arecord -D hw:0,0 -c 2 -r 16000 -f S32_LE -d 5 stereo_test.wav
```

## Kill server

```bash
lsof -ti:8001 | xargs kill 
```