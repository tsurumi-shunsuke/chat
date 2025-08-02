import socket
import threading
import signal

HOST, PORT = 'localhost', 12345
MAX_CLIENT = 3

NOT_FULL_MSG  = b'SERVER_NOT_FULL'
FULL_MSG      = b'SERVER_FULL'
SHUTDOWN_MSG  = b'SERVER_SHUTDOWN'

clients = []           # 接続済みソケットを順序付きで保存
current_turn = None    # そのターンで送信できるソケット
lock = threading.Lock()
stop = threading.Event()


def handle_client(conn, addr):
    global current_turn
    print(f"[接続] {addr} と接続しました")

    try:
        while True:
            data = conn.recv(1024)
            if not data:
                break

            with lock:
                # 全クライアントにブロードキャスト
                for c in clients:
                    c.sendall(data)

    except (ConnectionResetError, OSError):
        pass
    finally:
        with lock:
            if conn in clients:
                clients.remove(conn)
        conn.close()
        print(f"[切断] {addr} との接続を切断しました")


def shutdown(server_socket):
    server_socket.close()
    with lock:
        sockets = clients[:]
        clients.clear()
    for c in sockets:
        try:
            c.sendall(SHUTDOWN_MSG)
            c.close()
        except:
            pass
    print("[終了] サーバ停止完了")


def main():
    server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server_socket.bind((HOST, PORT))
    server_socket.listen()
    server_socket.settimeout(0.5)
    print(f"[待機] {HOST}:{PORT} で接続待機")

    try:
        while not stop.is_set():
            try:
                conn, addr = server_socket.accept()
            except socket.timeout:
                continue
            except OSError:
                break

            with lock:
                if len(clients) >= MAX_CLIENT:
                    conn.sendall(FULL_MSG)
                    conn.close()
                    continue
                else:
                    conn.sendall(NOT_FULL_MSG)
            
                clients.append(conn)

            threading.Thread(target=handle_client, args=(conn, addr), daemon=True).start()
    finally:
        shutdown(server_socket)


def sigint_handler(signum, frame):
    stop.set()


if __name__ == "__main__":
    signal.signal(signal.SIGINT, sigint_handler)
    main()
