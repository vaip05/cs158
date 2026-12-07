# TCP congestion control: Reno, CUBIC, and BBR

## Environment

Mininet only runs on Linux, so these experiments ran in a VM named `cc` (Multipass, 2 CPUs, 4 GB, Ubuntu 26.04, kernel 7.0). The Mac is Apple Silicon. Reno, CUBIC, and BBR were all available.

On this Mac a VM CPU that goes idle wakes up late, and the fake delays are then off by tens of milliseconds. A second terminal ran one low-priority busy loop on each CPU for the whole session so both CPUs stayed awake. The load near 2 is those two loops.

The bottleneck was 50 Mbps. Each direction of the sender's link added 10 ms, so an empty round trip should be 20 ms. Ping, after the first reply, was 20.1 ms every time. That is RTT_min. At 50 Mbps and 20.1 ms the path holds about 84 packets. The script rounds to 20 ms and sets a 1× buffer to 83 packets.

## Running the experiments

From the folder that contains `dumbbell.py`:

```bash
sudo python3 dumbbell.py --bw 50 --delay 10ms --buf 1
```

Exit and start again to change the buffer. `--buf 0.1` is 8 packets, `--buf 1` is 83, and `--buf 4` is 333. `sh tc qdisc show dev s1-eth1` should show that number as `limit`.

One trial is two commands. Start the window recorder first. Every trial is written out in `scripts/run_e1.py` and `scripts/run_e2.py`. The 1× buffer in Experiment 2 is the Experiment 1 files. Reno, Experiment 1, trial 1:

```text
snd0 timeout 65 sh -c 'while :; do date +%s.%N; ss -tin dst 10.0.0.101:5201; sleep 0.01; done' > e1_b1_reno_t1_ss.txt &
snd0 iperf3 -c 10.0.0.101 -C reno -t 60 -i 0.5 -J --logfile e1_b1_reno_t1.json
```

The first line records cwnd about every 10 ms for 65 s. The second sends for 60 s. Wait for the prompt, then about 5 s more. Repeat for trials 2–5, then CUBIC, then BBR.

File names:

- Experiment 1, and Experiment 2 at 1×: `e1_b1_<algo>_t<n>_ss.txt` and `.json`
- Experiment 2, 0.1×: `e2_b0.1_<algo>_t<n>_ss.txt` and `.json`
- Experiment 2, 4×: `e2_b4_<algo>_t<n>_ss.txt` and `.json`

Delete an old `.json` before repeating a trial. iperf3 appends to a logfile that already exists. Copy the logs into `data/e1` and `data/e2`.

Rebuild the plots from `project-cc`:

```bash
python3 -m pip install --user matplotlib
python3 analyze.py
```

Error bars are the standard deviation of the five trials. Throughput is the average of the iperf3 intervals that start at 5 s or later. Utilization is that throughput divided by 50 Mbps. Queueing delay is the `rtt` from `ss` minus 20.1 ms. Each `ss` sample lists two connections; `cc_parse.py` keeps the one with the larger `bytes_acked`.

## Hypotheses

### Experiment 1

One flow, buffer equal to one bandwidth-delay product (one BDP, 83 packets). The window that just fills the path and the buffer is about 83 + 83 = 166 packets.

Reno should sawtooth between about 83 and 166 packets: add one packet per round trip, then cut in half after a loss. The empty-path RTT (20.1 ms) should be too fast a climb. Once the window passes one BDP, packets wait in the buffer, the round trip grows, and the tooth should follow that longer RTT. The first peak should overshoot 166, because during slow start the window keeps doubling for about one round trip after the buffer fills.

CUBIC should peak near the same 166 packets, then multiply by β = 0.7 and land near 116. The shape should follow W(t) = 0.4(t − K)³ + W_max, but sit a little below that curve. Linux does not jump to W(t). Each round trip it only moves part of the way there.

BBR's window should stay near twice the BDP. The window is a cap. A pacer sets the rate, cycling the pacing gain through 1.25, 0.75, and 1.0 (ProbeBW). About every 10 s the window should fall to a few packets and come back (ProbeRTT).

### Experiment 2

Same flow, buffer at 0.1, 1, and 4 times the BDP. A full buffer should add 2.0 ms, 20.1 ms, and 80.4 ms. Those are peaks. The average should be lower, because each loss drains part of the queue.

Reno and CUBIC should leave the link idle at 0.1 BDP. A loss there happens near 1.1 BDP. Reno cuts that in half, to 0.55 BDP, and CUBIC multiplies by 0.7, to 0.77 BDP. Both are below one BDP, so the link sits idle until the window grows back. CUBIC should be the busier of the two, because it gives up less of the window. Average delay should stay well under the 2.0 ms peak. The queue is only eight packets deep, and `ss` reports a smoothed round trip.

At 1× and 4×, half of (BDP + buffer) is at least one BDP, so Reno's cut should no longer leave the link idle. Utilization for both should rise to the header limit. Each packet carries 1448 bytes of payload in a 1514 byte frame, and 50 × 1448/1514 = 47.8 Mbps, which is 0.956 of the link. The 95th percentile of delay should sit on the full-buffer line. The average should sit near the middle of whatever queue the cut leaves behind: about 10 ms for Reno and 14 ms for CUBIC at 1×, and about 55 ms and 65 ms at 4×. CUBIC's average should be higher because a 0.7 cut empties less of the buffer.

BBR's delay should stay near 5 ms at every buffer size. Its 1.25 phase puts about a quarter of a BDP of extra data in flight for one round trip, and 0.25 × 20.1 ms = 5.0 ms. It should not use a larger buffer. Utilization should stay near 0.94, a little under the header limit, because ProbeRTT slows the flow for about 200 ms every 10 s (0.956 × 0.98 = 0.937). At 0.1× the buffer holds 8 packets and the probe wants about 21, so BBR should retransmit a lot there. The queue still cannot be deeper than about 2 ms.

## E1. Single flow, cwnd(t)

These plots are trial 1 at B = 1 BDP. The five trials lose packets at different times, so averaging them would blur the shape.

![cwnd over time](plots/e1_cwnd.png)

Reno climbs to about 320 packets on the first rise, then sawtooths between about 80 and 166. The first peak is the slow-start overshoot. After that, the top of each tooth is the BDP plus the buffer, 166 packets.

![Reno and CUBIC against the model](plots/e1_model_overlay.png)

From 31.69 s to 34.29 s, Reno goes from 79 packets to 166 in 2.60 s. Half of 166 is 83, and the trough is 79, so this is the normal cut in half. Adding one packet every 20.1 ms would finish near 208. Adding one packet every 30.3 ms, the average RTT during this tooth, finishes at 165, on the measured peak.

CUBIC peaks near 166 and drops to 112. The 0.7 cut predicts 116. With K = 4.99 s the cubic has the right shape and the right peak, and it sits above the measured window for most of the tooth. The real window lags the formula.

![BBR cwnd and pacing gain](plots/e1_bbr_gain.png)

BBR holds its window near 190 packets, about twice the BDP. After the 5 s warmup, 41 samples have a window of 8 packets or fewer. Those are ProbeRTT. From 20 s to 22 s the pacing gain repeats 1.25, 0.75, 1.0, and for the whole steady run it stays between 0.75 and 1.25. A plot of the full minute looks like a solid band, because each step lasts about one round trip, which is about how far apart the samples are.

## E2. Vary B / BDP

Five trials of each algorithm at 0.1, 1, and 4 BDP. The 1× logs are the Experiment 1 files. Numbers are mean ± standard deviation of the five trials. The number in parentheses is the 95th percentile.

Utilization, the fraction of the 50 Mbps link that was used:

| Buffer | Reno | CUBIC | BBR |
|---|---|---|---|
| 0.1 BDP | 0.717 ± 0.010 | 0.771 ± 0.018 | 0.927 ± 0.001 |
| 1 BDP | 0.938 ± 0.027 | 0.938 ± 0.005 | 0.930 ± 0.009 |
| 4 BDP | 0.955 ± 0.001 | 0.955 ± 0.001 | 0.938 ± 0.003 |

![Utilization versus buffer size](plots/e2_utilization.png)

Mean queueing delay in milliseconds:

| Buffer | Reno | CUBIC | BBR |
|---|---|---|---|
| 0.1 BDP | 0.37 ± 0.01 (1.12) | 0.35 ± 0.01 (1.05) | 0.53 ± 0.01 (1.81) |
| 1 BDP | 10.60 ± 0.27 (19.1) | 13.19 ± 0.56 (19.1) | 5.52 ± 2.55 (10.2) |
| 4 BDP | 56.84 ± 0.14 (78.1) | 65.28 ± 1.87 (79.1) | 3.96 ± 0.15 (7.6) |

![Average queueing delay. Diamonds are a full buffer.](plots/e2_queue_delay.png)

![Queueing delay from 5 to 30 seconds, trial 1](plots/e2_queue_timeseries.png)

At 0.1 BDP, Reno uses 0.72 of the link and CUBIC uses 0.77. Both averages sit near 0.4 ms, and the 95th percentiles move toward the 2.0 ms peak.

At 1×, Reno's utilization rises to 0.938. At 4×, Reno and CUBIC both reach 0.955 ± 0.001, which matches the header limit of 0.956. A setup check got 47.6 Mbps at the receiver against a 47.8 Mbps payload ceiling. The link is full. The missing 4.5% is packet headers.

The 95th percentile is a full buffer: about 19 ms at 1× and 78–79 ms at 4×, against peaks of 20.1 ms and 80.4 ms. The averages match the midpoint of the queue left after the cut. At 1× that midpoint is 10.1 ms for Reno (measured 10.60) and 14.1 ms for CUBIC (measured 13.19). At 4× it is 55.3 ms for Reno (measured 56.84) and 65.3 ms for CUBIC (measured 65.28). On the 4× time plot, Reno falls to about 30 ms after a loss and CUBIC only falls to about 50 ms. Both climb back to the dashed line.

BBR's delay does not grow with the buffer. At 4× the average is 4.0 ms, with peaks near 8 ms and 0 retransmissions. Utilization stays near 0.93 at every buffer size. At 0.1× the five trials retransmit 9163 ± 69 packets and still reach 0.927. The 95th percentile there is 1.81 ms.

At 1×, BBR's five average delays split into two groups: 8.5 ms and 8.1 ms, then 3.6, 3.7, and 3.7 ms. That split is the ±2.55 ms error bar. Trial 1, the line in the time plot, climbs to 20 ms between ProbeRTT dips, so on that run the 2× window cap filled the 83-packet buffer. The other three trials, and all five at 4×, stay near the 5 ms probe. One CUBIC sample in the plotted trial reported a delay of hundreds of milliseconds. An 83-packet buffer can only hold 20 ms of data, so that sample is a late VM timer. The plot stops at 1.15 times the predicted peak so that one sample does not squash the trace.
