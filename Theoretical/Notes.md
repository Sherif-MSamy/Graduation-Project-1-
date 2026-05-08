* How to setup pi using imager [LINK](https://www.youtube.com/watch?v=RV0saVGXQ5k)
* RPI Zero 2W GPIO pinout [LINK](https://www.etechnophiles.com/rpi-zero-2w-board-layout-pinout-specs-price/)
* The 2.4inch LCD uses the PH2.0 8PIN interface [LINK](https://www.waveshare.com/wiki/2.4inch_LCD_Module)
* The 0.96inch LCD uses 4PIN interface [LINK](https://robu.in/raspberry-pi-zero-2w-how-to-enable-i2c) [Video](https://www.youtube.com/watch?v=3IhnewigIqk)
* Whisper-large-v3 [LINK](https://huggingface.co/openai/whisper-large-v3?utm_source=chatgpt.com)
* Connect Pi using LAN [LINK](https://www.youtube.com/watch?v=F5OYpPUJiOw)
* Cam as live stream [LINK](https://github.com/shashank-shark/rasp-live-feed-flask) [Video](https://www.youtube.com/watch?v=j8AsTq0R2yg)

## Forgot Username on pi: 
* whoami
## Forgot Password on pi:
* sudo passwd username
## get ip v4 on pi:
* ip -4 addr
## enable VNC for virtual control:
* sudo raspi-config
* You will see a blue menu screen select Interface Options
* Select what you want to enable, For example:
    - VNC → Enable (for remote desktop)
    - SSH → Enable (for terminal access)
    - Camera
    - SPI -> Enable for 2.4 inch OLED
    - I2C -> Enable for 0.96 inch OLED

## Create env on pi
    1. Create the virtual environment
        - python3 -m venv ~/gp_env
    2. Activate it (you'll need to do this every time you open a new terminal)
        - source ~/gp_env/bin/activate
    3. install packages
        - pip install bless arabic-reshaper python-bidi
    4. To run your script later:
        - ~/gp_env/bin/python Software/MobileApp/receiver/gui_receiver.py

## Access via SSH
    - ssh smartglass-pi@192.168.1.65

## Take image or video with pi-cam
    - rpicam-still -o test.jpg 
    - access live stream cam
    - python live-feed/main.py
    - from local machine open http://192.168.1.65:5000/.
    
## Run python code on 0.96 inch OLED
    - python3 clock.py --display ssd1306 --interface i2c --i2c-port 1 --i2c-address 0x3C

## Send from local machine to pi-os
    - scp /path/to/local/file.txt smartglass-pi@192.168.1.65:/home/smartglass-pi/
    - scp -r /path/to/local/folder smartglass-pi@192.168.1.65:/home/smartglass-pi/

## Run local server
    - bun --hot server/src/index.ts
    - bun --hot web/server.ts

## Run the cam/lcd codes simultaneously
    - python3 live-feed/main.py & python3 write_on_lcd/ble-display-server-0.96inch.py