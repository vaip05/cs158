#!/usr/bin/env python3
"""E2: one flow, buffer at 0.1, 1, and 4 times the BDP.

The buffer is set when the network starts, so each buffer is its own
Mininet session. Exit and start again to change it.

    sudo python3 dumbbell.py --bw 50 --delay 10ms --buf 0.1
    sudo python3 dumbbell.py --bw 50 --delay 10ms --buf 1
    sudo python3 dumbbell.py --bw 50 --delay 10ms --buf 4

--buf 0.1 is 8 packets, --buf 1 is 83, and --buf 4 is 333. At the Mininet
prompt, sh tc qdisc show dev s1-eth1 should show that number as limit.

Each trial is the same two lines as Experiment 1. The 1x logs are the
Experiment 1 files: analyze.py reads e1_b1_<algo>_t<n> from data/e1 for
the middle buffer. The other two buffers are e2_b0.1_<algo>_t<n> and
e2_b4_<algo>_t<n> in data/e2. Those are the names on the Experiment 2
plots.

0.1x buffer

Reno, trial 1:

    snd0 timeout 65 sh -c 'while :; do date +%s.%N; ss -tin dst 10.0.0.101:5201; sleep 0.01; done' > e2_b0.1_reno_t1_ss.txt &
    snd0 iperf3 -c 10.0.0.101 -C reno -t 60 -i 0.5 -J --logfile e2_b0.1_reno_t1.json

Reno, trial 2:

    snd0 timeout 65 sh -c 'while :; do date +%s.%N; ss -tin dst 10.0.0.101:5201; sleep 0.01; done' > e2_b0.1_reno_t2_ss.txt &
    snd0 iperf3 -c 10.0.0.101 -C reno -t 60 -i 0.5 -J --logfile e2_b0.1_reno_t2.json

Reno, trial 3:

    snd0 timeout 65 sh -c 'while :; do date +%s.%N; ss -tin dst 10.0.0.101:5201; sleep 0.01; done' > e2_b0.1_reno_t3_ss.txt &
    snd0 iperf3 -c 10.0.0.101 -C reno -t 60 -i 0.5 -J --logfile e2_b0.1_reno_t3.json

Reno, trial 4:

    snd0 timeout 65 sh -c 'while :; do date +%s.%N; ss -tin dst 10.0.0.101:5201; sleep 0.01; done' > e2_b0.1_reno_t4_ss.txt &
    snd0 iperf3 -c 10.0.0.101 -C reno -t 60 -i 0.5 -J --logfile e2_b0.1_reno_t4.json

Reno, trial 5:

    snd0 timeout 65 sh -c 'while :; do date +%s.%N; ss -tin dst 10.0.0.101:5201; sleep 0.01; done' > e2_b0.1_reno_t5_ss.txt &
    snd0 iperf3 -c 10.0.0.101 -C reno -t 60 -i 0.5 -J --logfile e2_b0.1_reno_t5.json

CUBIC, trial 1:

    snd0 timeout 65 sh -c 'while :; do date +%s.%N; ss -tin dst 10.0.0.101:5201; sleep 0.01; done' > e2_b0.1_cubic_t1_ss.txt &
    snd0 iperf3 -c 10.0.0.101 -C cubic -t 60 -i 0.5 -J --logfile e2_b0.1_cubic_t1.json

CUBIC, trial 2:

    snd0 timeout 65 sh -c 'while :; do date +%s.%N; ss -tin dst 10.0.0.101:5201; sleep 0.01; done' > e2_b0.1_cubic_t2_ss.txt &
    snd0 iperf3 -c 10.0.0.101 -C cubic -t 60 -i 0.5 -J --logfile e2_b0.1_cubic_t2.json

CUBIC, trial 3:

    snd0 timeout 65 sh -c 'while :; do date +%s.%N; ss -tin dst 10.0.0.101:5201; sleep 0.01; done' > e2_b0.1_cubic_t3_ss.txt &
    snd0 iperf3 -c 10.0.0.101 -C cubic -t 60 -i 0.5 -J --logfile e2_b0.1_cubic_t3.json

CUBIC, trial 4:

    snd0 timeout 65 sh -c 'while :; do date +%s.%N; ss -tin dst 10.0.0.101:5201; sleep 0.01; done' > e2_b0.1_cubic_t4_ss.txt &
    snd0 iperf3 -c 10.0.0.101 -C cubic -t 60 -i 0.5 -J --logfile e2_b0.1_cubic_t4.json

CUBIC, trial 5:

    snd0 timeout 65 sh -c 'while :; do date +%s.%N; ss -tin dst 10.0.0.101:5201; sleep 0.01; done' > e2_b0.1_cubic_t5_ss.txt &
    snd0 iperf3 -c 10.0.0.101 -C cubic -t 60 -i 0.5 -J --logfile e2_b0.1_cubic_t5.json

BBR, trial 1:

    snd0 timeout 65 sh -c 'while :; do date +%s.%N; ss -tin dst 10.0.0.101:5201; sleep 0.01; done' > e2_b0.1_bbr_t1_ss.txt &
    snd0 iperf3 -c 10.0.0.101 -C bbr -t 60 -i 0.5 -J --logfile e2_b0.1_bbr_t1.json

BBR, trial 2:

    snd0 timeout 65 sh -c 'while :; do date +%s.%N; ss -tin dst 10.0.0.101:5201; sleep 0.01; done' > e2_b0.1_bbr_t2_ss.txt &
    snd0 iperf3 -c 10.0.0.101 -C bbr -t 60 -i 0.5 -J --logfile e2_b0.1_bbr_t2.json

BBR, trial 3:

    snd0 timeout 65 sh -c 'while :; do date +%s.%N; ss -tin dst 10.0.0.101:5201; sleep 0.01; done' > e2_b0.1_bbr_t3_ss.txt &
    snd0 iperf3 -c 10.0.0.101 -C bbr -t 60 -i 0.5 -J --logfile e2_b0.1_bbr_t3.json

BBR, trial 4:

    snd0 timeout 65 sh -c 'while :; do date +%s.%N; ss -tin dst 10.0.0.101:5201; sleep 0.01; done' > e2_b0.1_bbr_t4_ss.txt &
    snd0 iperf3 -c 10.0.0.101 -C bbr -t 60 -i 0.5 -J --logfile e2_b0.1_bbr_t4.json

BBR, trial 5:

    snd0 timeout 65 sh -c 'while :; do date +%s.%N; ss -tin dst 10.0.0.101:5201; sleep 0.01; done' > e2_b0.1_bbr_t5_ss.txt &
    snd0 iperf3 -c 10.0.0.101 -C bbr -t 60 -i 0.5 -J --logfile e2_b0.1_bbr_t5.json


4x buffer

Reno, trial 1:

    snd0 timeout 65 sh -c 'while :; do date +%s.%N; ss -tin dst 10.0.0.101:5201; sleep 0.01; done' > e2_b4_reno_t1_ss.txt &
    snd0 iperf3 -c 10.0.0.101 -C reno -t 60 -i 0.5 -J --logfile e2_b4_reno_t1.json

Reno, trial 2:

    snd0 timeout 65 sh -c 'while :; do date +%s.%N; ss -tin dst 10.0.0.101:5201; sleep 0.01; done' > e2_b4_reno_t2_ss.txt &
    snd0 iperf3 -c 10.0.0.101 -C reno -t 60 -i 0.5 -J --logfile e2_b4_reno_t2.json

Reno, trial 3:

    snd0 timeout 65 sh -c 'while :; do date +%s.%N; ss -tin dst 10.0.0.101:5201; sleep 0.01; done' > e2_b4_reno_t3_ss.txt &
    snd0 iperf3 -c 10.0.0.101 -C reno -t 60 -i 0.5 -J --logfile e2_b4_reno_t3.json

Reno, trial 4:

    snd0 timeout 65 sh -c 'while :; do date +%s.%N; ss -tin dst 10.0.0.101:5201; sleep 0.01; done' > e2_b4_reno_t4_ss.txt &
    snd0 iperf3 -c 10.0.0.101 -C reno -t 60 -i 0.5 -J --logfile e2_b4_reno_t4.json

Reno, trial 5:

    snd0 timeout 65 sh -c 'while :; do date +%s.%N; ss -tin dst 10.0.0.101:5201; sleep 0.01; done' > e2_b4_reno_t5_ss.txt &
    snd0 iperf3 -c 10.0.0.101 -C reno -t 60 -i 0.5 -J --logfile e2_b4_reno_t5.json

CUBIC, trial 1:

    snd0 timeout 65 sh -c 'while :; do date +%s.%N; ss -tin dst 10.0.0.101:5201; sleep 0.01; done' > e2_b4_cubic_t1_ss.txt &
    snd0 iperf3 -c 10.0.0.101 -C cubic -t 60 -i 0.5 -J --logfile e2_b4_cubic_t1.json

CUBIC, trial 2:

    snd0 timeout 65 sh -c 'while :; do date +%s.%N; ss -tin dst 10.0.0.101:5201; sleep 0.01; done' > e2_b4_cubic_t2_ss.txt &
    snd0 iperf3 -c 10.0.0.101 -C cubic -t 60 -i 0.5 -J --logfile e2_b4_cubic_t2.json

CUBIC, trial 3:

    snd0 timeout 65 sh -c 'while :; do date +%s.%N; ss -tin dst 10.0.0.101:5201; sleep 0.01; done' > e2_b4_cubic_t3_ss.txt &
    snd0 iperf3 -c 10.0.0.101 -C cubic -t 60 -i 0.5 -J --logfile e2_b4_cubic_t3.json

CUBIC, trial 4:

    snd0 timeout 65 sh -c 'while :; do date +%s.%N; ss -tin dst 10.0.0.101:5201; sleep 0.01; done' > e2_b4_cubic_t4_ss.txt &
    snd0 iperf3 -c 10.0.0.101 -C cubic -t 60 -i 0.5 -J --logfile e2_b4_cubic_t4.json

CUBIC, trial 5:

    snd0 timeout 65 sh -c 'while :; do date +%s.%N; ss -tin dst 10.0.0.101:5201; sleep 0.01; done' > e2_b4_cubic_t5_ss.txt &
    snd0 iperf3 -c 10.0.0.101 -C cubic -t 60 -i 0.5 -J --logfile e2_b4_cubic_t5.json

BBR, trial 1:

    snd0 timeout 65 sh -c 'while :; do date +%s.%N; ss -tin dst 10.0.0.101:5201; sleep 0.01; done' > e2_b4_bbr_t1_ss.txt &
    snd0 iperf3 -c 10.0.0.101 -C bbr -t 60 -i 0.5 -J --logfile e2_b4_bbr_t1.json

BBR, trial 2:

    snd0 timeout 65 sh -c 'while :; do date +%s.%N; ss -tin dst 10.0.0.101:5201; sleep 0.01; done' > e2_b4_bbr_t2_ss.txt &
    snd0 iperf3 -c 10.0.0.101 -C bbr -t 60 -i 0.5 -J --logfile e2_b4_bbr_t2.json

BBR, trial 3:

    snd0 timeout 65 sh -c 'while :; do date +%s.%N; ss -tin dst 10.0.0.101:5201; sleep 0.01; done' > e2_b4_bbr_t3_ss.txt &
    snd0 iperf3 -c 10.0.0.101 -C bbr -t 60 -i 0.5 -J --logfile e2_b4_bbr_t3.json

BBR, trial 4:

    snd0 timeout 65 sh -c 'while :; do date +%s.%N; ss -tin dst 10.0.0.101:5201; sleep 0.01; done' > e2_b4_bbr_t4_ss.txt &
    snd0 iperf3 -c 10.0.0.101 -C bbr -t 60 -i 0.5 -J --logfile e2_b4_bbr_t4.json

BBR, trial 5:

    snd0 timeout 65 sh -c 'while :; do date +%s.%N; ss -tin dst 10.0.0.101:5201; sleep 0.01; done' > e2_b4_bbr_t5_ss.txt &
    snd0 iperf3 -c 10.0.0.101 -C bbr -t 60 -i 0.5 -J --logfile e2_b4_bbr_t5.json


The 1x commands are the Experiment 1 trials. They are written out in
scripts/run_e1.py and the files are e1_b1_<algo>_t<n>_ss.txt and .json.

Running this file does the 0.1x and 4x sessions, 15 trials each, and
writes the logs under /home/ubuntu/e2data. From the VM:

    sudo python3 scripts/run_e2.py
"""

import os
import sys
import time

ALGOS = ("reno", "cubic", "bbr")
TRIALS = (1, 2, 3, 4, 5)
# prefix is the stem analyze.py opens. The 1x buffer is the E1 set.
SESSIONS = (
    (0.1, "e2_b0.1"),
    (4.0, "e2_b4"),
)
OUT = "/home/ubuntu/e2data"
DURATION = 60
SAMPLER_S = 65


def stems():
    """Basenames analyze.py looks up under data/e2, plus the 1x names in data/e1."""
    names = ["e1_b1_%s_t%d" % (algo, trial) for algo in ALGOS for trial in TRIALS]
    for _buf, prefix in SESSIONS:
        names.extend("%s_%s_t%d" % (prefix, algo, trial) for algo in ALGOS for trial in TRIALS)
    return names


def log(text):
    print(text, flush=True)


def start_net(buf):
    sys.path.insert(0, "/home/ubuntu")
    from mininet.link import TCLink
    from mininet.log import setLogLevel
    from mininet.net import Mininet
    from mininet.node import OVSBridge
    from dumbbell import Dumbbell, MTU, delay_seconds

    setLogLevel("info")
    bw = 50
    delay = "10ms"
    rtt = 2 * delay_seconds(delay)
    bdp_pkts = bw * 1e6 * rtt / 8 / MTU
    q = max(1, int(round(buf * bdp_pkts)))
    log("*** buf %s, RTT_min = %.0f ms, BDP = %.0f pkts, B = %d pkts" % (
        buf, rtt * 1000, bdp_pkts, q))
    topo = Dumbbell(bw=bw, delay=delay, q=q, loss=0)
    net = Mininet(topo=topo, link=TCLink, switch=OVSBridge, controller=None)
    net.start()
    for node in net.hosts + net.switches:
        for intf in node.intfNames():
            if intf != "lo":
                node.cmd("ethtool -K %s tso off gso off gro off" % intf)
    for host in net.hosts:
        host.cmd("sysctl -w net.ipv4.tcp_no_metrics_save=1")
        if host.name.startswith("rcv"):
            host.cmd("iperf3 -s -D")
    log(net.get("s1").cmd("tc qdisc show dev s1-eth1").strip())
    log("PING snd0\n" + net.get("snd0").cmd("ping -c 6 -i 0.2 10.0.0.101").strip())
    return net


def run_trial(net, prefix, algo, trial):
    snd0 = net.get("snd0")
    stem = "%s_%s_t%d" % (prefix, algo, trial)
    json_path = "%s/%s.json" % (OUT, stem)
    ss_path = "%s/%s_ss.txt" % (OUT, stem)
    for path in (json_path, ss_path):
        if os.path.exists(path):
            os.remove(path)
    snd0.cmd(
        "timeout %d sh -c 'while :; do date +%%s.%%N; ss -tin dst 10.0.0.101:5201; sleep 0.01; done' > %s 2>/dev/null &"
        % (SAMPLER_S, ss_path)
    )
    time.sleep(0.3)
    log("START %s" % stem)
    snd0.cmd(
        "iperf3 -c 10.0.0.101 -C %s -t %d -i 0.5 -J --logfile %s > /dev/null 2>&1"
        % (algo, DURATION, json_path)
    )
    deadline = time.time() + 20
    while time.time() < deadline:
        if os.path.exists(json_path) and os.path.getsize(json_path) > 1000 and '"end"' in open(json_path).read():
            break
        time.sleep(1)
    else:
        log("WARN %s timed out waiting for JSON" % stem)
    time.sleep(6)
    log("DONE %s json=%d ss=%d" % (
        stem,
        os.path.getsize(json_path) if os.path.exists(json_path) else 0,
        os.path.getsize(ss_path) if os.path.exists(ss_path) else 0,
    ))
    snd0.cmd("pkill -f '[i]perf3 -c' || true")
    time.sleep(2)


def main():
    os.makedirs(OUT, exist_ok=True)
    for buf, prefix in SESSIONS:
        net = start_net(buf)
        try:
            for algo in ALGOS:
                for trial in TRIALS:
                    run_trial(net, prefix, algo, trial)
        finally:
            os.system("pkill -f 'iperf3 -s' || true")
            net.stop()
            log("STOPPED buf %s" % buf)


if __name__ == "__main__":
    main()
