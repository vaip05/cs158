# PA2 Leader Election (LCR)

LCR leader election on an asynchronous unidirectional ring. Each process is both a TCP server (receive from one neighbor) and a TCP client (send to the other neighbor).

## How to run

### Single process (e.g. in-class with classmates)

1. Edit `config.txt`:
   - Line 1: your IP and port (server / listen)
   - Line 2: neighbor IP and port (client / connect)
2. Run:

```bash
cd pa2
python3 myleprocess.py config.txt log.txt --wait-enter
```

Wait until everyone sees `Server listening...`, then press Enter.

Without the wait prompt (auto sleep 2 seconds before connect):

```bash
python3 myleprocess.py config.txt log.txt
```

### Local 3-node demo (same machine)

Three processes form a ring on localhost: `5001 → 5002 → 5003 → 5001`.

```bash
cd pa2
./run_demo.sh
```

Or in three terminals:

```bash
python3 myleprocess.py config1.txt log1.txt
python3 myleprocess.py config2.txt log2.txt
python3 myleprocess.py config3.txt log3.txt
```

## config.txt format

```
<my_ip>,<my_port>
<neighbor_ip>,<neighbor_port>
```

## Execution example (local 3-node demo)

Command:

```bash
$ ./run_demo.sh
All processes exited.
```

Terminal / log output from the three processes:

**Process 1** (`log1.txt`):

```
Process id: 11111111-1111-4111-8111-111111111111
Server listening on 127.0.0.1:5001
Connected to 127.0.0.1:5002
Accepted connection from ('127.0.0.1', 56206)
Sent: uuid=11111111-1111-4111-8111-111111111111, flag=0
Received: uuid=aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa, flag=0, greater, 0
Sent: uuid=aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa, flag=0
Received: uuid=aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa, flag=1, greater, 0
Leader is decided to aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa.
Sent: uuid=aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa, flag=1
leader is aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa
Election finished. leader_id=aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa
```

**Process 2** (`log2.txt`):

```
Process id: 22222222-2222-4222-8222-222222222222
Server listening on 127.0.0.1:5002
Connected to 127.0.0.1:5003
Accepted connection from ('127.0.0.1', 56207)
Sent: uuid=22222222-2222-4222-8222-222222222222, flag=0
Received: uuid=11111111-1111-4111-8111-111111111111, flag=0, less, 0
Ignored: uuid=11111111-1111-4111-8111-111111111111, flag=0, less, 0
Received: uuid=aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa, flag=0, greater, 0
Sent: uuid=aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa, flag=0
Received: uuid=aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa, flag=1, greater, 0
Leader is decided to aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa.
Sent: uuid=aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa, flag=1
leader is aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa
Election finished. leader_id=aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa
```

**Process 3** (`log3.txt`) — elected leader (highest UUID):

```
Process id: aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa
Server listening on 127.0.0.1:5003
Connected to 127.0.0.1:5001
Accepted connection from ('127.0.0.1', 56205)
Sent: uuid=aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa, flag=0
Received: uuid=22222222-2222-4222-8222-222222222222, flag=0, less, 0
Ignored: uuid=22222222-2222-4222-8222-222222222222, flag=0, less, 0
Received: uuid=aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa, flag=0, same, 0
Leader is decided to aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa.
Sent: uuid=aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa, flag=1
Received: uuid=aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa, flag=1, same, 1, leader=aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa
leader is aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa
Election finished. leader_id=aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa
```

All three processes agree on the same leader: `aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa`.

### What Process 3’s log means (line by line)

| Log line | Meaning |
|----------|---------|
| `Process id: aaaaaaaa-...` | This node’s UUID (highest of the three, so it will win). |
| `Server listening on 127.0.0.1:5003` | Bound as a server; waiting for a neighbor to connect (receive side). |
| `Connected to 127.0.0.1:5001` | Connected as a client to the next node (send side). |
| `Accepted connection from ...` | Previous neighbor connected in; ring link for receiving is up. |
| `Sent: ... flag=0` | Initial election message: send own UUID once, no comparison. |
| `Received: ...2222..., flag=0, less, 0` | Got a smaller UUID; `less` = message UUID &lt; mine; still in state `0` (electing). |
| `Ignored: ...2222...` | LCR rule: discard IDs smaller than yours (they cannot be the leader). |
| `Received: ...aaaa..., flag=0, same, 0` | Own UUID came all the way around the ring → this node is the leader. |
| `Leader is decided to aaaaaaaa-...` | Recorded `leader_id` and moved to state 1. |
| `Sent: ... flag=1` | Announce “leader elected” so every other node learns who won. |
| `Received: ... flag=1, same, 1, leader=...` | Announcement returned to the leader; state is already `1` with that leader. |
| `leader is aaaaaaaa-...` | Termination print required by the assignment. |
| `Election finished. leader_id=...` | This node stops sending; agreement/uniqueness satisfied. |

Processes 1 and 2 follow the same idea: they **ignore** smaller IDs, **forward** the larger `aaaa...` ID, then forward `flag=1` and print the same leader.
