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

from PIL import Image, ImageDraw, ImageFont

# OLED imports
from luma.core.interface.serial import i2c
from luma.oled.device import ssd1306

# Arabic support
ARABIC_SUPPORT = False

try:
    import arabic_reshaper
    from bidi.algorithm import get_display

    ARABIC_SUPPORT = True
    print("Arabic support enabled.")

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

        # Font path
        self.font_path = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"

        # Initial screen
        self.update_display("BLE OLED READY")

    def process_arabic(self, text):

        if not ARABIC_SUPPORT:
            return text

        try:
            reshaped = arabic_reshaper.reshape(text)
            bidi_text = get_display(reshaped)
            return bidi_text

        except Exception:
            return text

    def update_display(self, text=None):

        if text is None:
            text = self.current_text

        image = Image.new("1", (self.width, self.height), 0)
        draw = ImageDraw.Draw(image)

        try:
            font = ImageFont.truetype(self.font_path, self.font_size)

        except:
            font = ImageFont.load_default()

        # Arabic detection
        if any('\u0600' <= c <= '\u06FF' for c in text):
            text = self.process_arabic(text)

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

        self.device.display(image)

    def write_request(
        self,
        characteristic: BlessGATTCharacteristic,
        value: Any,
        **kwargs
    ):

        try:
            incoming = value.decode("utf-8")

            print(f"Received: {incoming}")

            # Commands
            if incoming.startswith("cmd:"):

                parts = incoming.split(":")

                if parts[1] == "clear":
                    self.current_text = ""

                elif parts[1] == "font":
                    self.font_size = int(parts[2])

            else:

                self.current_text = incoming

            self.update_display()

        except Exception as e:
            print("BLE Error:", e)


async def main():

    print("Starting BLE OLED Server...")

    oled_logic = BLEOLEDServer()

    server = BlessServer(name="SmartGlass-OLED")

    server.read_request_func = lambda char: b""

    server.write_request_func = oled_logic.write_request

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