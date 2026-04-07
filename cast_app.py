import pychromecast
import socket
import time
import json
import os
import signal
import sys
import logging
import threading
import subprocess
from flask import Flask, render_template, jsonify, request

# Set up logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

def get_local_ip():
    """Detect the local IP of the Raspberry Pi."""
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(('10.254.254.254', 1))
        IP = s.getsockname()[0]
    except Exception:
        IP = '127.0.0.1'
    finally:
        s.close()
    return IP

def load_config():
    """Load the configuration from a JSON file."""
    config_path = os.path.join(os.path.dirname(__file__), 'config.json')
    if os.path.exists(config_path):
        with open(config_path, 'r') as f:
            return json.load(f)
    return {
        "nest_name": "Salon",
        "icecast_port": 8000,
        "mount_point": "stream.mp3",
        "volume": 0.5,
        "codec": "MP3"
    }

class CastManager:
    def __init__(self):
        self.config = load_config()
        self.is_casting = True
        self.running = True
        self.status = "Starting..."
        self.cast_device = None
        self.browser = None
        self.thread = threading.Thread(target=self._cast_loop, daemon=True)
        self.local_ip = get_local_ip()

    def start(self):
        self.thread.start()

    def stop_cast(self):
        logging.info("Stopping cast on Nest device...")
        self.is_casting = False
        if self.cast_device and self.cast_device.media_controller:
            try:
                self.cast_device.media_controller.stop()
            except Exception as e:
                logging.error(f"Error stopping media: {e}")
        self.status = "Casting stopped"

    def resume_cast(self):
        logging.info("Resuming cast on Nest device...")
        self.is_casting = True
        self.status = "Resuming..."

    def _cast_loop(self):
        while self.running:
            if not self.is_casting:
                time.sleep(2)
                continue

            config = load_config()
            self.config = config
            nest_name = config.get("nest_name", "Salon")
            mount_point = config.get("mount_point", "stream.mp3")
            if mount_point.startswith('/'):
                mount_point = mount_point[1:]
            icecast_port = config.get("icecast_port", 8000)
            target_volume = config.get("volume", 0.5)
            codec = config.get("codec", "MP3").upper()

            stream_url = f"http://{self.local_ip}:{icecast_port}/{mount_point}"

            try:
                if not self.cast_device:
                    self.status = f"Searching for {nest_name}..."
                    chromecasts, self.browser = pychromecast.get_chromecasts()
                    self.cast_device = next((cc for cc in chromecasts if cc.name == nest_name), None)

                    if not self.cast_device:
                        self.status = f"{nest_name} not found"
                        if self.browser:
                            pychromecast.discovery.stop_discovery(self.browser)
                        time.sleep(30)
                        continue

                    self.status = f"Connecting to {nest_name}..."
                    self.cast_device.wait()

                self.status = "Connected"
                self.cast_device.set_volume(target_volume)

                mc = self.cast_device.media_controller
                mime_type = 'audio/mpeg' if codec == 'MP3' else 'audio/ogg'
                mc.play_media(stream_url, mime_type)
                self.status = "Streaming"

                if self.browser:
                    pychromecast.discovery.stop_discovery(self.browser)
                    self.browser = None

                while self.is_casting:
                    time.sleep(15)
                    if not self.cast_device.socket_client or not self.cast_device.socket_client.is_connected:
                        self.status = "Connection lost"
                        self.cast_device = None
                        break

            except Exception as e:
                logging.error(f"Cast Loop Error: {e}")
                self.status = f"Error: {str(e)}"
                if self.browser:
                    pychromecast.discovery.stop_discovery(self.browser)
                self.cast_device = None
                time.sleep(30)

cast_manager = CastManager()

app = Flask(__name__)

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/status')
def get_status():
    config = load_config()
    mount_point = config.get("mount_point", "stream.mp3")
    if mount_point.startswith('/'):
        mount_point = mount_point[1:]
    stream_url = f"http://{cast_manager.local_ip}:{config.get('icecast_port', 8000)}/{mount_point}"

    return jsonify({
        "status": cast_manager.status,
        "is_casting": cast_manager.is_casting,
        "codec": config.get("codec", "MP3"),
        "stream_url": stream_url,
        "nest_name": config.get("nest_name", "Salon")
    })

@app.route('/api/toggle_cast', methods=['POST'])
def toggle_cast():
    if cast_manager.is_casting:
        cast_manager.stop_cast()
    else:
        cast_manager.resume_cast()
    return jsonify({"success": True, "is_casting": cast_manager.is_casting})

@app.route('/api/change_codec', methods=['POST'])
def change_codec():
    new_codec = request.json.get('codec')
    if new_codec not in ['MP3', 'OGG']:
        return jsonify({"success": False, "error": "Invalid codec"}), 400

    config = load_config()
    config['codec'] = new_codec
    with open('config.json', 'w') as f:
        json.dump(config, f, indent=2)

    # Run restart_stream.sh in background to avoid blocking
    # and because it will eventually restart this service
    def restart_everything():
        time.sleep(1)
        subprocess.run(["/bin/bash", "./restart_stream.sh"])

    threading.Thread(target=restart_everything).start()
    return jsonify({"success": True, "message": "Codec changing, service restarting..."})

@app.route('/api/reconnect', methods=['POST'])
def reconnect():
    def restart_service():
        time.sleep(1)
        subprocess.run(["sudo", "systemctl", "restart", "nest-cast"])

    threading.Thread(target=restart_service).start()
    return jsonify({"success": True, "message": "Service reconnecting..."})

def signal_handler(sig, frame):
    logging.info('Shutting down Cast controller...')
    cast_manager.running = False
    sys.exit(0)

if __name__ == "__main__":
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)

    cast_manager.start()

    # Run Flask app
    # In production, you might want to use a real WSGI server
    app.run(host='0.0.0.0', port=5000, debug=False)
