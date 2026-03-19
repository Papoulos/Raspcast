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
        # doesn't even have to be reachable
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
    else:
        # Default configuration
        return {
            "nest_name": "Salon",
            "icecast_port": 8000,
            "mount_point": "stream.ogg",
            "volume": 0.5
        }

def start_casting():
    config = load_config()
    nest_name = config.get("nest_name", "Salon")
    mount_point = config.get("mount_point", "stream.ogg")
    icecast_port = config.get("icecast_port", 8000)
    target_volume = config.get("volume", 0.5)

    stream_url = f"http://{get_local_ip()}:{icecast_port}/{mount_point}"
    logging.info(f"Stream URL: {stream_url}")

    cast = None
    while True:
        try:
            if cast is None or not cast.is_connected:
                logging.info(f"Searching for Google Nest Mini: {nest_name}...")
                chromecasts, browser = pychromecast.get_chromecasts()
                cast = next((cc for cc in chromecasts if cc.name == nest_name), None)

                if cast:
                    logging.info(f"Found {nest_name}!")
                    cast.wait()
                    logging.info(f"Connecting to {nest_name}...")
                    cast.set_volume(target_volume)

                    mc = cast.media_controller
                    mc.play_media(stream_url, 'audio/ogg')
                    mc.block_until_active()
                    logging.info("Streaming started.")

                    # Close the browser once the cast is found to save resources
                    pychromecast.discovery.stop_discovery(browser)
                else:
                    logging.warning(f"Could not find {nest_name}. Retrying in 30 seconds...")
                    pychromecast.discovery.stop_discovery(browser)
                    time.sleep(30)
                    continue

            # Keep alive and check status
            time.sleep(15)
            if not cast.is_connected:
                logging.warning("Connection lost. Reconnecting...")
                cast = None

        except Exception as e:
            logging.error(f"An error occurred: {e}")
            cast = None
            time.sleep(30)

def signal_handler(sig, frame):
    logging.info('Shutting down...')
    sys.exit(0)

if __name__ == "__main__":
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    start_casting()
