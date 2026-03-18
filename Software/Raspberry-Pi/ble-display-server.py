# Smart Glasses Bluetooth Display Server - FINAL ARABIC & ENGLISH FIX
import asyncio
import sys
import os
import logging
from typing import Any
from bless import (
    BlessServer,
    BlessGATTCharacteristic,
    GATTCharacteristicProperties,
    GATTAttributePermissions
)
from PIL import Image, ImageDraw, ImageFont

# 1. Arabic Libraries Setup
ARABIC_SUPPORT = False
try:
    import arabic_reshaper
    ARABIC_SUPPORT = True
    # Configure reshaper for maximum connectivity and ligature support
    configuration = {
        'delete_harakat': False,
        'support_ligatures': True,
        'ARABIC_RESHAPER_CONF': True
    }
    reshaper = arabic_reshaper.ArabicReshaper(configuration=configuration)
    print("SUCCESS: Arabic reshaping support initialized.")
except ImportError:
    print("CRITICAL: Missing libraries. Run: pip install arabic-reshaper")

# 2. Bluetooth UUIDs (Matching your React Native App)
SERVICE_UUID = "0000ffe0-0000-1000-8000-00805f9b34fb"
CHARACTERISTIC_UUID = "0000ffe1-0000-1000-8000-00805f9b34fb"

# 3. Setup LCD Library Path
POSSIBLE_PYTHON_ROOTS = [
    "/home/smartglass-pi/LCD-show/LCD_Module_code/LCD_Module_RPI_code/RaspberryPi/python",
    "/home/smartglass-pi/LCD-show/RaspberryPi/python",
    os.getcwd()
]

found_lib = False
for root in POSSIBLE_PYTHON_ROOTS:
    if os.path.isdir(os.path.join(root, "lib")):
        sys.path.append(root)
        found_lib = True
        break

if not found_lib:
    print("Error: Could not find 'lib' folder for LCD.")
    sys.exit(1)

from lib import LCD_2inch4

class LCDWhisperServer:
    def __init__(self):
        print("Initializing LCD hardware...")
        self.disp = LCD_2inch4.LCD_2inch4()
        self.disp.Init()
        self.disp.clear()
        
        # Internal canvas (Landscape 320x240)
        self.canvas_width = 320 
        self.canvas_height = 240 
        
        # Display State
        self.current_text = ""
        self.font_size = 30
        self.brightness = 100
        
        # Priority: DejaVuSans (Supports BOTH English and Arabic perfectly)
        self.font_paths = [
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
            "/usr/share/fonts/truetype/freefont/FreeSans.ttf",
            "DejaVuSans.ttf",
            "FreeSans.ttf"
        ]
        self.font_path = self._find_font()
        
        # Initial display
        self.update_display("EchoVision System Ready\nمرحبا بكم في نظارات إيكوفجن")

    def _find_font(self):
        """Finds the first available font from the list."""
        for path in self.font_paths:
            if os.path.exists(path):
                print(f"Font Loaded: {path}")
                return path
            local_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), os.path.basename(path))
            if os.path.exists(local_path):
                print(f"Font Loaded (Local): {local_path}")
                return local_path
        return None

    def process_arabic_line(self, text):
        """Reshapes and reverses Arabic text for RTL display on LTR hardware."""
        if not text.strip(): return ""
        try:
            # 1. Reshape connects the letters (e.g. م-ر-ح-ب-ا -> مرحبا)
            reshaped = reshaper.reshape(text)
            # 2. Manual reverse is more reliable for these LCDs than the BiDi library.
            # This puts the 'Start' shaped letter on the far right.
            return reshaped[::1]
        except:
            return text

    def update_display(self, text_to_show=None):
        """Redraws the LCD with current text and settings."""
        if text_to_show is None:
            text_to_show = self.current_text
        
        image = Image.new("RGB", (self.canvas_width, self.canvas_height), "BLACK")
        draw = ImageDraw.Draw(image)
        
        try:
            font = ImageFont.truetype(self.font_path, self.font_size) if self.font_path else ImageFont.load_default()
        except:
            font = ImageFont.load_default()

        # Split and process lines
        final_lines = []
        raw_paragraphs = text_to_show.split('\n')
        
        for p in raw_paragraphs:
            if not p.strip():
                final_lines.append("")
                continue
            
            is_arabic = any('\u0600' <= c <= '\u06FF' for c in p)
            words = p.split(' ')
            curr_line = ""
            
            for w in words:
                test_line = w if not curr_line else curr_line + " " + w
                # Test width based on how it will look
                processed_test = self.process_arabic_line(test_line) if is_arabic else test_line
                if draw.textlength(processed_test, font=font) < (self.canvas_width - 20):
                    curr_line = test_line
                else:
                    final_lines.append(self.process_arabic_line(curr_line) if is_arabic else curr_line)
                    curr_line = w
            if curr_line:
                final_lines.append(self.process_arabic_line(curr_line) if is_arabic else curr_line)

        # Center and Draw
        line_height = self.font_size + 12
        display_lines = final_lines[-(self.canvas_height // line_height):]
        y = (self.canvas_height - (len(display_lines) * line_height)) // 2
        
        color_val = int(255 * (self.brightness / 100.0))
        for line in display_lines:
            if not line:
                y += line_height
                continue
            
            w = draw.textlength(line, font=font)
            x = (self.canvas_width - w) // 2
            draw.text((x, y), line, fill=(color_val, color_val, color_val), font=font)
            y += line_height

        # Rotate for the LCD hardware orientation
        self.disp.ShowImage(image.rotate(90, expand=True))

    def write_request(self, characteristic: BlessGATTCharacteristic, value: Any, **kwargs):
        try:
            raw_data = value.decode('utf-8')
            if raw_data.startswith("cmd:"):
                parts = raw_data.split(":")
                if parts[1] == "brightness":
                    self.brightness = int(parts[2])
                elif parts[1] == "font":
                    self.font_size = int(parts[2])
                elif parts[1] == "clear":
                    self.current_text = ""
            else:
                if len(self.current_text) > 400:
                    self.current_text = self.current_text[-200:]
                self.current_text += raw_data
            
            self.update_display()
        except Exception as e:
            print(f"BLE Error: {e}")

async def main():
    print("--- EchoVision Smart Glass Server ---")
    server_logic = LCDWhisperServer()
    server = BlessServer(name="EchoVision Glasses")
    server.read_request_func = lambda char: b""
    server.write_request_func = server_logic.write_request

    await server.add_new_service(SERVICE_UUID)
    char_flags = (GATTCharacteristicProperties.write | GATTCharacteristicProperties.write_without_response)
    permissions = (GATTAttributePermissions.readable | GATTAttributePermissions.writeable)
    await server.add_new_characteristic(SERVICE_UUID, CHARACTERISTIC_UUID, char_flags, None, permissions)

    await server.start()
    print("BLE Server Started.")
    
    try:
        while True:
            await asyncio.sleep(1)
    except KeyboardInterrupt:
        pass
    finally:
        await server.stop()
        server_logic.disp.module_exit()

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    try:
        asyncio.run(main())
    except Exception as e:
        print(f"Critical Error: {e}")
