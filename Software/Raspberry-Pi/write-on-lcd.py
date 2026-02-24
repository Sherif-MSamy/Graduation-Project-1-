#!/usr/bin/python
# -*- coding: UTF-8 -*-

import os
import sys 
import time
import logging
from PIL import Image, ImageDraw, ImageFont

# constant
FONT_SIZE = 25
DISPLAY_TIME = 5

# 1. Arabic Libraries
try:
    import arabic_reshaper
    from bidi.algorithm import get_display
    ARABIC_SUPPORT = True
except ImportError:
    ARABIC_SUPPORT = False

# 2. Find the lib folder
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
    print("Error: Could not find 'lib' folder.")
    sys.exit(1)

try:
    from lib import LCD_2inch4
except ImportError as e:
    print(f"Error importing LCD_2inch4: {e}")
    sys.exit(1)

def wrap_text(text, font, max_width):
    """Wraps text to fit within a given width."""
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
            if current_line:
                lines.append(' '.join(current_line))
            current_line = [word]
    
    if current_line:
        lines.append(' '.join(current_line))
    
    return lines

def process_arabic_lines(lines):
    """Reshapes and applies BiDi to each line individually."""
    processed = []
    for line in lines:
        reshaped = arabic_reshaper.reshape(line)
        bidi_line = get_display(reshaped)
        processed.append(bidi_line)
    return processed

def main():
    text_to_display = "مرحبا"
    if len(sys.argv) > 1:
        text_to_display = " ".join(sys.argv[1:])

    logging.basicConfig(level=logging.INFO)
    
    try:
        disp = LCD_2inch4.LCD_2inch4()
        disp.Init()
        disp.clear()

        # Canvas Setup (Landscape logic)
        # Native resolution is 240x320
        canvas_width = disp.height
        canvas_height = disp.width
        
        image = Image.new("RGB", (canvas_width, canvas_height), "BLACK")
        draw = ImageDraw.Draw(image)

        # Load Font
        font_path = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
        font_size = FONT_SIZE
        try:
            font = ImageFont.truetype(font_path, font_size)
        except:
            font = ImageFont.load_default()

        # 1. Wrap the text
        wrapped_lines = wrap_text(text_to_display, font, canvas_width - 20)

        # 2. Process Arabic for each line
        if ARABIC_SUPPORT:
            display_lines = process_arabic_lines(wrapped_lines)
        else:
            display_lines = wrapped_lines

        # 3. Draw lines centered
        ascent, descent = font.getmetrics()
        line_height = ascent + descent + 5
        total_h = len(display_lines) * line_height
        current_y = (canvas_height - total_h) / 2

        for line in display_lines:
            bbox = font.getbbox(line)
            w = bbox[2] - bbox[0]
            current_x = (canvas_width - w) / 2
            draw.text((current_x, current_y), line, fill="WHITE", font=font)
            current_y += line_height

        # 4. ROTATE 90 FOR LCD OUTPUT
        final_image = image.rotate(90, expand=True)
        disp.ShowImage(final_image)
        
        logging.info(f"Displaying: {text_to_display}")
        time.sleep(DISPLAY_TIME)
        disp.module_exit()

    except Exception as e:
        print(f"An error occurred: {e}")
        if 'disp' in locals():
            disp.module_exit()

if __name__ == "__main__":
    main()
