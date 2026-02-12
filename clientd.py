import socket
import threading
import os
import datetime

UDP_PORT = 40404
TCP_PORT = 50505

current_chat = None
chat_history = []

def discover_server():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
    s.settimeout(5)
    try:
        s.sendto(b"DISCOVER_AURA", ("<broadcast>", UDP_PORT))
        msg, addr = s.recvfrom(1024)
        return addr[0]
    except:
        return None
    finally:
        s.close()

def receive_messages(sock):
    global chat_history
    while True:
        try:
            data = sock.recv(4096).decode()
            if not data:
                break
            print("\n" + data)
            if current_chat:
                chat_history.append(data)
        except:
            break

def export_chat(fmt):
    if not chat_history:
        print("Nessuna chat da esportare")
        return

    filename = f"chat_export.{fmt}"

    if fmt == "txt":
        with open(filename, "w") as f:
            for line in chat_history:
                f.write(line + "\n")

    elif fmt == "csv":
        with open(filename, "w") as f:
            for line in chat_history:
                f.write(line.replace(":", ",") + "\n")

    elif fmt == "xml":
        with open(filename, "w") as f:
            f.write("<chat>\n")
            for line in chat_history:
                f.write(f"  <message>{line}</message>\n")
            f.write("</chat>")

    print("Chat esportata in", filename)

server_ip = discover_server()
if not server_ip:
    print("Server non trovato")
    exit()

client_id = input("ID client: ")

s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
s.connect((server_ip, TCP_PORT))
s.send(client_id.encode())

threading.Thread(target=receive_messages, args=(s,), daemon=True).start()

while True:
    cmd = input("> ").strip()
    if not cmd:
        continue

    if cmd.upper().startswith("CHAT_EX"):
        parts = cmd.split()
        fmt = parts[1] if len(parts) > 1 else "txt"
        export_chat(fmt)
        continue

    s.send(cmd.encode())

    if cmd.upper().startswith("CHAT "):
        current_chat = cmd.split()[1]
        chat_history = []

    if cmd.upper() == "EXIT":
        break

s.close()
