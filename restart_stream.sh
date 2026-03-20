#!/bin/bash

# Configuration
CONFIG_FILE="config.json"

# Check if jq is installed
if ! command -v jq &> /dev/null; then
    echo "Error: jq is not installed. Installing it now..."
    sudo apt-get update && sudo apt-get install -y jq
fi

# Get the codec from config.json
CODEC=$(jq -r '.codec' "$CONFIG_FILE")
CODEC_LOWER=$(echo "$CODEC" | tr '[:upper:]' '[:lower:]')

echo "Switching to codec: $CODEC"

# Update mount_point in config.json based on the codec
if [ "$CODEC_LOWER" == "ogg" ]; then
    MOUNT_POINT="stream.ogg"
    CFG_FILE="darkice-ogg.cfg"
else
    # Default to MP3
    MOUNT_POINT="stream.mp3"
    CFG_FILE="darkice-mp3.cfg"
fi

# Update config.json with the new mount point
tmp=$(mktemp)
jq --arg mp "$MOUNT_POINT" '.mount_point = $mp' "$CONFIG_FILE" > "$tmp" && mv "$tmp" "$CONFIG_FILE"

# Create symlink for darkice.cfg
echo "Updating darkice.cfg symlink to $CFG_FILE"
ln -sf "$CFG_FILE" darkice.cfg

# Restart services
echo "Restarting services..."
sudo systemctl restart darkice
sudo systemctl restart nest-cast

echo "Services restarted with codec: $CODEC (mount point: $MOUNT_POINT)"
