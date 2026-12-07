#!/usr/bin/env python3
"""E1: single flow, cwnd(t), buffer = 1 BDP.

Start the network once, from the directory that contains dumbbell.py:

    sudo python3 dumbbell.py --bw 50 --delay 10ms --buf 1

Each trial is two lines at the Mininet prompt. Start the sampler first, or
the slow-start part of the trace is missing. Wait until the prompt returns,
then about 5 s more, so the sampler finishes before the next trial. Delete
a .json before repeating its trial. iperf3 appends to a logfile that
already exists.

These file names are the ones analyze.py reads for the Experiment 1 plots
and for the 1x buffer in the Experiment 2 plots: e1_b1_<algo>_t<n>_ss.txt
and e1_b1_<algo>_t<n>.json, copied into data/e1.

Reno, trial 1:

    snd0 timeout 65 sh -c 'while :; do date +%s.%N; ss -tin dst 10.0.0.101:5201; sleep 0.01; done' > e1_b1_reno_t1_ss.txt &
    snd0 iperf3 -c 10.0.0.101 -C reno -t 60 -i 0.5 -J --logfile e1_b1_reno_t1.json

Reno, trial 2:

    snd0 timeout 65 sh -c 'while :; do date +%s.%N; ss -tin dst 10.0.0.101:5201; sleep 0.01; done' > e1_b1_reno_t2_ss.txt &
    snd0 iperf3 -c 10.0.0.101 -C reno -t 60 -i 0.5 -J --logfile e1_b1_reno_t2.json

Reno, trial 3:

    snd0 timeout 65 sh -c 'while :; do date +%s.%N; ss -tin dst 10.0.0.101:5201; sleep 0.01; done' > e1_b1_reno_t3_ss.txt &
    snd0 iperf3 -c 10.0.0.101 -C reno -t 60 -i 0.5 -J --logfile e1_b1_reno_t3.json

Reno, trial 4:

    snd0 timeout 65 sh -c 'while :; do date +%s.%N; ss -tin dst 10.0.0.101:5201; sleep 0.01; done' > e1_b1_reno_t4_ss.txt &
    snd0 iperf3 -c 10.0.0.101 -C reno -t 60 -i 0.5 -J --logfile e1_b1_reno_t4.json

Reno, trial 5:

    snd0 timeout 65 sh -c 'while :; do date +%s.%N; ss -tin dst 10.0.0.101:5201; sleep 0.01; done' > e1_b1_reno_t5_ss.txt &
    snd0 iperf3 -c 10.0.0.101 -C reno -t 60 -i 0.5 -J --logfile e1_b1_reno_t5.json

CUBIC, trial 1:

    snd0 timeout 65 sh -c 'while :; do date +%s.%N; ss -tin dst 10.0.0.101:5201; sleep 0.01; done' > e1_b1_cubic_t1_ss.txt &
    snd0 iperf3 -c 10.0.0.101 -C cubic -t 60 -i 0.5 -J --logfile e1_b1_cubic_t1.json

CUBIC, trial 2:

    snd0 timeout 65 sh -c 'while :; do date +%s.%N; ss -tin dst 10.0.0.101:5201; sleep 0.01; done' > e1_b1_cubic_t2_ss.txt &
    snd0 iperf3 -c 10.0.0.101 -C cubic -t 60 -i 0.5 -J --logfile e1_b1_cubic_t2.json

CUBIC, trial 3:

    snd0 timeout 65 sh -c 'while :; do date +%s.%N; ss -tin dst 10.0.0.101:5201; sleep 0.01; done' > e1_b1_cubic_t3_ss.txt &
    snd0 iperf3 -c 10.0.0.101 -C cubic -t 60 -i 0.5 -J --logfile e1_b1_cubic_t3.json

CUBIC, trial 4:

    snd0 timeout 65 sh -c 'while :; do date +%s.%N; ss -tin dst 10.0.0.101:5201; sleep 0.01; done' > e1_b1_cubic_t4_ss.txt &
    snd0 iperf3 -c 10.0.0.101 -C cubic -t 60 -i 0.5 -J --logfile e1_b1_cubic_t4.json

CUBIC, trial 5:

    snd0 timeout 65 sh -c 'while :; do date +%s.%N; ss -tin dst 10.0.0.101:5201; sleep 0.01; done' > e1_b1_cubic_t5_ss.txt &
    snd0 iperf3 -c 10.0.0.101 -C cubic -t 60 -i 0.5 -J --logfile e1_b1_cubic_t5.json

BBR, trial 1:

    snd0 timeout 65 sh -c 'while :; do date +%s.%N; ss -tin dst 10.0.0.101:5201; sleep 0.01; done' > e1_b1_bbr_t1_ss.txt &
    snd0 iperf3 -c 10.0.0.101 -C bbr -t 60 -i 0.5 -J --logfile e1_b1_bbr_t1.json

BBR, trial 2:

    snd0 timeout 65 sh -c 'while :; do date +%s.%N; ss -tin dst 10.0.0.101:5201; sleep 0.01; done' > e1_b1_bbr_t2_ss.txt &
    snd0 iperf3 -c 10.0.0.101 -C bbr -t 60 -i 0.5 -J --logfile e1_b1_bbr_t2.json

BBR, trial 3:

    snd0 timeout 65 sh -c 'while :; do date +%s.%N; ss -tin dst 10.0.0.101:5201; sleep 0.01; done' > e1_b1_bbr_t3_ss.txt &
    snd0 iperf3 -c 10.0.0.101 -C bbr -t 60 -i 0.5 -J --logfile e1_b1_bbr_t3.json

BBR, trial 4:

    snd0 timeout 65 sh -c 'while :; do date +%s.%N; ss -tin dst 10.0.0.101:5201; sleep 0.01; done' > e1_b1_bbr_t4_ss.txt &
    snd0 iperf3 -c 10.0.0.101 -C bbr -t 60 -i 0.5 -J --logfile e1_b1_bbr_t4.json

BBR, trial 5:

    snd0 timeout 65 sh -c 'while :; do date +%s.%N; ss -tin dst 10.0.0.101:5201; sleep 0.01; done' > e1_b1_bbr_t5_ss.txt &
    snd0 iperf3 -c 10.0.0.101 -C bbr -t 60 -i 0.5 -J --logfile e1_b1_bbr_t5.json

Running this file does those 15 trials in one Mininet session and writes
the logs under /home/ubuntu/e1data. From the VM:

    sudo python3 scripts/run_e1.py
"""

import os
import sys
import time

ALGOS = ("reno", "cubic", "bbr")
TRIALS = (1, 2, 3, 4, 5)
PREFIX = "e1_b1"
OUT = "/home/ubuntu/e1data"
DURATION = 60
SAMPLER_S = 65


def stems():
    """Basenames analyze.py looks up under data/e1."""
    return ["%s_%s_t%d" % (PREFIX, algo, trial) for algo in ALGOS for trial in TRIALS]


def log(text):
    print(text, flush=True)


def start_net():
    sys.path.insert(0, "/home/ubuntu")
    from mininet.link import TCLink
    from mininet.log import setLogLevel
    from mininet.net import Mininet
    from mininet.node import OVSBridge
    from dumbbell import Dumbbell, MTU, delay_seconds

    setLogLevel("info")
    bw = 50
    delay = "10ms"
    buf = 1.0
    rtt = 2 * delay_seconds(delay)
    bdp_pkts = bw * 1e6 * rtt / 8 / MTU
    q = max(1, int(round(buf * bdp_pkts)))
    log("*** RTT_min = %.0f ms, BDP = %.0f pkts, B = %s x BDP = %d pkts" % (
        rtt * 1000, bdp_pkts, buf, q))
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


def run_trial(net, algo, trial):
    snd0 = net.get("snd0")
    stem = "%s_%s_t%d" % (PREFIX, algo, trial)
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
    net = start_net()
    try:
        for algo in ALGOS:
            for trial in TRIALS:
                run_trial(net, algo, trial)
    finally:
        os.system("pkill -f 'iperf3 -s' || true")
        net.stop()
        log("STOPPED")


if __name__ == "__main__":
    main()
