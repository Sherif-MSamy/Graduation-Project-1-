* How to setup pi using imager [LINK](https://www.youtube.com/watch?v=RV0saVGXQ5k)
* RPI Zero 2W GPIO pinout [LINK](https://www.etechnophiles.com/rpi-zero-2w-board-layout-pinout-specs-price/)
* The 2.4inch LCD uses the PH2.0 8PIN interface [LINK](https://www.waveshare.com/wiki/2.4inch_LCD_Module)
* Whisper-large-v3 [LINK](https://huggingface.co/openai/whisper-large-v3?utm_source=chatgpt.com)
* Connect Pi using LAN [LINK](https://www.youtube.com/watch?v=F5OYpPUJiOw)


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
    - SPI -> Enable (for lcd)
    - I2C

## Create env on pi
    1. Create the virtual environment
        - python3 -m venv ~/gp_env
    2. Activate it (you'll need to do this every time you open a new terminal)
        - source ~/gp_env/bin/activate
    3. Now install your packages
        - pip install bless arabic-reshaper python-bidi
    4. To run your script later:
        - ~/gp_env/bin/python Software/MobileApp/receiver/gui_receiver.py

## Access via SSH
    - ssh smartglass-pi@192.168.1.65


## Run local server
    - bun --hot server/src/index.ts
    - bun --hot web/server.ts