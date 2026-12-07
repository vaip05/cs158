#!/usr/bin/env python3
"""Run the E5 and E6 Mininet trials from the runbook.

Same topology, offload, and sysctl setup as dumbbell.py. Each trial is the
runbook's iperf3 command, and E5 also starts the ss sampler first. Writes
straight into data/e5 and data/e6. A trial that already has a usable log is
skipped, so a stopped run can be resumed.
"""

import argparse
import json
import os
import statistics
import sys
import time
from pathlib import Path

from mininet.link import TCLink
from mininet.log import setLogLevel
from mininet.net import Mininet
from mininet.node import OVSBridge

from dumbbell import Dumbbell, MTU, delay_seconds

ROOT = Path(__file__).resolve().parent
BW = 50.0
DELAY = "10ms"
BUF = 1.0
ALGORITHMS = ("reno", "cubic", "bbr")
LOSS_PCT = (0.01, 0.1, 0.5, 1.0, 2.0)
TRANSFERS = (("64k", 65536), ("1m", 1048576), ("10m", 10485760))


def log(message):
    print(time.strftime("%H:%M:%S"), message, flush=True)


def loss_tag(loss_pct):
    """Match analyze_e5_e6.py's filename tag."""
    return str(loss_pct).rstrip("0").rstrip(".")


def start_cpu_loops():
    """One idle-priority busy loop per vCPU, as in the handout."""
    running = os.popen("pgrep -fc 'while :; do :; done'").read().strip()
    try:
        count = int(running)
    except ValueError:
        count = 0
    if count >= 2:
        log("cpu loops already running (%s)" % running)
        return
    n = os.cpu_count() or 2
    for _ in range(n):
        os.system("chrt -i 0 sh -c 'while :; do :; done' >/dev/null 2>&1 &")
    log("started %d idle cpu loops" % n)


def prepare(net):
    for node in net.hosts + net.switches:
        for intf in node.intfNames():
            if intf != "lo":
                node.cmd("ethtool -K %s tso off gso off gro off" % intf)
    for host in net.hosts:
        host.cmd("sysctl -w net.ipv4.tcp_no_metrics_save=1")
        if host.name.startswith("rcv"):
            host.cmd("iperf3 -s -D")


def start_net(loss):
    rtt = 2 * delay_seconds(DELAY)
    bdp_pkts = BW * 1e6 * rtt / 8 / MTU
    queue = max(1, int(round(BUF * bdp_pkts)))
    log("RTT_min = %.0f ms, BDP = %.0f pkts, B = %d pkts, loss = %s" % (
        rtt * 1000, bdp_pkts, queue, loss))
    topo = Dumbbell(bw=BW, delay=DELAY, q=queue, loss=loss)
    net = Mininet(topo=topo, link=TCLink, switch=OVSBridge, controller=None)
    net.start()
    prepare(net)
    return net


def stop_net(net):
    os.system("pkill -f 'iperf3 -s' >/dev/null 2>&1 || true")
    if net is not None:
        net.stop()


def ping_times(text):
    times = []
    for line in text.splitlines():
        marker = "time="
        if marker not in line:
            continue
        try:
            times.append(float(line.split(marker, 1)[1].split()[0]))
        except ValueError:
            continue
    return times


def validate(net):
    qdisc = os.popen("tc qdisc show dev s1-eth1").read()
    log("qdisc:\n%s" % qdisc.strip())
    ping = net.get("snd0").cmd("ping -c 10 -i 0.2 10.0.0.101")
    log("ping:\n%s" % ping.strip())
    times = ping_times(ping)
    # First reply also waits for ARP.
    steady = times[1:] if len(times) > 1 else times
    if len(steady) < 5:
        raise SystemExit("validation ping did not return enough RTTs")
    spread = max(steady) - min(steady)
    log("ping steady mean %.2f ms, spread %.2f ms" % (statistics.mean(steady), spread))
    if "limit 83" not in qdisc:
        raise SystemExit("bottleneck queue is not limit 83")
    if spread > 5:
        raise SystemExit("ping RTT spread is %.2f ms; VM timers look late" % spread)
    return statistics.mean(steady)


def e6_usable(path, nbytes):
    """Reject logs stuck on iperf3's 1s tick or its 128KB block."""
    if not json_ok(path):
        return False
    raw = path.read_text()
    decoder = json.JSONDecoder()
    index = 0
    last = None
    while index < len(raw):
        while index < len(raw) and raw[index].isspace():
            index += 1
        if index >= len(raw):
            break
        last, index = decoder.raw_decode(raw, index)
    sent = last["end"]["sum_sent"]
    actual = sent.get("bytes") or 0
    interval = last.get("start", {}).get("test_start", {}).get("interval", 1)
    # The default 1s stats interval rounds every short transfer up to the next second.
    if interval is None or float(interval) >= 0.5:
        return False
    if actual < nbytes or actual > int(nbytes * 1.02):
        return False
    return True


def json_ok(path, need_intervals=False):
    if not path.exists() or path.stat().st_size < 20:
        return False
    try:
        raw = path.read_text()
        decoder = json.JSONDecoder()
        index = 0
        last = None
        while index < len(raw):
            while index < len(raw) and raw[index].isspace():
                index += 1
            if index >= len(raw):
                break
            last, index = decoder.raw_decode(raw, index)
        end = last.get("end", {})
        sent = end.get("sum_sent", {})
        if not sent.get("seconds"):
            return False
        if need_intervals and not last.get("intervals"):
            return False
    except (ValueError, AttributeError, json.JSONDecodeError):
        return False
    return True


def wait_for_sampler():
    for _ in range(15):
        status = os.system("pgrep -f 'ss -tin dst 10.0.0.101' >/dev/null 2>&1")
        if status != 0:
            return
        time.sleep(1)


def run_e5_trial(net, loss_pct, algorithm, trial):
    folder = ROOT / "data" / "e5"
    folder.mkdir(parents=True, exist_ok=True)
    stem = "e5_l%s_%s_t%d" % (loss_tag(loss_pct), algorithm, trial)
    ss_path = folder / (stem + "_ss.txt")
    json_path = folder / (stem + ".json")
    if json_ok(json_path, need_intervals=True) and ss_path.exists() and ss_path.stat().st_size > 1000:
        log("skip %s" % stem)
        return
    if json_path.exists():
        json_path.unlink()
    sender = net.get("snd0")
    log("start %s" % stem)
    sender.cmd(
        "timeout 35 sh -c 'while :; do date +%%s.%%N; ss -tin dst 10.0.0.101:5201; sleep 0.01; done' > %s &"
        % ss_path
    )
    sender.cmd(
        "iperf3 -c 10.0.0.101 -C %s -t 30 -i 0.5 -J --logfile %s" % (algorithm, json_path)
    )
    time.sleep(6)
    wait_for_sampler()
    if not json_ok(json_path, need_intervals=True):
        raise SystemExit("iperf3 log missing or empty: %s" % json_path)
    if not ss_path.exists() or ss_path.stat().st_size < 1000:
        raise SystemExit("sampler log missing or empty: %s" % ss_path)
    log("done %s json=%d ss=%d" % (stem, json_path.stat().st_size, ss_path.stat().st_size))


def run_e6_trial(net, size_tag, nbytes, algorithm, trial):
    folder = ROOT / "data" / "e6"
    folder.mkdir(parents=True, exist_ok=True)
    stem = "e6_n%s_%s_t%d" % (size_tag, algorithm, trial)
    json_path = folder / (stem + ".json")
    ss_path = json_path.with_name(stem + "_ss.txt")
    if e6_usable(json_path, nbytes) and ss_path.exists() and ss_path.stat().st_size > 500:
        log("skip %s" % stem)
        return
    if json_path.exists():
        json_path.unlink()
    if ss_path.exists():
        ss_path.unlink()
    sender = net.get("snd0")
    log("start %s" % stem)
    # iperf3 refuses a report interval under 0.1s, and -n ends on that tick,
    # so sum_sent.seconds is coarse. The ss sampler is what resolves the
    # short transfers. 64KB also uses a 64KB block so the byte count matches.
    block = " -l 65536" if nbytes <= 65536 else ""
    sender.cmd(
        "timeout 8 sh -c 'while :; do date +%%s.%%N; ss -tin dst 10.0.0.101:5201; sleep 0.001; done' > %s &"
        % ss_path
    )
    sender.cmd(
        "iperf3 -c 10.0.0.101 -C %s -n %d%s -i 0.1 -J --logfile %s"
        % (algorithm, nbytes, block, json_path)
    )
    os.system("ps -eo pid,args | awk '/ss -tin dst 10.0.0.101/ && !/awk/ {print $1}' | xargs -r kill")
    if not json_ok(json_path):
        raise SystemExit("iperf3 log missing or empty: %s" % json_path)
    if not ss_path.exists() or ss_path.stat().st_size < 500:
        raise SystemExit("sampler log missing or empty: %s" % ss_path)
    log("done %s json=%d ss=%d" % (stem, json_path.stat().st_size, ss_path.stat().st_size))


def run_e6():
    net = start_net(0)
    try:
        for size_tag, nbytes in TRANSFERS:
            for algorithm in ALGORITHMS:
                for trial in range(1, 6):
                    run_e6_trial(net, size_tag, nbytes, algorithm, trial)
    finally:
        stop_net(net)


def run_e5():
    for loss_pct in LOSS_PCT:
        net = start_net(loss_pct)
        try:
            for algorithm in ALGORITHMS:
                for trial in range(1, 6):
                    run_e5_trial(net, loss_pct, algorithm, trial)
        finally:
            stop_net(net)


def main():
    if os.geteuid() != 0:
        raise SystemExit("run with sudo")
    parser = argparse.ArgumentParser()
    parser.add_argument("--part", choices=("all", "e5", "e6", "validate"), default="all")
    args = parser.parse_args()
    os.chdir(ROOT)
    os.system("mn -c >/dev/null 2>&1 || true")
    start_cpu_loops()
    net = start_net(0)
    try:
        validate(net)
    finally:
        stop_net(net)
    if args.part == "validate":
        return
    if args.part in ("all", "e6"):
        run_e6()
    if args.part in ("all", "e5"):
        run_e5()
    log("finished %s" % args.part)


if __name__ == "__main__":
    setLogLevel("info")
    try:
        main()
    except BaseException:
        os.system("pkill -f 'iperf3' >/dev/null 2>&1 || true")
        os.system("mn -c >/dev/null 2>&1 || true")
        raise
