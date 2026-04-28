import cv2
import sys
import numpy as np
from flask import Flask, render_template, Response
from flask_basicauth import BasicAuth
import time
import subprocess

app = Flask(__name__)
app.config['BASIC_AUTH_USERNAME'] = 'pi'
app.config['BASIC_AUTH_PASSWORD'] = 'pi'
app.config['BASIC_AUTH_FORCE'] = True

basic_auth = BasicAuth(app)

@app.route('/')
@basic_auth.required
def index():
    return render_template('index.html')

def gen():
    print("Starting rpicam-vid process for MJPEG streaming...")
    # Command to stream MJPEG from the Pi camera directly to stdout
    cmd = [
        "rpicam-vid",
        "-t", "0",              # 0 means run indefinitely
        "--codec", "mjpeg",     # Use MJPEG encoder
        "--width", "640",
        "--height", "480",
        "--framerate", "30",
        "--inline",             # Useful for streaming
        "-o", "-"               # Output to stdout
    ]
    
    # We use DEVNULL for stderr to avoid clutter, and PIPE for stdout
    try:
        process = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, bufsize=10**8)
    except Exception as e:
        print(f"Failed to start rpicam-vid: {e}")
        return

    buffer = b''
    while True:
        # Read chunks from stdout
        data = process.stdout.read(8192)
        if not data:
            print("No data from rpicam-vid stream. Restarting...")
            process.kill()
            time.sleep(1)
            process = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, bufsize=10**8)
            buffer = b''
            continue
            
        buffer += data
        
        # Find start and end markers of a JPEG image
        a = buffer.find(b'\xff\xd8')
        b = buffer.find(b'\xff\xd9')
        
        if a != -1 and b != -1:
            if b > a:
                # We found a complete JPEG frame
                jpeg_bytes = buffer[a:b+2]
                buffer = buffer[b+2:]
                
                # --- FOR SIGN LANGUAGE RECOGNITION (SLR) ---
                # To process frames with OpenCV (e.g. MediaPipe for SLR later):
                # 1. Decode bytes to OpenCV frame:
                # frame = cv2.imdecode(np.frombuffer(jpeg_bytes, dtype=np.uint8), cv2.IMREAD_COLOR)
                # 2. Do hand tracking / sign language processing on `frame` here
                # 3. Encode back to JPEG:
                # _, jpeg_encoded = cv2.imencode('.jpg', frame)
                # jpeg_bytes = jpeg_encoded.tobytes()
                # --------------------------------------------
                
                yield (b'--frame\r\n'
                       b'Content-Type: image/jpeg\r\n\r\n' + jpeg_bytes + b'\r\n\r\n')
            else:
                # The end marker came before the start marker, discard corrupted data
                buffer = buffer[a:]

@app.route('/video_feed')
def video_feed():
    return Response(gen(), mimetype='multipart/x-mixed-replace; boundary=frame')

if __name__ == '__main__':
    # Threaded=True allows multiple clients, but only one rpicam-vid process runs per request!
    # For a single stream, this works well. 
    app.run(host='0.0.0.0', port=5000, debug=False, threaded=True)
