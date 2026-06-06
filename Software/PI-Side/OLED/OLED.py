#!/usr/bin/env python3
# Smart Glass BLE OLED Display Server for SSD1306 0.96"

import asyncio
import logging
from typing import Any

from bless import (
    BlessServer,
    BlessGATTCharacteristic,
    GATTCharacteristicProperties,
    GATTAttributePermissions
)

from PIL import Image, ImageDraw, ImageFont, features
import os

# OLED imports
from luma.core.interface.serial import i2c
from luma.oled.device import ssd1306

# Check if Pillow has native complex text layout (raqm + fribidi + harfbuzz)
PILLOW_HAS_RAQM = features.check("raqm") and features.check("fribidi")
if PILLOW_HAS_RAQM:
    print("Pillow raqm support enabled - using native Arabic text layout.")
else:
    print("Pillow raqm not available - falling back to arabic_reshaper + bidi.")

# Arabic support via external libraries (fallback when raqm is unavailable)
ARABIC_SUPPORT = False

if not PILLOW_HAS_RAQM:
    try:
        import arabic_reshaper
        from bidi.algorithm import get_display

        ARABIC_SUPPORT = True
        print("Arabic external support enabled.")

    except ImportError:
        print("Arabic libraries not installed.")

# BLE UUIDs
SERVICE_UUID = "0000ffe0-0000-1000-8000-00805f9b34fb"
CHARACTERISTIC_UUID = "0000ffe1-0000-1000-8000-00805f9b34fb"


class BLEOLEDServer:
    def __init__(self):

        print("Initializing SSD1306 OLED...")

        # OLED setup
        serial = i2c(port=1, address=0x3C)
        self.device = ssd1306(serial)

        self.width = 128
        self.height = 64

        self.current_text = ""
        self.font_size = 12

        # Font paths
        self.font_path = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
        self.arabic_font_path = None

        # Look for Arabic-capable fonts (needed for arabic_reshaper presentation forms)
        arabic_font_candidates = [
            "/usr/share/fonts/noto/NotoNaskhArabic-Regular.ttf",
            "/usr/share/fonts/noto/NotoSansArabic-Regular.ttf",
        ]
        for fp in arabic_font_candidates:
            if os.path.exists(fp):
                self.arabic_font_path = fp
                print(f"Found Arabic font: {fp}")
                break

        # Track client connections to clear display on connect
        self.client_connected = False

        # Brightness (0–100), applied via SSD1306 contrast (0–255)
        self._brightness = 60
        self.device.contrast(round(self._brightness * 2.55))

        # Horizontal flip for display mirroring
        self.h_flip = False

        # Show "Ready to Connect" before any client connects
        self.update_display("Ready to Connect")

    def process_arabic(self, text):

        if not ARABIC_SUPPORT:
            print("Warning: Arabic text detected but arabic_reshaper / python-bidi not available.")
            print("Install with: pip install arabic-reshaper python-bidi")
            return text

        try:
            reshaped = arabic_reshaper.reshape(text)
            bidi_text = get_display(reshaped)
            return bidi_text

        except Exception as e:
            print(f"Arabic processing error for '{text}': {e}")
            return text

    def update_display(self, text=None):

        if text is None:
            text = self.current_text

        image = Image.new("1", (self.width, self.height), 0)
        draw = ImageDraw.Draw(image)

        # Arabic text detection and font selection
        is_arabic = any('\u0600' <= c <= '\u06FF' for c in text)
        if is_arabic:
            font_path = self.arabic_font_path if self.arabic_font_path else self.font_path
            if not PILLOW_HAS_RAQM:
                text = self.process_arabic(text)
        else:
            font_path = self.font_path

        try:
            font = ImageFont.truetype(font_path, self.font_size)
        except:
            font = ImageFont.load_default()

        # Word wrapping
        words = text.split()
        lines = []
        current_line = ""

        for word in words:

            test_line = word if current_line == "" else current_line + " " + word

            width = draw.textlength(test_line, font=font)

            if width < self.width - 4:
                current_line = test_line
            else:
                lines.append(current_line)
                current_line = word

        if current_line:
            lines.append(current_line)

        # Display max lines
        max_lines = self.height // (self.font_size + 2)
        lines = lines[-max_lines:]

        y = 0

        for line in lines:

            line_width = draw.textlength(line, font=font)
            x = (self.width - line_width) // 2

            draw.text((x, y), line, fill=255, font=font)

            y += self.font_size + 2

        # Optional horizontal flip (for physically mirrored displays)
        if self.h_flip:
            image = image.transpose(Image.FLIP_LEFT_RIGHT)

        self.device.display(image)

    def on_connect(self):
        """Called when a BLE client connects."""
        self.client_connected = True
        self.current_text = "Connected"
        self.update_display()
        print("Client connected")

    def on_disconnect(self):
        """Called when a BLE client disconnects — show ready message."""
        self.client_connected = False
        self.current_text = ""
        self.update_display("Ready to Connect")
        print("Client disconnected — showing 'Ready to Connect'")

    def write_request(
        self,
        characteristic: BlessGATTCharacteristic,
        value: Any,
        **kwargs
    ):

        try:
            incoming = value.decode("utf-8")

            print(f"Received: {incoming}")

            # On first write after disconnect, show "Connected"
            if not self.client_connected:
                self.on_connect()
                if incoming == "Connected":
                    return

            # Commands
            if incoming.startswith("cmd:"):

                parts = incoming.split(":")

                if parts[1] == "clear":
                    self.current_text = ""

                elif parts[1] == "font":
                    self.font_size = int(parts[2])

                elif parts[1] == "brightness":
                    val = max(0, min(100, int(parts[2])))
                    self._brightness = val
                    self.device.contrast(round(val * 2.55))
                    print(f"Brightness set to {val}%")

            else:

                self.current_text = incoming

            self.update_display()

        except Exception as e:
            print("BLE Error:", e)


async def main():

    print("Starting BLE OLED Server...")

    oled_logic = BLEOLEDServer()

    server = BlessServer(name="OLED-PI")

    server.read_request_func = lambda char: b""

    server.write_request_func = oled_logic.write_request
    # bless does NOT support connected_callback / disconnected_callback.
    # Connection detection happens in write_request (first write = connected).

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
        SERVICE_UUID,
        CHARACTERISTIC_UUID,
        char_flags,
        None,
        permissions
    )

    await server.start()

    print("BLE Server Started.")

    try:
        while True:
            await asyncio.sleep(1)

    except KeyboardInterrupt:
        print("Stopping server...")

    finally:
        await server.stop()


if __name__ == "__main__":

    logging.basicConfig(level=logging.INFO)

    try:
        asyncio.run(main())

    except Exception as e:
        print("Critical Error:", e)