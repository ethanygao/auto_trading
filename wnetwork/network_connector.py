import traceback
import socket
import json
import struct

split_bytes = b'END'

class socket_server:
    def __init__(self, wish_host, wish_port):
        self.host = wish_host
        self.port = wish_port
        self.listener = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.listener.bind((self.host, self.port))
        self.listener.settimeout(0)
        self.buffer = b''
        self.pending_data = []
        self.client_socket = None
        self.split_bytes = split_bytes

    def listen(self):
        # 监听客户端连接
        self.listener.listen()
        print(f'begin listen to {self.host}:{self.port}')

    def accept(self):
        # 接受客户端连接
        self.client_socket, client_address = None, None
        try:
            self.client_socket, client_address = self.listener.accept()
            print(f'accept connection from {client_address}')
        except Exception as e:
            pass
        return self.client_socket, client_address

    def recv(self):
        try:
            recv_data = self.client_socket.recv(4096)
            if len(recv_data) == 0:
                if len(self.pending_data) > 0:
                    new_data = self.pending_data.pop(0)
                    return new_data
                return None
            self.buffer += recv_data
            last_index = self.buffer.rfind(self.split_bytes)
            if last_index != -1:
                # 需要处理粘包和拆包
                temp_buffer = self.buffer[:last_index]
                self.buffer = self.buffer[last_index + 3:]
                rows = temp_buffer.split(self.split_bytes)
                for row in rows:
                    self.pending_data.append(row)
                if len(self.pending_data) > 0:
                    new_data = self.pending_data.pop(0)
                    return new_data
            else:
                return None
        except Exception as e:
            return None
        pass
            
    def close(self):
        self.listener.close()

class socket_client:
    def __init__(self, server_host, server_port):
        self.split_bytes = split_bytes
        self.host = server_host
        self.port = server_port
        self.socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)

    def try_connect(self):
        try:
            self.socket.connect((self.host, self.port))
            print(f'success to connect server {self.host}:{self.port} ')
            return True
        except Exception as e:
            print(f'fail to connect server {self.host}:{self.port}')
            return False
            pass

    def send_raw(self, data):
        # 使用换行分割每一条数据, 方便拆包
        self.socket.sendall(data + self.split_bytes)

if __name__ == "__main__":
    from argparse import ArgumentParser
    import sys
    import time
    parser = ArgumentParser(description='Test server and client')
    parser.add_argument('--server', action='store_true', help='Run as server')
    parser.add_argument('--ip', type=str, default='127.0.0.1', help='IP address of the socket')
    parser.add_argument('--port', type=int, default=6009, help='Port of the socket')
    args = parser.parse_args(sys.argv[1:])

    print('run as server' if args.server else 'run as client: ', args.ip, args.port)

    if args.server:
        # server
        server = socket_server(args.ip, args.port)
        server.listen()
        while True:
            socket, addr = server.accept()
            while socket != None:
                data = server.recv()
    else:
        # client
        client = socket_client(args.ip, args.port)

        while True:
            success = client.try_connect()

            num = 5
            while success:
                client.send_json_data({'test': f'test {num}'})
                num += 2
                time.sleep(1)
    