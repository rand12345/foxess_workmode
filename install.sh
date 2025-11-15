#!/bin/bash

# Installation script for FoxESS Workmode Switcher

echo "FoxESS Workmode Switcher - Installation Script"
echo "=============================================="
echo ""

# Ask for Home Assistant config directory
read -p "Enter your Home Assistant config directory path (e.g., /config or ~/.homeassistant): " HA_CONFIG

# Expand ~ to home directory
HA_CONFIG="${HA_CONFIG/#\~/$HOME}"

# Check if directory exists
if [ ! -d "$HA_CONFIG" ]; then
    echo "Error: Directory $HA_CONFIG does not exist!"
    exit 1
fi

# Create custom_components directory if it doesn't exist
mkdir -p "$HA_CONFIG/custom_components"

# Copy the integration
echo "Copying integration files to $HA_CONFIG/custom_components/foxess_workmode/"
cp -r custom_components/foxess_workmode "$HA_CONFIG/custom_components/"

if [ $? -eq 0 ]; then
    echo ""
    echo "✓ Installation successful!"
    echo ""
    echo "Next steps:"
    echo "1. Restart Home Assistant"
    echo "2. Go to Settings → Devices & Services"
    echo "3. Click 'Add Integration'"
    echo "4. Search for 'FoxESS Workmode Switcher'"
    echo "5. Enter your API key and device serial number"
else
    echo ""
    echo "✗ Installation failed!"
    exit 1
fi
