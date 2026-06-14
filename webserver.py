import socket
import threading
import os
import datetime

TCP_PORT = 8000
UDP_PORT = 9000
HOST = '10.20.96.9'

def get_content_type(filepath):
    if filepath.endswith('.css'): return 'text/css'
    elif filepath.endswith('.png') or filepath.endswith('.jpg'): return 'image/png'
    elif filepath.endswith('.mp4'): return 'video/mp4'
    elif filepath.endswith('.js'): return 'application/javascript'
    else: return 'text/html; charset=utf-8'

def handle_tcp_client(conn, addr):
    try:
        request = conn.recv(1024).decode('utf-8', errors='ignore')
        if not request:
            return
        
        lines = request.split('\r\n')
        req_line = lines[0].split()
        if len(req_line) < 2:
            return
            
        method, filename = req_line[0], req_line[1]
        if filename == '/':
            filename = '/index.html'
            
        # Mencegah path traversal
        filepath = '.' + filename.replace('..', '')
        timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        try:
            with open(filepath, 'rb') as f:
                content = f.read()
            
            content_type = get_content_type(filepath)
            header = f"HTTP/1.1 200 OK\r\nContent-Type: {content_type}\r\nContent-Length: {len(content)}\r\n\r\n"
            conn.sendall(header.encode('utf-8') + content)
            print(f"[{timestamp}] TCP: {addr[0]} - {filename} - 200 OK")
            
        except FileNotFoundError:
            # Load custom 404.html
            try:
                with open("./status/404.html", "rb") as f:
                    err_content = f.read()
            except:
                err_content = b"<html><body><h1>404 Not Found</h1></body></html>"
                
            header = f"HTTP/1.1 404 Not Found\r\nContent-Type: text/html; charset=utf-8\r\nContent-Length: {len(err_content)}\r\n\r\n"
            conn.sendall(header.encode('utf-8') + err_content)
            print(f"[{timestamp}] TCP: {addr[0]} - {filename} - 404 Not Found")
            
    except Exception as e:
        # Load custom 500.html
        try:
            with open("./status/500.html", "rb") as f:
                err_content = f.read()
        except:
            err_content = b"<html><body><h1>500 Internal Server Error</h1></body></html>"
            
        header = f"HTTP/1.1 500 Internal Server Error\r\nContent-Type: text/html; charset=utf-8\r\nContent-Length: {len(err_content)}\r\n\r\n"
        conn.sendall(header.encode('utf-8') + err_content)
        print(f"[{timestamp}] TCP: {addr[0]} - 500 Internal Error: {e}")
    finally:
        conn.close()

def start_tcp_server():
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server.bind((HOST, TCP_PORT))
    server.listen(20)
    print(f"[*] Web Server (TCP) berjalan di port {TCP_PORT}")
    
    while True:
        conn, addr = server.accept()
        threading.Thread(target=handle_tcp_client, args=(conn, addr)).start()

def start_udp_server():
    server = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    server.bind((HOST, UDP_PORT))
    print(f"[*] Web Server QoS Echo (UDP) berjalan di port {UDP_PORT}")
    
    while True:
        data, addr = server.recvfrom(1024)
        server.sendto(data, addr)

if __name__ == "__main__":
    threading.Thread(target=start_tcp_server).start()
    threading.Thread(target=start_udp_server).start()