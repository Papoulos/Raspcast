#!/bin/bash

# Configuration
CONFIG_FILE="config.json"

# Check if jq is installed
if ! command -v jq &> /dev/null; then
    echo "Error: jq is not installed. Installing it now..."
    sudo apt-get update && sudo apt-get install -y jq
fi

# Get the owner of the directory and the config file
DIR_OWNER=$(stat -c '%u:%g' .)
FILE_OWNER=$(stat -c '%u:%g' "$CONFIG_FILE" 2>/dev/null || echo "$DIR_OWNER")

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
# Use a temporary file and restore permissions
tmp=$(mktemp)
jq --arg mp "$MOUNT_POINT" '.mount_point = $mp' "$CONFIG_FILE" > "$tmp"
if [ $? -eq 0 ]; then
    cat "$tmp" > "$CONFIG_FILE"
    rm "$tmp"
else
    echo "Error updating config.json"
    exit 1
fi

# Create symlink for darkice.cfg and ensure ownership
echo "Updating darkice.cfg symlink to $CFG_FILE"
ln -sf "$CFG_FILE" darkice.cfg
chown -h "$FILE_OWNER" darkice.cfg

# Final permission check
echo "Applying final permissions (Owner: $FILE_OWNER)..."
chown "$FILE_OWNER" "$CONFIG_FILE"
chown "$FILE_OWNER" darkice-mp3.cfg darkice-ogg.cfg
chmod 644 "$CONFIG_FILE" darkice-mp3.cfg darkice-ogg.cfg
ls -l "$CONFIG_FILE"

# Restart services
echo "Restarting services..."
sudo systemctl restart darkice
echo "Waiting for Darkice to initialize..."
sleep 5
sudo systemctl restart nest-cast

echo "Services restarted with codec: $CODEC (mount point: $MOUNT_POINT)"
