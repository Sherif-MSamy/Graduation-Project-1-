import asyncio
import sys
import os
import time
import logging
from typing import Any
from bless import (
    BlessServer,
    BlessGATTCharacteristic,
    GATTCharacteristicProperties,
    GATTAttributePermissions
)
from PIL import Image, ImageDraw, ImageFont

# 1. Arabic Libraries (like write-on-lcd.py)
try:
    import arabic_reshaper
    from bidi.algorithm import get_display
    ARABIC_SUPPORT = True
except ImportError:
    ARABIC_SUPPORT = False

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
        # Initialize LCD
        self.disp = LCD_2inch4.LCD_2inch4()
        self.disp.Init()
        self.disp.clear()
        
        # Native resolution is 240x320, so canvas for landscape is 320x240
        self.canvas_width = self.disp.height 
        self.canvas_height = self.disp.width 
        
        # Display State
        self.current_text = ""
        self.font_size = 25
        self.brightness = 100
        
        # Priority for fonts that handle mixed Arabic/English well
        # NotoSansArabic first for best Arabic support
        self.font_paths = [
            "/usr/share/fonts/truetype/noto/NotoSansArabic-Regular.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
            "/usr/share/fonts/truetype/freefont/FreeSans.ttf",
            "/usr/share/fonts/liberation/LiberationSans-Regular.ttf"
        ]
        self.font_path = self._find_font()
        
        # Initial Welcome Screen
        self.update_display("Ready for Glass...")

    def _find_font(self):
        """Finds the first available font from the list."""
        for path in self.font_paths:
            if os.path.exists(path):
                print(f"Using font: {path}")
                return path
        print("Warning: No preferred fonts found, falling back to default.")
        return None

    def wrap_text(self, text, font, max_width):
        """Wraps text to fit within a given width."""
        if not text:
            return []
        words = text.split(' ')
        lines = []
        current_line = []
        for word in words:
            test_line = ' '.join(current_line + [word])
            # Get width using textbbox
            bbox = font.getbbox(test_line)
            w = bbox[2] - bbox[0]
            if w <= max_width:
                current_line.append(word)
            else:
                if current_line: lines.append(' '.join(current_line))
                current_line = [word]
        if current_line: lines.append(' '.join(current_line))
        return lines

    def update_display(self, text_to_show=None):
        """Redraws the LCD with current text and settings."""
        if text_to_show is None:
            text_to_show = self.current_text

        # Create Image
        image = Image.new("RGB", (self.canvas_width, self.canvas_height), "BLACK")
        draw = ImageDraw.Draw(image)
        
        # Load Font
        try:
            if self.font_path:
                font = ImageFont.truetype(self.font_path, self.font_size)
            else:
                font = ImageFont.load_default()
        except Exception as e:
            print(f"Font error: {e}")
            font = ImageFont.load_default()

        # 1. Wrap the text (Logical Order)
        wrapped_lines = self.wrap_text(text_to_show, font, self.canvas_width - 20)

        # 2. Process Arabic/BiDi for each line individually (like write-on-lcd.py)
        display_lines = []
        if ARABIC_SUPPORT:
            for line in wrapped_lines:
                try:
                    reshaped = arabic_reshaper.reshape(line)
                    bidi_line = get_display(reshaped)
                    display_lines.append(bidi_line)
                except Exception:
                    display_lines.append(line)
        else:
            display_lines = wrapped_lines

        # Calculate layout
        ascent, descent = font.getmetrics()
        line_height = ascent + descent + 5
        
        # Keep only the last lines that fit on the screen for real-time scrolling
        max_lines = max(1, self.canvas_height // line_height)
        display_lines = display_lines[-max_lines:]
        
        total_h = len(display_lines) * line_height
        y = (self.canvas_height - total_h) / 2
        
        # Brightness to Color mapping
        b_val = int(255 * (self.brightness / 100.0))
        text_color = (b_val, b_val, b_val)

        for line in display_lines:
            # Re-calculate width for visual line centering
            bbox = font.getbbox(line)
            line_w = bbox[2] - bbox[0]
            x = (self.canvas_width - line_w) / 2
            draw.text((x, y), line, fill=text_color, font=font)
            y += line_height

        # Rotate 90 for the physical LCD driver
        final_image = image.rotate(90, expand=True)
        self.disp.ShowImage(final_image)

    def write_request(self, characteristic: BlessGATTCharacteristic, value: Any, **kwargs):
        """Callback triggered when phone app sends data."""
        try:
            data = value.decode('utf-8')
            
            # Handle commands
            if data.startswith("cmd:"):
                parts = data.split(":")
                if parts[1] == "brightness":
                    self.brightness = int(parts[2])
                    print(f"Set brightness to {self.brightness}")
                elif parts[1] == "font":
                    self.font_size = int(parts[2])
                    print(f"Set font size to {self.font_size}")
            else:
                # Transcription data
                # Reset buffer if it gets too long to prevent lag
                if len(self.current_text) > 400:
                    self.current_text = self.current_text[-200:]
                
                # Add a space if needed to prevent words from sticking together
                if self.current_text and not self.current_text.endswith(" ") and not data.startswith(" "):
                    self.current_text += " "
                
                self.current_text += data
                print(f"Received text: {data}")
            
            # Trigger immediate UI refresh
            self.update_display()
            
        except Exception as e:
            print(f"Error handling request: {e}")

async def main():
    # 1. Initialize logic
    server_logic = LCDWhisperServer()
    
    # 2. Setup BLE Server
    server = BlessServer(name="EchoVision Glasses")
    server.read_request_func = lambda char: b""
    server.write_request_func = server_logic.write_request

    # 3. Add Service and Characteristic
    await server.add_new_service(SERVICE_UUID)
    char_flags = (
        GATTCharacteristicProperties.write | 
        GATTCharacteristicProperties.write_without_response
    )
    permissions = (
        GATTAttributePermissions.readable | 
        GATTAttributePermissions.writeable
    )
    await server.add_new_characteristic(
        SERVICE_UUID, CHARACTERISTIC_UUID, char_flags, None, permissions
    )

    # 4. Start Server
    await server.start()
    print("=== Smart Glass Bluetooth Receiver Active ===")
    print("Waiting for connection from phone app...")
    
    try:
        while True:
            # Keep process alive
            await asyncio.sleep(1)
    except KeyboardInterrupt:
        print("\nShutting down receiver...")
    finally:
        await server.stop()
        server_logic.disp.module_exit()

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    try:
        asyncio.run(main())
    except Exception as e:
        print(f"Critical Error: {e}")
