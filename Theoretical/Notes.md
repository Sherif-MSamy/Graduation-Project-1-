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