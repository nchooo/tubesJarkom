import socket
import threading
import os
import time


IP_WEB_SERVER = '10.20.96.9' 
PORT_WEB_SERVER = 8000

HOST_PROXY = '10.20.96.9'
CACHE_DIR = "cache_proxy"
PORT_PROXY = 8080

if not os.path.exists(CACHE_DIR):
    os.makedirs(CACHE_DIR)

def load_error_page(status_code, filename):
    try:
        with open(f"./status/{filename}", "rb") as f:
            content = f.read()
    except:
        content = f"<html><body><h1>{status_code} Error</h1></body></html>".encode()
    
    header = f"HTTP/1.1 {status_code}\r\nContent-Type: text/html; charset=utf-8\r\nContent-Length: {len(content)}\r\n\r\n"
    return header.encode() + content

def handle_client(conn, addr):
    start_time = time.time()
    try:
        request = conn.recv(4096)
        if not request:
            return
            
        req_decoded = request.decode('utf-8', errors='ignore')
        first_line = req_decoded.split('\n')[0]
        url = first_line.split()[1]
        
        # Penamaan cache: Mengganti karakter invalid
        cache_filename = url.replace('/', '_').replace('?', '_')
        if cache_filename == '_':
            cache_filename = '_index.html'
        cache_path = os.path.join(CACHE_DIR, cache_filename)
        
        status_cache = ""
        
        if os.path.exists(cache_path):
            with open(cache_path, 'rb') as f:
                response = f.read()
            conn.sendall(response)
            status_cache = "HIT"
        else:
            server_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            server_sock.settimeout(2.0) # Timeout 2 detik (Uji QoS)
            
            try:
                server_sock.connect((IP_WEB_SERVER, PORT_WEB_SERVER))
                server_sock.sendall(request)
                
                response = b""
                while True:
                    data = server_sock.recv(4096)
                    if not data:
                        break
                    response += data
                
                # Simpan ke cache jika HTTP 200 OK
                if b"200 OK" in response[:50]:
                    with open(cache_path, 'wb') as f:
                        f.write(response)
                        
                conn.sendall(response)
                status_cache = "MISS"
                
            except socket.timeout:
                # 504 Gateway Timeout
                err_resp = load_error_page("504 Gateway Timeout", "504.html")
                conn.sendall(err_resp)
                status_cache = "504"
            except Exception as e:
                # 502 Bad Gateway
                err_resp = load_error_page("502 Bad Gateway", "502.html")
                conn.sendall(err_resp)
                status_cache = "502"
            finally:
                server_sock.close()
                
        resp_time = (time.time() - start_time) * 1000
        print(f"[{addr[0]}] {url} - CACHE {status_cache} - {resp_time:.2f}ms")
        
    except Exception as e:
        print(f"Error handling request: {e}")
    finally:
        conn.close()

def start_proxy():
    proxy = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    proxy.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    proxy.bind((HOST_PROXY, PORT_PROXY))
    proxy.listen(20)
    print(f"[*] Proxy Server berjalan di port {PORT_PROXY}")
    
    while True:
        conn, addr = proxy.accept()
        threading.Thread(target=handle_client, args=(conn, addr)).start()

if __name__ == "__main__":
    start_proxy()