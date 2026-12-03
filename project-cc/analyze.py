#!/usr/bin/env python3
"""Build the E1 and E2 figures from the raw sampler and iperf3 logs.

Run from this directory:

    python3 analyze.py

RTT_min is the ping measurement from validation (every reply after ARP
was 20.1 ms), not the nominal 2 * 10 ms. C is the --bw value, 50 Mbps.
The --buf 1 trials are the E1 logs; E2 reuses them as its middle buffer.
"""

import statistics
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from cc_parse import parse_ss, retransmits, steady_throughput_mbps

ROOT = Path(__file__).resolve().parent
PLOT_DIR = ROOT / "plots"

# Measured with `snd0 ping -c 10 10.0.0.101` after the ARP reply.
RTT_MIN_MS = 20.1
CAPACITY_MBPS = 50.0
STEADY_S = 5.0
BUFFERS = (0.1, 1.0, 4.0)
ALGORITHMS = ("reno", "cubic", "bbr")
COLORS = {"reno": "#0072B2", "cubic": "#E69F00", "bbr": "#009E73"}

# Linux CUBIC constants. C_c is the scaling constant, not link capacity.
CUBIC_C = 0.4
CUBIC_BETA = 0.7


def trial_paths(buf, algorithm):
    """Five (sampler, iperf) paths for one buffer size and algorithm."""
    if buf == 1.0:
        folder = ROOT / "data" / "e1"
        prefix = "e1_b1"
    elif buf == 0.1:
        folder = ROOT / "data" / "e2"
        prefix = "e2_b0.1"
    else:
        folder = ROOT / "data" / "e2"
        prefix = "e2_b4"
    paths = []
    for trial in range(1, 6):
        stem = "%s_%s_t%d" % (prefix, algorithm, trial)
        paths.append((folder / (stem + "_ss.txt"), folder / (stem + ".json")))
    return paths


def mean_std(values):
    return statistics.mean(values), statistics.stdev(values)


def queueing_delay_ms(samples):
    """Steady-state samples of rtt - RTT_min, in milliseconds."""
    return [
        sample.rtt_ms - RTT_MIN_MS
        for sample in samples
        if sample.t >= STEADY_S and sample.rtt_ms == sample.rtt_ms
    ]


def percentile(values, fraction):
    ordered = sorted(values)
    index = min(len(ordered) - 1, max(0, int(round(fraction * (len(ordered) - 1)))))
    return ordered[index]


def loss_epochs(samples, drop_fraction):
    """Spans from a window drop to the next drop.

    A drop is a fall of at least drop_fraction from the peak since the
    previous drop. Slow start is not an epoch: the peak must already be
    past one BDP, and the drop must land after the 5 s warmup.
    """
    epochs = []
    peak = 0
    peak_t = None
    trough = None
    trough_t = None
    for sample in samples:
        if sample.cwnd >= peak:
            peak = sample.cwnd
            peak_t = sample.t
            continue
        if peak < 40 or peak_t is None:
            continue
        if sample.cwnd < (1.0 - drop_fraction) * peak:
            if trough is not None and trough_t >= STEADY_S:
                epochs.append({
                    "t0": trough_t,
                    "w0": trough,
                    "t1": peak_t,
                    "w_max": peak,
                })
            trough = sample.cwnd
            trough_t = sample.t
            peak = sample.cwnd
            peak_t = sample.t
    return epochs


def collect_e2():
    """Per-trial utilization, queueing delay, and retransmission counts."""
    summary = {}
    for buf in BUFFERS:
        summary[buf] = {}
        for algorithm in ALGORITHMS:
            utilizations = []
            mean_delays = []
            p95_delays = []
            retrans = []
            for ss_path, json_path in trial_paths(buf, algorithm):
                samples = parse_ss(ss_path)
                delays = queueing_delay_ms(samples)
                throughput = steady_throughput_mbps(json_path)
                utilizations.append(throughput / CAPACITY_MBPS)
                mean_delays.append(statistics.mean(delays))
                p95_delays.append(percentile(delays, 0.95))
                retrans.append(retransmits(json_path))
            summary[buf][algorithm] = {
                "utilization": mean_std(utilizations),
                "delay": mean_std(mean_delays),
                "delay_p95": mean_std(p95_delays),
                "retrans": mean_std(retrans),
                "utilization_trials": utilizations,
                "delay_trials": mean_delays,
            }
    return summary


def print_summary(summary):
    print("RTT_min = %.1f ms, C = %.0f Mbps" % (RTT_MIN_MS, CAPACITY_MBPS))
    print("%-6s %-6s %18s %22s %22s %16s" % (
        "buf", "algo", "U", "mean queue (ms)", "p95 queue (ms)", "retransmits"))
    for buf in BUFFERS:
        peak = buf * RTT_MIN_MS
        print("-- predicted full-queue delay %.2f ms" % peak)
        for algorithm in ALGORITHMS:
            row = summary[buf][algorithm]
            u_mean, u_std = row["utilization"]
            d_mean, d_std = row["delay"]
            p_mean, p_std = row["delay_p95"]
            r_mean, r_std = row["retrans"]
            print("%-6g %-6s %8.3f ± %-6.3f %8.2f ± %-8.2f %8.2f ± %-8.2f %7.0f ± %-6.0f" % (
                buf, algorithm, u_mean, u_std, d_mean, d_std, p_mean, p_std, r_mean, r_std))
            if algorithm == "bbr":
                print("       bbr per-trial mean delay (ms): %s" % ", ".join(
                    "%.2f" % value for value in row["delay_trials"]))


def plot_e1_cwnd():
    """cwnd(t) for trial 1 of each algorithm at B = 1 BDP."""
    fig, axes = plt.subplots(3, 1, figsize=(10, 8), sharex=True)
    for axis, algorithm in zip(axes, ALGORITHMS):
        ss_path, _ = trial_paths(1.0, algorithm)[0]
        samples = [s for s in parse_ss(ss_path) if s.t <= 60]
        axis.plot(
            [s.t for s in samples],
            [s.cwnd for s in samples],
            color=COLORS[algorithm],
            linewidth=0.8,
        )
        axis.set_ylabel("cwnd (packets)")
        axis.set_title(algorithm.upper() if algorithm != "bbr" else "BBR")
        axis.grid(True, alpha=0.3)
    axes[-1].set_xlabel("time (s)")
    fig.suptitle("E1: congestion window, B = 1 BDP, trial 1")
    fig.tight_layout()
    fig.savefig(PLOT_DIR / "e1_cwnd.png", dpi=150)
    plt.close(fig)


def plot_e1_models():
    """One Reno tooth and one CUBIC epoch against the textbook curve."""
    reno = [s for s in parse_ss(trial_paths(1.0, "reno")[0][0]) if s.t <= 60]
    cubic = [s for s in parse_ss(trial_paths(1.0, "cubic")[0][0]) if s.t <= 60]

    reno_epochs = loss_epochs(reno, drop_fraction=0.4)
    cubic_epochs = loss_epochs(cubic, drop_fraction=0.2)
    # A long tooth shows the shape; the first steady epoch is enough.
    reno_epoch = max(reno_epochs, key=lambda epoch: epoch["t1"] - epoch["t0"])
    cubic_epoch = max(cubic_epochs, key=lambda epoch: epoch["w_max"])

    fig, axes = plt.subplots(1, 2, figsize=(11, 4.2))

    reno_slice = [s for s in reno if reno_epoch["t0"] - 0.2 <= s.t <= reno_epoch["t1"] + 0.2]
    axes[0].plot([s.t for s in reno_slice], [s.cwnd for s in reno_slice],
                 color=COLORS["reno"], linewidth=1.2, label="measured")
    # +1 packet per RTT. RTT grows with the queue, so two model lines:
    # one that holds RTT at RTT_min, and one that uses the RTT measured
    # at each sample along the tooth.
    t0, w0 = reno_epoch["t0"], reno_epoch["w0"]
    model_t = [s.t for s in reno_slice if s.t >= t0]
    axes[0].plot(
        model_t,
        [w0 + (t - t0) / (RTT_MIN_MS / 1000.0) for t in model_t],
        color="black", linestyle="--", linewidth=1.0,
        label="model, +1 pkt per RTT_min",
    )
    rtts = [s.rtt_ms / 1000.0 for s in reno_slice if s.t >= t0 and s.rtt_ms == s.rtt_ms]
    mean_rtt = sum(rtts) / len(rtts)
    axes[0].plot(
        model_t,
        [w0 + (t - t0) / mean_rtt for t in model_t],
        color="black", linestyle=":", linewidth=1.2,
        label="model, +1 pkt per mean RTT",
    )
    axes[0].set_title("Reno, one loss epoch")
    axes[0].set_ylabel("cwnd (packets)")
    axes[0].legend(fontsize=8)

    cubic_slice = [s for s in cubic if cubic_epoch["t0"] - 0.3 <= s.t <= cubic_epoch["t1"] + 0.3]
    axes[1].plot([s.t for s in cubic_slice], [s.cwnd for s in cubic_slice],
                 color=COLORS["cubic"], linewidth=1.2, label="measured")
    w_max = cubic_epoch["w_max"]
    k = (w_max * (1.0 - CUBIC_BETA) / CUBIC_C) ** (1.0 / 3.0)
    t0 = cubic_epoch["t0"]
    model_t = [s.t for s in cubic_slice if s.t >= t0]
    axes[1].plot(
        model_t,
        [CUBIC_C * ((t - t0) - k) ** 3 + w_max for t in model_t],
        color="black", linestyle="--", linewidth=1.0,
        label="CUBIC, C=0.4, β=0.7",
    )
    axes[1].set_title("CUBIC, one loss epoch")
    axes[1].legend(fontsize=8)

    for axis in axes:
        axis.set_xlabel("time (s)")
        axis.grid(True, alpha=0.3)
    fig.tight_layout()
    fig.savefig(PLOT_DIR / "e1_model_overlay.png", dpi=150)
    plt.close(fig)
    return reno_epoch, cubic_epoch, mean_rtt, k, w_max


def plot_e1_bbr():
    """BBR cwnd and the ProbeBW pacing gain from the same trial."""
    samples = [s for s in parse_ss(trial_paths(1.0, "bbr")[0][0]) if s.t <= 60 and s.pacing_gain is not None]
    fig, axes = plt.subplots(2, 1, figsize=(10, 6))
    axes[0].plot([s.t for s in samples], [s.cwnd for s in samples],
                 color=COLORS["bbr"], linewidth=0.8)
    axes[0].set_ylabel("cwnd (packets)")
    axes[0].set_xlabel("time (s)")
    axes[0].set_title("BBR trial 1")
    # One ProbeBW cycle is 8 RTTs, about 0.25 s here. The full 60 s trace
    # aliases that into a solid band, so this panel is two seconds of it.
    gains = [s for s in samples if 20.0 <= s.t <= 22.0]
    axes[1].plot([s.t for s in gains], [s.pacing_gain for s in gains],
                 color=COLORS["bbr"], linewidth=1.0, marker=".", markersize=3)
    axes[1].set_ylabel("pacing gain")
    axes[1].set_xlabel("time (s)")
    axes[1].set_ylim(0.5, 1.5)
    axes[1].set_title("ProbeBW pacing gain, 20–22 s")
    for axis in axes:
        axis.grid(True, alpha=0.3)
    fig.tight_layout()
    fig.savefig(PLOT_DIR / "e1_bbr_gain.png", dpi=150)
    plt.close(fig)

    steady = [s for s in samples if s.t >= STEADY_S]
    dips = [s for s in steady if s.cwnd <= 8]
    print("BBR trial 1: samples=%d, cwnd<=8 after 5s: %d, gain min/max %.3f/%.3f" % (
        len(samples), len(dips),
        min(s.pacing_gain for s in steady),
        max(s.pacing_gain for s in steady),
    ))


def plot_e2(summary):
    """Utilization and queueing delay against buffer size, with error bars."""
    x = list(range(len(BUFFERS)))
    width = 0.24

    fig, axis = plt.subplots(figsize=(8, 4.5))
    for offset, algorithm in enumerate(ALGORITHMS):
        means = [summary[buf][algorithm]["utilization"][0] for buf in BUFFERS]
        stds = [summary[buf][algorithm]["utilization"][1] for buf in BUFFERS]
        positions = [i + (offset - 1) * width for i in x]
        axis.bar(positions, means, width=width, yerr=stds, capsize=3,
                 color=COLORS[algorithm], label=algorithm.upper() if algorithm != "bbr" else "BBR",
                 error_kw={"elinewidth": 1})
    axis.axhline(1.0, color="black", linestyle="--", linewidth=0.8, label="full link")
    axis.set_xticks(x)
    axis.set_xticklabels(["0.1 BDP", "1 BDP", "4 BDP"])
    axis.set_ylabel("utilization x / C")
    axis.set_xlabel("bottleneck buffer")
    axis.set_ylim(0, 1.15)
    axis.legend()
    axis.grid(True, axis="y", alpha=0.3)
    fig.tight_layout()
    fig.savefig(PLOT_DIR / "e2_utilization.png", dpi=150)
    plt.close(fig)

    fig, axis = plt.subplots(figsize=(8, 4.5))
    for offset, algorithm in enumerate(ALGORITHMS):
        means = [summary[buf][algorithm]["delay"][0] for buf in BUFFERS]
        stds = [summary[buf][algorithm]["delay"][1] for buf in BUFFERS]
        positions = [i + (offset - 1) * width for i in x]
        axis.bar(positions, means, width=width, yerr=stds, capsize=3,
                 color=COLORS[algorithm], label=algorithm.upper() if algorithm != "bbr" else "BBR",
                 error_kw={"elinewidth": 1})
    peaks = [buf * RTT_MIN_MS for buf in BUFFERS]
    axis.scatter(x, peaks, marker="D", color="black", zorder=3, label="predicted peak B/C")
    axis.set_xticks(x)
    axis.set_xticklabels(["0.1 BDP\n(peak 2.0 ms)", "1 BDP\n(peak 20.1 ms)", "4 BDP\n(peak 80.4 ms)"])
    axis.set_ylabel("mean queueing delay (ms)")
    axis.set_xlabel("bottleneck buffer")
    axis.legend()
    axis.grid(True, axis="y", alpha=0.3)
    fig.tight_layout()
    fig.savefig(PLOT_DIR / "e2_queue_delay.png", dpi=150)
    plt.close(fig)


def plot_e2_timeseries():
    """Queueing delay of trial 1 at each buffer. One panel per buffer."""
    fig, axes = plt.subplots(3, 1, figsize=(10, 8), sharex=True)
    for axis, buf in zip(axes, BUFFERS):
        for algorithm in ALGORITHMS:
            samples = parse_ss(trial_paths(buf, algorithm)[0][0])
            times = []
            delays = []
            for sample in samples:
                if sample.t < STEADY_S or sample.t > 30 or sample.rtt_ms != sample.rtt_ms:
                    continue
                times.append(sample.t)
                delays.append(sample.rtt_ms - RTT_MIN_MS)
            axis.plot(times, delays, color=COLORS[algorithm], linewidth=0.8,
                      label=algorithm.upper() if algorithm != "bbr" else "BBR")
        peak = buf * RTT_MIN_MS
        axis.axhline(peak, color="black", linestyle="--", linewidth=0.8,
                     label="predicted peak")
        # A queue cannot be deeper than B. A sample far above B/C is a
        # late VM timer, not packets waiting in an 83-packet buffer.
        axis.set_ylim(-0.5, max(3.0, peak * 1.15))
        axis.set_ylabel("queueing delay (ms)")
        axis.set_title("B = %g BDP" % buf)
        axis.grid(True, alpha=0.3)
        axis.legend(loc="upper right", fontsize=8, ncol=4)
    axes[-1].set_xlabel("time (s)")
    fig.suptitle("E2: queueing delay, trial 1, steady state through 30 s")
    fig.tight_layout()
    fig.savefig(PLOT_DIR / "e2_queue_timeseries.png", dpi=150)
    plt.close(fig)


def main():
    PLOT_DIR.mkdir(exist_ok=True)
    summary = collect_e2()
    print_summary(summary)
    plot_e1_cwnd()
    reno_epoch, cubic_epoch, mean_rtt, k, w_max = plot_e1_models()
    print("Reno epoch t=%.2f..%.2f s, cwnd %d -> %d, mean RTT %.2f ms" % (
        reno_epoch["t0"], reno_epoch["t1"], reno_epoch["w0"], reno_epoch["w_max"], mean_rtt * 1000))
    print("CUBIC epoch t=%.2f..%.2f s, W_max=%d, K=%.3f s, 0.7*W_max=%.1f, trough=%d" % (
        cubic_epoch["t0"], cubic_epoch["t1"], w_max, k, 0.7 * w_max, cubic_epoch["w0"]))
    plot_e1_bbr()
    plot_e2(summary)
    plot_e2_timeseries()
    print("wrote plots to %s" % PLOT_DIR)


if __name__ == "__main__":
    main()
