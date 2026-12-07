#!/usr/bin/env python3
"""Summarize E5 random-loss trials and E6 short-flow trials.

Expected raw files are in data/e5 and data/e6. Run from this folder with:

    python3 analyze_e5_e6.py

E5 uses per-trial steady-state iperf intervals and the sampled mean RTT/MSS.
E6 uses iperf3's transfer duration for each fixed-size transfer. No results
are generated until the corresponding raw data files have been collected.
"""

import csv
import json
import math
import statistics
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from cc_parse import parse_ss, steady_throughput_mbps

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
PLOTS = ROOT / "plots"
ALGORITHMS = ("reno", "cubic", "bbr")
LOSS_PCT = (0.01, 0.1, 0.5, 1.0, 2.0)
TRANSFER_SIZES = (("64k", 64 * 1024), ("1m", 1024**2), ("10m", 10 * 1024**2))
TRIALS = range(1, 6)
CAPACITY_MBPS = 50.0
STEADY_S = 5.0


def mean_sd(values):
    if len(values) < 2:
        raise ValueError("need at least two trials to calculate standard deviation")
    return statistics.mean(values), statistics.stdev(values)


def read_last_json(path):
    """Read the final JSON document, tolerating iperf3 append-on-rerun logs."""
    raw = path.read_text()
    decoder = json.JSONDecoder()
    index = 0
    last = None
    while index < len(raw):
        while index < len(raw) and raw[index].isspace():
            index += 1
        if index == len(raw):
            break
        last, index = decoder.raw_decode(raw, index)
    if last is None:
        raise ValueError("no JSON document in %s" % path)
    return last


def e5_paths(loss_pct, algorithm, trial):
    loss_tag = str(loss_pct).rstrip("0").rstrip(".")
    stem = "e5_l%s_%s_t%d" % (loss_tag, algorithm, trial)
    folder = DATA / "e5"
    return folder / (stem + "_ss.txt"), folder / (stem + ".json")


def e6_json_path(size_tag, algorithm, trial):
    return DATA / "e6" / ("e6_n%s_%s_t%d.json" % (size_tag, algorithm, trial))


def collect_e5():
    """Return each trial's throughput, RTT, MSS, and Mathis prediction."""
    rows = []
    for loss_pct in LOSS_PCT:
        p = loss_pct / 100.0
        for algorithm in ALGORITHMS:
            for trial in TRIALS:
                ss_path, json_path = e5_paths(loss_pct, algorithm, trial)
                samples = [s for s in parse_ss(ss_path) if s.t >= STEADY_S]
                samples = [s for s in samples if math.isfinite(s.rtt_ms) and s.rtt_ms > 0]
                if not samples:
                    raise ValueError("no steady RTT samples in %s" % ss_path)
                mss_values = [s.mss for s in samples if s.mss > 0]
                if not mss_values:
                    raise ValueError("no mss field parsed from %s" % ss_path)
                rtt_s = statistics.mean(s.rtt_ms for s in samples) / 1000.0
                mss_bytes = statistics.median(mss_values)
                throughput = steady_throughput_mbps(json_path, skip_s=STEADY_S)
                mathis = min(CAPACITY_MBPS, (mss_bytes / rtt_s) * math.sqrt(3.0 / (2.0 * p)) * 8 / 1e6)
                rows.append({
                    "loss_pct": loss_pct,
                    "p": p,
                    "algorithm": algorithm,
                    "trial": trial,
                    "throughput_mbps": throughput,
                    "rtt_ms": rtt_s * 1000.0,
                    "mss_bytes": mss_bytes,
                    "mathis_mbps": mathis if algorithm == "reno" else "",
                })
    return rows


def summarize_e5(rows):
    summaries = []
    for loss_pct in LOSS_PCT:
        for algorithm in ALGORITHMS:
            selected = [r for r in rows if r["loss_pct"] == loss_pct and r["algorithm"] == algorithm]
            t_mean, t_sd = mean_sd([r["throughput_mbps"] for r in selected])
            r_mean, r_sd = mean_sd([r["rtt_ms"] for r in selected])
            item = {
                "loss_pct": loss_pct,
                "p": loss_pct / 100.0,
                "algorithm": algorithm,
                "throughput_mean_mbps": t_mean,
                "throughput_sd_mbps": t_sd,
                "rtt_mean_ms": r_mean,
                "rtt_sd_ms": r_sd,
                "mathis_mean_mbps": "",
                "mathis_sd_mbps": "",
            }
            if algorithm == "reno":
                m_mean, m_sd = mean_sd([r["mathis_mbps"] for r in selected])
                item["mathis_mean_mbps"] = m_mean
                item["mathis_sd_mbps"] = m_sd
            summaries.append(item)
    return summaries


def plot_e5(summaries):
    fig, ax = plt.subplots(figsize=(8.5, 5.2))
    for algorithm in ALGORITHMS:
        data = [s for s in summaries if s["algorithm"] == algorithm]
        ax.errorbar(
            [s["p"] for s in data],
            [s["throughput_mean_mbps"] for s in data],
            yerr=[s["throughput_sd_mbps"] for s in data],
            marker="o", capsize=3, label=algorithm.upper(),
        )
    reno = [s for s in summaries if s["algorithm"] == "reno"]
    ax.errorbar(
        [s["p"] for s in reno],
        [s["mathis_mean_mbps"] for s in reno],
        yerr=[s["mathis_sd_mbps"] for s in reno],
        marker="s", linestyle="--", capsize=3, color="black", label="Mathis (Reno)",
    )
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlabel("random packet loss probability, p")
    ax.set_ylabel("steady-state throughput (Mbps)")
    ax.set_title("E5: throughput under random non-congestion loss")
    ax.grid(True, which="both", alpha=0.25)
    ax.legend()
    fig.tight_layout()
    fig.savefig(PLOTS / "e5_loss_throughput.png", dpi=160)
    plt.close(fig)


def collect_e6():
    rows = []
    for size_tag, requested_bytes in TRANSFER_SIZES:
        for algorithm in ALGORITHMS:
            for trial in TRIALS:
                path = e6_json_path(size_tag, algorithm, trial)
                result = read_last_json(path)
                end = result.get("end", {})
                sent = end.get("sum_sent", {})
                received = end.get("sum_received", {})
                # iperf3 ends a -n test on its report tick, and this iperf3
                # rejects a tick under 0.1s. seconds is that tick.
                duration = sent.get("seconds") or received.get("seconds")
                if duration is None or duration <= 0:
                    raise ValueError("missing transfer duration in %s" % path)
                actual_bytes = sent.get("bytes") or received.get("bytes") or requested_bytes
                rows.append({
                    "size_tag": size_tag,
                    "requested_bytes": requested_bytes,
                    "algorithm": algorithm,
                    "trial": trial,
                    "completion_s": duration,
                    "actual_bytes": actual_bytes,
                })
    return rows


def summarize_e6(rows):
    summaries = []
    for size_tag, requested_bytes in TRANSFER_SIZES:
        for algorithm in ALGORITHMS:
            selected = [r for r in rows if r["size_tag"] == size_tag and r["algorithm"] == algorithm]
            mean, sd = mean_sd([r["completion_s"] for r in selected])
            summaries.append({
                "size_tag": size_tag,
                "requested_bytes": requested_bytes,
                "algorithm": algorithm,
                "completion_mean_s": mean,
                "completion_sd_s": sd,
            })
    return summaries


def plot_e6(summaries):
    fig, ax = plt.subplots(figsize=(8.5, 5.2))
    for algorithm in ALGORITHMS:
        data = [s for s in summaries if s["algorithm"] == algorithm]
        ax.errorbar(
            [s["requested_bytes"] for s in data],
            [s["completion_mean_s"] for s in data],
            yerr=[s["completion_sd_s"] for s in data],
            marker="o", capsize=3, label=algorithm.upper(),
        )
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlabel("transfer size (bytes)")
    ax.set_ylabel("completion time (s)")
    ax.set_title("E6: short-flow completion time by TCP algorithm")
    ax.grid(True, which="both", alpha=0.25)
    ax.legend()
    fig.tight_layout()
    fig.savefig(PLOTS / "e6_completion_time.png", dpi=160)
    plt.close(fig)


def write_csv(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def main():
    PLOTS.mkdir(parents=True, exist_ok=True)
    e5_trials = collect_e5()
    e5_summary = summarize_e5(e5_trials)
    write_csv(DATA / "e5_summary.csv", e5_summary)
    plot_e5(e5_summary)
    e6_trials = collect_e6()
    e6_summary = summarize_e6(e6_trials)
    write_csv(DATA / "e6_summary.csv", e6_summary)
    plot_e6(e6_summary)
    print("Wrote data/e5_summary.csv, data/e6_summary.csv")
    print("Wrote plots/e5_loss_throughput.png and plots/e6_completion_time.png")
    for row in e5_summary:
        print("E5 p=%-7g %-5s %6.2f ± %.2f Mbps  RTT %6.2f ± %.2f ms%s" % (
            row["p"], row["algorithm"], row["throughput_mean_mbps"],
            row["throughput_sd_mbps"], row["rtt_mean_ms"], row["rtt_sd_ms"],
            ("  Mathis %.2f ± %.2f Mbps" % (row["mathis_mean_mbps"], row["mathis_sd_mbps"]))
            if row["algorithm"] == "reno" else ""))
    for row in e6_summary:
        print("E6 %-4s %-5s %7.4f ± %.4f s" % (
            row["size_tag"], row["algorithm"], row["completion_mean_s"], row["completion_sd_s"]))


if __name__ == "__main__":
    main()
