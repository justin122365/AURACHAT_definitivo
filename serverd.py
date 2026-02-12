import socket
import threading
import time
import json
import xml.etree.ElementTree as ET

CONFIG = json.load(open("util/config.json"))

SERVER_NAME = "AURA_SERVER"
clients = {}
last_activity = {}

# ---------------- LOG ----------------
def log_event(text):
    tree = ET.parse("util/log.xml")
    root = tree.getroot()
    log = ET.SubElement(root, "log")
    log.text = text
    tree.write("util/log.xml")

def get_logs():
    tree = ET.parse("util/log.xml")
    root = tree.getroot()
    return [log.text for log in root.findall("log")]

# ---------------- UDP DISCOVERY ----------------
def udp_discovery():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.bind(("0.0.0.0", CONFIG["udp_port"]))
    print(f"[UDP] Discovery attiva su porta {CONFIG['udp_port']}")

    while True:
        msg, addr = s.recvfrom(1024)
        if msg.decode() == "DISCOVER_AURA":
            s.sendto(b"AURA_SERVER", addr)

# ---------------- CLIENT HANDLER ----------------
def handle_client(conn, addr):
    client_id = conn.recv(1024).decode()

    clients[client_id] = conn
    last_activity[client_id] = time.time()

    print(f"[TCP] {client_id} connesso da {addr}")
    log_event(client_id + " connected")

    try:
        while True:

            # Timeout 2 minuti
            if time.time() - last_activity[client_id] > 120:
                print(f"[TCP] {client_id} disconnesso per inattività")
                break

            data = conn.recv(4096).decode()
            if not data:
                break

            last_activity[client_id] = time.time()

            # ---- COMANDI ----

            if data.upper() == "TIME":
                conn.send(time.ctime().encode())

            elif data.upper() == "NAME":
                conn.send(f"{SERVER_NAME} - {client_id}".encode())

            elif data.upper() == "EXIT":
                break

            elif data.upper() == "LOG":
                logs = "\n".join(get_logs())
                conn.send(logs.encode())

            elif data.upper() == "USERSLIST":
                conn.send(("Utenti: " + ", ".join(clients.keys())).encode())

            elif data.upper().startswith("INFO"):
                parts = data.split()
                if len(parts) == 1:
                    conn.send(b"INFO 1-5 disponibili")
                else:
                    t = parts[1]
                    if t == "1":
                        conn.send(f"Client collegati: {len(clients)}".encode())
                    elif t == "2":
                        conn.send(f"Utenti registrati: {len(clients)}".encode())
                    elif t == "3":
                        conn.send(str(addr).encode())
                    elif t == "4":
                        conn.send(str(conn.getsockname()).encode())
                    elif t == "5":
                        conn.send(("Utenti disponibili: " + ", ".join(clients.keys())).encode())

            # ---- CHAT TRA CLIENT ----
            elif data.upper().startswith("CHAT"):
                parts = data.split(' ', 2)

                if len(parts) < 3:
                    conn.send(b"Usa: CHAT <ID> <messaggio>")
                else:
                    target = parts[1]
                    message = parts[2]

                    if target in clients:
                        clients[target].send(f"{client_id}: {message}".encode())
                        conn.send(b"Messaggio inviato")
                        print(f"[CHAT] {client_id} -> {target}")
                    else:
                        conn.send(b"Utente non connesso")

    except:
        pass

    finally:
        conn.close()
        if client_id in clients:
            del clients[client_id]

        log_event(client_id + " disconnected")
        print(f"[TCP] {client_id} disconnesso")

# ---------------- TCP SERVER ----------------
def tcp_server():
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.bind(("0.0.0.0", CONFIG["tcp_port"]))
    s.listen()
    print(f"[TCP] Server in attesa sulla porta {CONFIG['tcp_port']}...")

    while True:
        conn, addr = s.accept()
        threading.Thread(target=handle_client, args=(conn, addr)).start()

# ---------------- AVVIO ----------------
print("=== AURA SERVER AVVIATO ===")
print(f"Porte: TCP {CONFIG['tcp_port']} | UDP {CONFIG['udp_port']}")

threading.Thread(target=udp_discovery, daemon=True).start()
tcp_server()
