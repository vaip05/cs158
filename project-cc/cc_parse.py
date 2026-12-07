"""Parse the sampler and iperf3 logs from one dumbbell trial.

A sampler file is a stream of `ss -tin` snapshots. Each snapshot starts
with a `date +%s.%N` timestamp line. iperf3 opens two sockets to port
5201: a control connection, whose cwnd stays near 10, and the data
connection. The data connection is the socket with the larger
bytes_acked.
"""

import json
import re
from dataclasses import dataclass

TIMESTAMP = re.compile(r"^(\d+\.\d+)\s*$")
CWND = re.compile(r"\bcwnd:(\d+)")
RTT = re.compile(r"\brtt:([\d.]+)/")
ACKED = re.compile(r"\bbytes_acked:(\d+)")
MSS = re.compile(r"\bmss:(\d+)")
CC_NAME = re.compile(r"^\s*(reno|cubic|bbr)\b")
BBR = re.compile(r"bbr:\(bw:([^,]+),mrtt:([^,]+),pacing_gain:([^,)]+)")


@dataclass
class Sample:
    """One data-connection observation."""

    t: float          # seconds since the first timestamp in the file
    cwnd: int         # packets
    rtt_ms: float     # smoothed RTT, milliseconds
    bytes_acked: int
    mss: int
    cc: str
    pacing_gain: float  # BBR only; None for Reno and CUBIC


def parse_ss(path):
    """Return data-connection samples in time order.

    Snapshots taken before the data socket exists are omitted. Time is
    still measured from the first timestamp in the file, so t = 0 is the
    start of the sampler, not the start of the flow.
    """
    snapshots = []
    current_ts = None
    current_lines = []

    def flush():
        if current_ts is not None:
            snapshots.append((current_ts, current_lines))

    with open(path, errors="replace") as handle:
        for line in handle:
            match = TIMESTAMP.match(line)
            if match:
                flush()
                current_ts = float(match.group(1))
                current_lines = []
            elif current_ts is not None:
                current_lines.append(line)
        flush()

    if not snapshots:
        return []

    t0 = snapshots[0][0]
    samples = []
    for ts, lines in snapshots:
        best = None
        for line in lines:
            cwnd_match = CWND.search(line)
            if not cwnd_match:
                continue
            acked_match = ACKED.search(line)
            acked = int(acked_match.group(1)) if acked_match else 0
            mss_match = MSS.search(line)
            if best is None or acked > best[0]:
                best = (
                    acked,
                    line,
                    int(cwnd_match.group(1)),
                    int(mss_match.group(1)) if mss_match else 0,
                )
        if best is None or best[0] == 0:
            continue
        acked, line, cwnd, mss = best
        rtt_match = RTT.search(line)
        cc_match = CC_NAME.search(line)
        bbr_match = BBR.search(line)
        samples.append(Sample(
            t=ts - t0,
            cwnd=cwnd,
            rtt_ms=float(rtt_match.group(1)) if rtt_match else float("nan"),
            bytes_acked=acked,
            mss=mss,
            cc=cc_match.group(1) if cc_match else "",
            pacing_gain=float(bbr_match.group(3)) if bbr_match else None,
        ))
    return samples


def steady_throughput_mbps(path, skip_s=5.0):
    """Mean per-interval sender throughput, skipping the first skip_s seconds.

    iperf3's --logfile appends a second document if the file already
    exists, so a rerun can leave two JSON values in one file. The last
    document is the run that finished last.
    """
    raw = open(path).read()
    decoder = json.JSONDecoder()
    index = 0
    documents = []
    while index < len(raw):
        while index < len(raw) and raw[index].isspace():
            index += 1
        if index >= len(raw):
            break
        document, index = decoder.raw_decode(raw, index)
        documents.append(document)
    intervals = documents[-1]["intervals"]
    rates = [
        interval["sum"]["bits_per_second"] / 1e6
        for interval in intervals
        if interval["sum"]["start"] >= skip_s
    ]
    if not rates:
        raise ValueError("no steady-state intervals in %s" % path)
    return sum(rates) / len(rates)


def retransmits(path):
    """Sender retransmission count from the last JSON document in a log."""
    raw = open(path).read()
    decoder = json.JSONDecoder()
    index = 0
    document = None
    while index < len(raw):
        while index < len(raw) and raw[index].isspace():
            index += 1
        if index >= len(raw):
            break
        document, index = decoder.raw_decode(raw, index)
    return document["end"]["sum_sent"].get("retransmits", 0)
