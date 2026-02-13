#!/bin/bash
# Setup guide for running the proxy server on Termux

echo "=== Proxy Server Setup for Termux ==="
echo ""

# Check if Python3 is installed
if ! command -v python3 &> /dev/null; then
    echo "Installing Python3..."
    pkg update
    pkg install python3
fi

echo "Creating proxy server directory..."
mkdir -p ~/proxy-server
cd ~/proxy-server

echo "Downloading proxy server script..."
# Copy the proxy_server.py to ~/proxy-server/

echo ""
echo "=== Installation Complete ==="
echo ""
echo "To run the proxy server, use:"
echo "  python3 proxy_server.py --listen-port 8888 --target-host localhost --target-port 6600"
echo ""
echo "Optional arguments:"
echo "  --listen-port PORT        : Port to listen on (default: 8888)"
echo "  --target-host HOST        : Target host (default: localhost)"
echo "  --target-port PORT        : Target port (default: 6600)"
echo "  --max-connections COUNT   : Max connections (default: 10)"
echo ""