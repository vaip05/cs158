#!/usr/bin/env python3
"""E3: two flows, same algorithm, different RTTs.

Start the network once, from the directory that contains dumbbell.py:

    sudo python3 dumbbell.py --bw 50 --delay 10ms --delay1 40ms --buf 1

Each trial is four lines at the Mininet prompt. Start a sampler on each
sender, then start snd1 in the background and snd0 immediately after it.
Wait until the prompt returns, then about 10 s more, so the samplers
finish before the next trial. Delete a .json before repeating its trial.
iperf3 appends to a logfile that already exists.

Reno, trial 1:

    snd0 timeout 68 sh -c 'while :; do date +%s.%N; ss -tin dst 10.0.0.101:5201; sleep 0.01; done' > e3_d40_reno_t1_snd0_ss.txt &
    snd1 timeout 68 sh -c 'while :; do date +%s.%N; ss -tin dst 10.0.0.102:5201; sleep 0.01; done' > e3_d40_reno_t1_snd1_ss.txt &
    snd1 iperf3 -c 10.0.0.102 -C reno -t 60 -i 0.5 -J --logfile e3_d40_reno_t1_snd1.json &
    snd0 iperf3 -c 10.0.0.101 -C reno -t 60 -i 0.5 -J --logfile e3_d40_reno_t1_snd0.json

Reno, trial 2:

    snd0 timeout 68 sh -c 'while :; do date +%s.%N; ss -tin dst 10.0.0.101:5201; sleep 0.01; done' > e3_d40_reno_t2_snd0_ss.txt &
    snd1 timeout 68 sh -c 'while :; do date +%s.%N; ss -tin dst 10.0.0.102:5201; sleep 0.01; done' > e3_d40_reno_t2_snd1_ss.txt &
    snd1 iperf3 -c 10.0.0.102 -C reno -t 60 -i 0.5 -J --logfile e3_d40_reno_t2_snd1.json &
    snd0 iperf3 -c 10.0.0.101 -C reno -t 60 -i 0.5 -J --logfile e3_d40_reno_t2_snd0.json

Reno, trial 3:

    snd0 timeout 68 sh -c 'while :; do date +%s.%N; ss -tin dst 10.0.0.101:5201; sleep 0.01; done' > e3_d40_reno_t3_snd0_ss.txt &
    snd1 timeout 68 sh -c 'while :; do date +%s.%N; ss -tin dst 10.0.0.102:5201; sleep 0.01; done' > e3_d40_reno_t3_snd1_ss.txt &
    snd1 iperf3 -c 10.0.0.102 -C reno -t 60 -i 0.5 -J --logfile e3_d40_reno_t3_snd1.json &
    snd0 iperf3 -c 10.0.0.101 -C reno -t 60 -i 0.5 -J --logfile e3_d40_reno_t3_snd0.json

Reno, trial 4:

    snd0 timeout 68 sh -c 'while :; do date +%s.%N; ss -tin dst 10.0.0.101:5201; sleep 0.01; done' > e3_d40_reno_t4_snd0_ss.txt &
    snd1 timeout 68 sh -c 'while :; do date +%s.%N; ss -tin dst 10.0.0.102:5201; sleep 0.01; done' > e3_d40_reno_t4_snd1_ss.txt &
    snd1 iperf3 -c 10.0.0.102 -C reno -t 60 -i 0.5 -J --logfile e3_d40_reno_t4_snd1.json &
    snd0 iperf3 -c 10.0.0.101 -C reno -t 60 -i 0.5 -J --logfile e3_d40_reno_t4_snd0.json

Reno, trial 5:

    snd0 timeout 68 sh -c 'while :; do date +%s.%N; ss -tin dst 10.0.0.101:5201; sleep 0.01; done' > e3_d40_reno_t5_snd0_ss.txt &
    snd1 timeout 68 sh -c 'while :; do date +%s.%N; ss -tin dst 10.0.0.102:5201; sleep 0.01; done' > e3_d40_reno_t5_snd1_ss.txt &
    snd1 iperf3 -c 10.0.0.102 -C reno -t 60 -i 0.5 -J --logfile e3_d40_reno_t5_snd1.json &
    snd0 iperf3 -c 10.0.0.101 -C reno -t 60 -i 0.5 -J --logfile e3_d40_reno_t5_snd0.json

CUBIC, trial 1:

    snd0 timeout 68 sh -c 'while :; do date +%s.%N; ss -tin dst 10.0.0.101:5201; sleep 0.01; done' > e3_d40_cubic_t1_snd0_ss.txt &
    snd1 timeout 68 sh -c 'while :; do date +%s.%N; ss -tin dst 10.0.0.102:5201; sleep 0.01; done' > e3_d40_cubic_t1_snd1_ss.txt &
    snd1 iperf3 -c 10.0.0.102 -C cubic -t 60 -i 0.5 -J --logfile e3_d40_cubic_t1_snd1.json &
    snd0 iperf3 -c 10.0.0.101 -C cubic -t 60 -i 0.5 -J --logfile e3_d40_cubic_t1_snd0.json

CUBIC, trial 2:

    snd0 timeout 68 sh -c 'while :; do date +%s.%N; ss -tin dst 10.0.0.101:5201; sleep 0.01; done' > e3_d40_cubic_t2_snd0_ss.txt &
    snd1 timeout 68 sh -c 'while :; do date +%s.%N; ss -tin dst 10.0.0.102:5201; sleep 0.01; done' > e3_d40_cubic_t2_snd1_ss.txt &
    snd1 iperf3 -c 10.0.0.102 -C cubic -t 60 -i 0.5 -J --logfile e3_d40_cubic_t2_snd1.json &
    snd0 iperf3 -c 10.0.0.101 -C cubic -t 60 -i 0.5 -J --logfile e3_d40_cubic_t2_snd0.json

CUBIC, trial 3:

    snd0 timeout 68 sh -c 'while :; do date +%s.%N; ss -tin dst 10.0.0.101:5201; sleep 0.01; done' > e3_d40_cubic_t3_snd0_ss.txt &
    snd1 timeout 68 sh -c 'while :; do date +%s.%N; ss -tin dst 10.0.0.102:5201; sleep 0.01; done' > e3_d40_cubic_t3_snd1_ss.txt &
    snd1 iperf3 -c 10.0.0.102 -C cubic -t 60 -i 0.5 -J --logfile e3_d40_cubic_t3_snd1.json &
    snd0 iperf3 -c 10.0.0.101 -C cubic -t 60 -i 0.5 -J --logfile e3_d40_cubic_t3_snd0.json

CUBIC, trial 4:

    snd0 timeout 68 sh -c 'while :; do date +%s.%N; ss -tin dst 10.0.0.101:5201; sleep 0.01; done' > e3_d40_cubic_t4_snd0_ss.txt &
    snd1 timeout 68 sh -c 'while :; do date +%s.%N; ss -tin dst 10.0.0.102:5201; sleep 0.01; done' > e3_d40_cubic_t4_snd1_ss.txt &
    snd1 iperf3 -c 10.0.0.102 -C cubic -t 60 -i 0.5 -J --logfile e3_d40_cubic_t4_snd1.json &
    snd0 iperf3 -c 10.0.0.101 -C cubic -t 60 -i 0.5 -J --logfile e3_d40_cubic_t4_snd0.json

CUBIC, trial 5:

    snd0 timeout 68 sh -c 'while :; do date +%s.%N; ss -tin dst 10.0.0.101:5201; sleep 0.01; done' > e3_d40_cubic_t5_snd0_ss.txt &
    snd1 timeout 68 sh -c 'while :; do date +%s.%N; ss -tin dst 10.0.0.102:5201; sleep 0.01; done' > e3_d40_cubic_t5_snd1_ss.txt &
    snd1 iperf3 -c 10.0.0.102 -C cubic -t 60 -i 0.5 -J --logfile e3_d40_cubic_t5_snd1.json &
    snd0 iperf3 -c 10.0.0.101 -C cubic -t 60 -i 0.5 -J --logfile e3_d40_cubic_t5_snd0.json

Running this file does those ten trials in one Mininet session and writes
the logs under /home/ubuntu/e3data. From the VM:

    sudo python3 scripts/run_e3.py
"""
import os
import sys
import time

sys.path.insert(0, "/home/ubuntu")

from mininet.link import TCLink
from mininet.log import setLogLevel
from mininet.net import Mininet
from mininet.node import OVSBridge

from dumbbell import Dumbbell, MTU, delay_seconds

OUT = "/home/ubuntu/e3data"
DURATION = 60
SAMPLER_S = 68
ALGOS = ("reno", "cubic")
TRIALS = (1, 2, 3, 4, 5)


def log(text):
    print(text, flush=True)


def start_net():
    bw = 50
    delay = "10ms"
    delay1 = "40ms"
    buf = 1.0
    rtt = 2 * delay_seconds(delay)
    bdp_pkts = bw * 1e6 * rtt / 8 / MTU
    q = max(1, int(round(buf * bdp_pkts)))
    log("*** RTT_min = %.0f ms, BDP = %.0f pkts, B = %s x BDP = %d pkts, delay1 = %s" % (
        rtt * 1000, bdp_pkts, buf, q, delay1))

    topo = Dumbbell(bw=bw, delay=delay, delay1=delay1, q=q, loss=0)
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
    log("PING snd1\n" + net.get("snd1").cmd("ping -c 6 -i 0.2 10.0.0.102").strip())
    return net


def run_trial(net, algo, trial):
    snd0 = net.get("snd0")
    snd1 = net.get("snd1")
    tag = "e3_d40_%s_t%d" % (algo, trial)
    json0 = "%s/%s_snd0.json" % (OUT, tag)
    json1 = "%s/%s_snd1.json" % (OUT, tag)
    ss0 = "%s/%s_snd0_ss.txt" % (OUT, tag)
    ss1 = "%s/%s_snd1_ss.txt" % (OUT, tag)
    for path in (json0, json1, ss0, ss1):
        if os.path.exists(path):
            os.remove(path)

    # Samplers before the flows, or the start of the trace is missing.
    snd0.cmd(
        "timeout %d sh -c 'while :; do date +%%s.%%N; ss -tin dst 10.0.0.101:5201; sleep 0.01; done' > %s 2>/dev/null &"
        % (SAMPLER_S, ss0)
    )
    snd1.cmd(
        "timeout %d sh -c 'while :; do date +%%s.%%N; ss -tin dst 10.0.0.102:5201; sleep 0.01; done' > %s 2>/dev/null &"
        % (SAMPLER_S, ss1)
    )
    time.sleep(0.4)
    log("START %s" % tag)
    # Handout order: the longer-RTT flow in the background, then snd0.
    snd1.cmd(
        "iperf3 -c 10.0.0.102 -C %s -t %d -i 0.5 -J --logfile %s > /dev/null 2>&1 &"
        % (algo, DURATION, json1)
    )
    snd0.cmd(
        "iperf3 -c 10.0.0.101 -C %s -t %d -i 0.5 -J --logfile %s > /dev/null 2>&1"
        % (algo, DURATION, json0)
    )

    deadline = time.time() + 25
    while time.time() < deadline:
        ready = True
        for path in (json0, json1):
            if not os.path.exists(path) or os.path.getsize(path) < 1000:
                ready = False
                break
            if '"end"' not in open(path).read():
                ready = False
                break
        if ready:
            break
        time.sleep(1)
    else:
        log("WARN %s timed out waiting for JSON" % tag)

    # Sampler timeout is 68 s from before the 60 s flow. Wait it out so the
    # next trial's sockets are not mixed into this trace.
    time.sleep(10)
    sizes = []
    for path in (json0, json1, ss0, ss1):
        sizes.append(os.path.getsize(path) if os.path.exists(path) else 0)
    log("DONE %s json0=%d json1=%d ss0=%d ss1=%d" % (tag, sizes[0], sizes[1], sizes[2], sizes[3]))
    # The bracket keeps pkill from matching its own command line.
    snd0.cmd("pkill -f '[i]perf3 -c' || true")
    snd1.cmd("pkill -f '[i]perf3 -c' || true")
    time.sleep(2)


def main():
    os.makedirs(OUT, exist_ok=True)
    setLogLevel("info")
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
