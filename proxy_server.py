#!/usr/bin/env python3
"""
Proxy Server for checking index messages on port 6600
Compatible with Termux and other Linux environments
"""

import socket
import threading
import sys
import argparse
from datetime import datetime
import struct

class IndexMessageProxy:
    def __init__(self, listen_port=8888, target_host='localhost', target_port=6600, max_connections=10):
        """
        Initialize the proxy server
        
        Args:
            listen_port: Port for the proxy to listen on
            target_host: Target host to forward requests to
            target_port: Target port to forward requests to (default 6600)
            max_connections: Maximum concurrent connections
        """
        self.listen_port = listen_port
        self.target_host = target_host
        self.target_port = target_port
        self.max_connections = max_connections
        self.server_socket = None
        self.running = False
        self.connection_count = 0
        self.lock = threading.Lock()
    
    def log(self, message):
        """Log message with timestamp"""
        timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        print(f"[{timestamp}] {message}", file=sys.stdout, flush=True)
    
    def handle_client(self, client_socket, client_address):
        """
        Handle incoming client connection
        
        Args:
            client_socket: Socket object for the client
            client_address: Client address tuple
        """
        try:
            with self.lock:
                self.connection_count += 1
                conn_id = self.connection_count
            
            self.log(f"[Connection #{conn_id}] Incoming connection from {client_address}")
            
            # Connect to target server
            try:
                target_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                target_socket.settimeout(10)
                target_socket.connect((self.target_host, self.target_port))
                self.log(f"[Connection #{conn_id}] Connected to {self.target_host}:{self.target_port}")
            except (socket.timeout, ConnectionRefusedError, OSError) as e:
                self.log(f"[Connection #{conn_id}] Failed to connect to target: {e}")
                client_socket.sendall(b"ERROR: Could not connect to target server\n")
                client_socket.close()
                return
            
            # Create threads for bidirectional communication
            client_to_target = threading.Thread(
                target=self.forward_data,
                args=(client_socket, target_socket, f"Client->Target #{conn_id}")
            )
            target_to_client = threading.Thread(
                target=self.forward_data,
                args=(target_socket, client_socket, f"Target->Client #{conn_id}")
            )
            
            client_to_target.daemon = True
            target_to_client.daemon = True
            
            client_to_target.start()
            target_to_client.start()
            
            # Wait for both threads to complete
            client_to_target.join()
            target_to_client.join()
            
        except Exception as e:
            self.log(f"[Connection #{conn_id}] Error handling client: {e}")
        finally:
            try:
                client_socket.close()
                target_socket.close()
            except:
                pass
            self.log(f"[Connection #{conn_id}] Connection closed")
    
    def forward_data(self, source, destination, label):
        """
        Forward data between source and destination sockets
        
        Args:
            source: Source socket
            destination: Destination socket
            label: Label for logging
        """
        try:
            while True:
                data = source.recv(4096)
                if not data:
                    self.log(f"{label}: Connection closed by source")
                    break
                
                # Log the data being forwarded
                self.log(f"{label}: Forwarding {len(data)} bytes")
                
                # Check for index messages
                if self._is_index_message(data):
                    self.log(f"{label}: Index message detected! Content: {data[:100]}")
                
                destination.sendall(data)
        except Exception as e:
            self.log(f"{label}: Error forwarding data: {e}")
        finally:
            try:
                source.shutdown(socket.SHUT_RD)
                destination.shutdown(socket.SHUT_WR)
            except:
                pass
    
    def _is_index_message(self, data):
        """
        Check if data contains index messages
        
        Args:
            data: Data to check
            
        Returns:
            bool: True if index message detected
        """
        # Common index message patterns
        index_patterns = [
            b'INDEX',
            b'index',
            b'IDX',
            b'idx',
        ]
        
        for pattern in index_patterns:
            if pattern in data:
                return True
        
        return False
    
    def start(self):
        """Start the proxy server"""
        try:
            self.server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            self.server_socket.bind(('0.0.0.0', self.listen_port))
            self.server_socket.listen(self.max_connections)
            self.running = True
            
            self.log(f"Proxy server started on port {self.listen_port}")
            self.log(f"Forwarding to {self.target_host}:{self.target_port}")
            self.log(f"Max connections: {self.max_connections}")
            self.log("Waiting for connections... (Press Ctrl+C to stop)")
            
            while self.running:
                try:
                    client_socket, client_address = self.server_socket.accept()
                    
                    # Handle client in a new thread
                    client_thread = threading.Thread(
                        target=self.handle_client,
                        args=(client_socket, client_address)
                    )
                    client_thread.daemon = True
                    client_thread.start()
                    
                except KeyboardInterrupt:
                    break
                except Exception as e:
                    self.log(f"Error accepting connection: {e}")
        
        except OSError as e:
            self.log(f"Failed to start server: {e}")
            sys.exit(1)
        finally:
            self.stop()
    
    def stop(self):
        """Stop the proxy server"""
        self.running = False
        if self.server_socket:
            try:
                self.server_socket.close()
            except:
                pass
        self.log("Proxy server stopped")


def main():
    parser = argparse.ArgumentParser(
        description='Proxy server for checking index messages on port 6600'
    )
    parser.add_argument(
        '--listen-port',
        type=int,
        default=8888,
        help='Port to listen on (default: 8888)'
    )
    parser.add_argument(
        '--target-host',
        default='localhost',
        help='Target host to forward to (default: localhost)'
    )
    parser.add_argument(
        '--target-port',
        type=int,
        default=6600,
        help='Target port to forward to (default: 6600)'
    )
    parser.add_argument(
        '--max-connections',
        type=int,
        default=10,
        help='Maximum concurrent connections (default: 10)'
    )
    
    args = parser.parse_args()
    
    proxy = IndexMessageProxy(
        listen_port=args.listen_port,
        target_host=args.target_host,
        target_port=args.target_port,
        max_connections=args.max_connections
    )
    
    try:
        proxy.start()
    except KeyboardInterrupt:
        print("\n", file=sys.stderr)
        proxy.log("Server interrupted by user")


if __name__ == '__main__':
    main()