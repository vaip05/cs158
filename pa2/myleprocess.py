#!/usr/bin/env python3
# myleprocess.py is a program that implements the LCR leader election algorithm on an asynchronous unidirectional ring
# it uses the Message class to send and receive messages between the nodes

import json
import socket
import sys
import threading
import time
import uuid

# Message class is used to send and receive messages between the nodes
class Message:
    # __init__ is the constructor for the Message class
    def __init__(self, msg_uuid, flag=0):
        self.uuid = msg_uuid
        self.flag = flag

    def dumps(self):
        # closing "}" is the end-of-message indicator over TCP connection
        return json.dumps({"uuid": str(self.uuid), "flag": self.flag})

    # loads is a static method that loads a message from a string
    @staticmethod
    def loads(data):
        obj = json.loads(data)
        return Message(uuid.UUID(obj["uuid"]), int(obj["flag"]))

# load_config is a function that loads the configuration from the config file
def load_config(path):
    with open(path) as f:
        lines = [ln.strip() for ln in f if ln.strip()]
    a, b = lines[0].split(","), lines[1].split(",")
    return a[0].strip(), int(a[1]), b[0].strip(), int(b[1])

# main is the main function that runs the program
def main():
    # get the configuration path and log path from the command line arguments
    config_path = sys.argv[1] if len(sys.argv) > 1 else "config.txt"
    log_path = sys.argv[2] if len(sys.argv) > 2 else "log.txt"
    wait_enter = "--wait-enter" in sys.argv

    my_uuid = uuid.uuid4()
    # optional: python3 myleprocess.py config.txt log.txt --uuid <id>, this is used to specify the uuid of the node
    if "--uuid" in sys.argv:
        my_uuid = uuid.UUID(sys.argv[sys.argv.index("--uuid") + 1])

    # state is used to track the state of the node
    # 0 = electing, 1 = knows leader
    state = 0  
    leader_id = None
    # done is used to track if the node has finished the election
    done = False
    recv_sock = None
    # send_sock is used to send messages to the other nodes
    send_sock = None

    logf = open(log_path, "w")

    # log is a function that logs the message to the log file and prints it to the console
    def log(line):
        logf.write(line + "\n")
        logf.flush()
        print(line, flush=True)

    # compare is a function that compares the uuid of the other node with the current node
    def compare(other):
        if other > my_uuid:
            return "greater"
        if other < my_uuid:
            return "less"
        return "same"

    # state_str is a function that returns the state of the node as a string
    def state_str():
        return "0" if state == 0 else f"1, leader={leader_id}"

    def send(msg):
        send_sock.sendall(msg.dumps().encode())
        log(f"Sent: uuid={msg.uuid}, flag={msg.flag}")

    # recv is a function that receives a message from the other node
    def recv():
        buf = bytearray()
        while True:
            b = recv_sock.recv(1)
            if not b:
                raise ConnectionError("connection closed")
            buf.extend(b)
            if b == b"}":
                break
        return Message.loads(buf.decode())

    # server is a function that creates a server socket and listens for incoming connections
    def server():
        nonlocal recv_sock
        srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        srv.bind((listen_host, listen_port))
        srv.listen(1)
        log(f"Server listening on {listen_host}:{listen_port}")
        recv_sock, addr = srv.accept()
        log(f"Accepted connection from {addr}")

    # load the configuration from the config file
    listen_host, listen_port, connect_host, connect_port = load_config(config_path)
    log(f"Process id: {my_uuid}")

    # accept() and connect() must run concurrently or the ring deadlocks
    t = threading.Thread(target=server, daemon=True)
    t.start()
    if wait_enter:
        input("press Enter when everyone is ready.")
    else:
        time.sleep(2)
    while True:
        try:
            send_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            send_sock.connect((connect_host, connect_port))
            # if the connection is successful, break the loop
            break
        # if the connection is not successful, close the socket and wait for 0.5 seconds
        except OSError:
            send_sock.close()
            time.sleep(0.5)
    log(f"Connected to {connect_host}:{connect_port}")
    t.join()

    # initial message: send own uuid once (no comparison)
    send(Message(my_uuid, 0))

    # while the node has not finished the election, receive messages from the other nodes  
    while not done:
        # receive a message from the other node
        msg = recv()
        log(f"Received: uuid={msg.uuid}, flag={msg.flag}, {compare(msg.uuid)}, {state_str()}")

        # if the flag is 1, it means the other node is the leader, set the leader_id and state to 1
        if msg.flag == 1:
            if leader_id is None:
                leader_id = msg.uuid
                state = 1
                log(f"Leader is decided to {leader_id}.")
            # if the uuid of the other node is the same as the current node, set done to True
            if msg.uuid == my_uuid:
                done = True
            else:
                # if the uuid of the other node is not the same as the current node, send the message to the other node
                send(Message(msg.uuid, 1))
                # set done to True
                done = True
            # print the leader_id
            print(f"leader is {leader_id}", flush=True)
            # continue the loop
            continue

        # if the state is 1, it means the node knows the leader, ignore the message
        if state == 1:
            log(f"Ignored: uuid={msg.uuid}, flag={msg.flag}, {compare(msg.uuid)}, {state_str()}")
            continue

        if msg.uuid > my_uuid:
            send(Message(msg.uuid, 0))
        elif msg.uuid < my_uuid:
            log(f"Ignored: uuid={msg.uuid}, flag={msg.flag}, {compare(msg.uuid)}, {state_str()}")
        else:
            # own uuid came back means we are the leader
            leader_id = my_uuid
            state = 1
            log(f"Leader is decided to {leader_id}.")
            send(Message(my_uuid, 1))

    log(f"Election finished. leader_id={leader_id}")
    time.sleep(3)  # let neighbors finish; do not close TCP
    logf.close()


if __name__ == "__main__":
    main()
