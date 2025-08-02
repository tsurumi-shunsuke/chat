import socket
import threading
import signal

HOST, PORT = 'localhost', 12345

NOT_FULL_MSG  = b'SERVER_NOT_FULL'
FULL_MSG      = b'SERVER_FULL'
SHUTDOWN_MSG  = b'SERVER_SHUTDOWN'

stop = threading.Event()

def sigint_handler(signum, frame):
    stop.set()

def recv_loop(sock: socket.socket):
    while not stop.is_set():
        try:
            data = sock.recv(1024)
            if not data:
                stop.set(); break
            if data == SHUTDOWN_MSG:
                print("\n[受信] サーバ終了通知を受信しました")
                stop.set(); break
            print(data.decode())
        except OSError:
            stop.set(); break

def send_loop(sock: socket.socket, username: str):
    try:
        while not stop.is_set():
            try:
                msg = input()
            except KeyboardInterrupt:
                stop.set(); break

            if not msg:
                continue

            try:
                sock.sendall(f"{username}: {msg}".encode())
            except OSError:
                stop.set(); break
    except Exception:
        stop.set()

def main():
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.connect((HOST, PORT))
        print(f"[接続要求] {HOST}:{PORT} に接続を要求します")

        first = sock.recv(1024)
        if first == NOT_FULL_MSG:
            print("[接続成功] 接続が成功しました")
        elif first == FULL_MSG:
            print("[接続失敗] 接続数上限のため切断されました")
            return

        while True:
            username = input("[名前入力] 名前を入力してください: ").strip()
            if username:
                break

        threading.Thread(target=recv_loop, args=(sock,), daemon=True).start()
        threading.Thread(target=send_loop, args=(sock, username), daemon=True).start()

        stop.wait()
        try:
            sock.shutdown(socket.SHUT_RDWR)
        except OSError:
            pass
        print("\n[終了] クライアント停止", flush=True)

if __name__ == "__main__":
    signal.signal(signal.SIGINT, sigint_handler)
    main()
