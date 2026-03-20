import pychromecast
import socket
import time
import json
import os
import signal
import sys
import logging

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
        try:
            with open(config_path, 'r') as f:
                return json.load(f)
        except PermissionError:
            logging.error(f"Permission denied when reading {config_path}")
            # Try to report owner and mode of the file
            try:
                st = os.stat(config_path)
                logging.error(f"File mode: {oct(st.st_mode)}, UID: {st.st_uid}, GID: {st.st_gid}")
                logging.error(f"Process UID: {os.getuid()}, GID: {os.getgid()}")
            except:
                pass
            raise
    return {
        "nest_name": "Salon",
        "icecast_port": 8000,
        "mount_point": "stream.mp3",
        "volume": 0.5,
        "codec": "MP3"
    }

def start_casting():
    config = load_config()
    nest_name = config.get("nest_name", "Salon")
    mount_point = config.get("mount_point", "stream.mp3")
    # Remove leading slash if present (Icecast might need it in config, but URL usually doesn't need double slash)
    if mount_point.startswith('/'):
        mount_point = mount_point[1:]
    icecast_port = config.get("icecast_port", 8000)
    target_volume = config.get("volume", 0.5)
    codec = config.get("codec", "MP3").upper()

    # Use the detected local IP to provide the stream URL to the Nest Mini
    local_ip = get_local_ip()
    stream_url = f"http://{local_ip}:{icecast_port}/{mount_point}"
    logging.info(f"Stream URL: {stream_url}")

    while True:
        cast = None
        browser = None
        try:
            logging.info(f"Searching for Google Nest Mini: {nest_name}...")

            # Using the simplified get_chromecasts() from pychromecast
            chromecasts, browser = pychromecast.get_chromecasts()
            cast = next((cc for cc in chromecasts if cc.name == nest_name), None)

            if not cast:
                logging.warning(f"Could not find {nest_name}. Retrying in 30 seconds...")
                if browser:
                    pychromecast.discovery.stop_discovery(browser)
                time.sleep(30)
                continue

            logging.info(f"Found {nest_name}!")
            cast.wait()
            logging.info(f"Connecting to {nest_name}...")

            # Set target volume (50%)
            cast.set_volume(target_volume)

            mc = cast.media_controller
            # MIME type for the Nest Mini
            mime_type = 'audio/mpeg' if codec == 'MP3' else 'audio/ogg'
            logging.info(f"Starting stream with codec: {codec} (MIME: {mime_type})")
            mc.play_media(stream_url, mime_type)

            logging.info("Streaming started.")

            if browser:
                pychromecast.discovery.stop_discovery(browser)

            # Monitor connection status through socket_client
            while True:
                time.sleep(15)
                if not cast.socket_client or not cast.socket_client.is_connected:
                    logging.warning("Connection to Nest Mini lost. Reconnecting...")
                    break

        except Exception as e:
            logging.error(f"An error occurred: {e}")
            if browser:
                pychromecast.discovery.stop_discovery(browser)
            time.sleep(30)

def signal_handler(sig, frame):
    logging.info('Shutting down Cast controller...')
    sys.exit(0)

if __name__ == "__main__":
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    start_casting()
