#!/bin/bash

# Update and install system dependencies
echo "Updating and installing system dependencies..."
sudo apt update
sudo apt install -y darkice icecast2 python3-pip python3-venv jq

# Get the current directory for absolute paths
INSTALL_DIR=$(pwd)
USER=$(whoami)

# Create a virtual environment for the Python script
echo "Setting up Python virtual environment..."
python3 -m venv venv
source venv/bin/activate

# Install Python dependencies
pip install pychromecast flask

# Update service files with current paths
echo "Configuring systemd service files..."
# Backup service files
cp darkice.service darkice.service.bak
cp nest-cast.service nest-cast.service.bak

sed -i "s|/home/pi|$INSTALL_DIR|g" darkice.service
sed -i "s|User=pi|User=$USER|g" darkice.service

sed -i "s|/home/pi|$INSTALL_DIR|g" nest-cast.service
sed -i "s|User=pi|User=$USER|g" nest-cast.service

# Copy service files to systemd
sudo cp darkice.service /etc/systemd/system/
sudo cp nest-cast.service /etc/systemd/system/

# Initial configuration for darkice.cfg (MP3 by default)
echo "Setting up initial darkice.cfg symlink..."
ln -sf darkice-mp3.cfg darkice.cfg

# Reload systemd and enable services
echo "Enabling services..."
sudo systemctl daemon-reload
sudo systemctl enable darkice
sudo systemctl enable nest-cast

echo "--------------------------------------------------------"
echo "Installation complete!"
echo "Please configure icecast2 if needed."
echo "Default icecast2 configuration is in /etc/icecast2/icecast.xml"
echo "Make sure the <source-password> in icecast.xml matches the password in darkice.cfg"
echo "You can start the services manually with:"
echo "sudo systemctl start darkice"
echo "sudo systemctl start nest-cast"
echo "--------------------------------------------------------"
