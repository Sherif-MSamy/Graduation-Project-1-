# Raspberry Pi Notes

## Useful Links

- How to setup pi using imager [LINK](https://www.youtube.com/watch?v=RV0saVGXQ5k)
- RPI Zero 2W GPIO pinout [LINK](https://www.etechnophiles.com/rpi-zero-2w-board-layout-pinout-specs-price/)
- The 0.96inch LCD uses 4PIN interface [LINK](https://robu.in/raspberry-pi-zero-2w-how-to-enable-i2c) [Video](https://www.youtube.com/watch?v=3IhnewigIqk)
- Whisper-large-v3 [LINK](https://huggingface.co/openai/whisper-large-v3?utm_source=chatgpt.com)
- Connect Pi using LAN [LINK](https://www.youtube.com/watch?v=F5OYpPUJiOw)
- Cam as live stream [LINK](https://github.com/shashank-shark/rasp-live-feed-flask) [Video](https://www.youtube.com/watch?v=j8AsTq0R2yg)

---

## System Info & Configuration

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

---

## Virtual Environment Setup on Pi

1. **Create the virtual environment:**
   ```bash
   python3 -m venv ~/gp_env
   ```
2. **Activate it** (you'll need to do this every time you open a new terminal):
   ```bash
   source ~/gp_env/bin/activate
   ```
3. **Install packages:**
   ```bash
   pip install bless arabic-reshaper python-bidi
   ```
4. **To run your script later:**
   ```bash
   ~/gp_env/bin/python Software/MobileApp/receiver/gui_receiver.py
   ```

---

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