import socket
import time
import sys
import statistics


IP_PROXY = '10.20.96.23'       # IP Laptop B
IP_WEB_SERVER = '10.20.96.9'  # IP Laptop A (untuk UDP QoS)
PORT_PROXY = 8080
PORT_UDP = 9000

def run_tcp_client(path):
    print(f"[*] Meminta {path} via Proxy ({IP_PROXY}:{PORT_PROXY})...")
    client = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        client.connect((IP_PROXY, PORT_PROXY))
        request = f"GET {path} HTTP/1.1\r\nHost: {IP_PROXY}\r\nConnection: close\r\n\r\n"
        client.sendall(request.encode('utf-8'))
        
        response = b""
        while True:
            data = client.recv(4096)
            if not data:
                break
            response += data
            
        print("\n=== HTTP RESPONSE HEADER ===")
        # Cetak hanya bagian header di terminal agar terminal tidak penuh oleh HTML/CSS
        header_end = response.find(b'\r\n\r\n')
        if header_end != -1:
            print(response[:header_end].decode('utf-8', errors='ignore'))
            print("\n[Body Content Length]:", len(response[header_end+4:]), "bytes received.")
        else:
            print(response.decode('utf-8', errors='ignore'))
        print("============================\n")
    except Exception as e:
        print(f"[-] Gagal terhubung ke Proxy: {e}")
    finally:
        client.close()

def run_udp_qos():
    print(f"[*] Memulai pengujian QoS ke Server ({IP_WEB_SERVER}:{PORT_UDP})...")
    client = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    client.settimeout(1.0)
    
    rtt_list = []
    packets_sent = 10
    packets_lost = 0
    total_payload = 0
    start_test = time.time()
    
    for seq in range(1, packets_sent + 1):
        send_time = time.time()
        payload = f"Ping {seq} {send_time}".encode('utf-8')
        total_payload += len(payload)
        
        try:
            client.sendto(payload, (IP_WEB_SERVER, PORT_UDP))
            data, addr = client.recvfrom(1024)
            recv_time = time.time()
            
            rtt = (recv_time - send_time) * 1000 
            rtt_list.append(rtt)
            print(f"Reply dari {addr[0]}: seq={seq} time={rtt:.2f}ms")
            
        except socket.timeout:
            print(f"Request timed out untuk seq={seq}")
            packets_lost += 1
            
    end_test = time.time()
    durasi = end_test - start_test
    
    print("\n=== Statistik QoS ===")
    if rtt_list:
        min_rtt = min(rtt_list)
        avg_rtt = sum(rtt_list) / len(rtt_list)
        max_rtt = max(rtt_list)
        jitter = statistics.mean([abs(rtt_list[i] - rtt_list[i-1]) for i in range(1, len(rtt_list))]) if len(rtt_list) > 1 else 0.0
        
        print(f"RTT (Min/Avg/Max): {min_rtt:.2f}ms / {avg_rtt:.2f}ms / {max_rtt:.2f}ms")
        print(f"Jitter           : {jitter:.2f}ms")
    else:
        print("RTT              : N/A")
        
    print(f"Packet Loss      : {(packets_lost / packets_sent) * 100:.1f}%")
    print(f"Throughput       : {((total_payload * 8) / durasi) / 1000:.2f} kbps")
    client.close()

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Penggunaan:")
        print("  python client.py -mode tcp [path]   (contoh: python client.py -mode tcp /index.html)")
        print("  python client.py -mode udp")
        sys.exit(1)
        
    mode = sys.argv[2].lower() if len(sys.argv) > 2 and sys.argv[1] == "-mode" else None
    if mode == "tcp":
        run_tcp_client(sys.argv[3] if len(sys.argv) > 3 else "/")
    elif mode == "udp":
        run_udp_qos()
    else:
        print("Gunakan '-mode tcp' atau '-mode udp'.")