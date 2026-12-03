# TCP congestion control: Reno, CUBIC, and BBR

## Environment

Multipass VM `cc` on an Apple Silicon Mac: 2 CPUs, 4 GB RAM, 10 GB disk. Ubuntu 26.04.1 LTS, kernel 7.0.0-43-generic, aarch64. `reno cubic bbr` were available. Mininet, Open vSwitch, iperf3, ethtool, Python 3.14. A second shell ran one `chrt -i 0` busy loop per CPU so the VM timers did not fire late. Load stayed near 2, which is those loops.

Bottleneck 50 Mbps, sender delay 10 ms each way. After the first ping, every reply was 20.1 ms, so RTT_min = 20.1 ms and the pipe holds 50e6 × 0.0201 / 8 / 1500 ≈ 84 packets. `dumbbell.py` uses 20 ms and sets `--buf 1` to 83 packets.

## Running the experiments

From the VM directory that contains `dumbbell.py`:

```bash
sudo python3 dumbbell.py --bw 50 --delay 10ms --buf 1
```

Quit and relaunch to change the buffer: `--buf 0.1` (8 packets), `--buf 1` (83), `--buf 4` (333). `sh tc qdisc show dev s1-eth1` should show that `limit`.

Each trial is the sampler, then iperf3. Start the sampler first. Reno, E1, trial 1:

```text
snd0 timeout 65 sh -c 'while :; do date +%s.%N; ss -tin dst 10.0.0.101:5201; sleep 0.01; done' > e1_b1_reno_t1_ss.txt &
snd0 iperf3 -c 10.0.0.101 -C reno -t 60 -i 0.5 -J --logfile e1_b1_reno_t1.json
```

Wait for the prompt, then about 5 seconds. Repeat `t2`–`t5`, then the same five trials with `-C cubic` and `-C bbr`.

- E1 (and E2 at 1 BDP): `e1_b1_<algo>_t<n>_ss.txt` and `.json`
- E2, 0.1 BDP: `e2_b0.1_<algo>_t<n>_ss.txt` and `.json`
- E2, 4 BDP: `e2_b4_<algo>_t<n>_ss.txt` and `.json`

Delete an old `.json` before a rerun; iperf3 appends to it. Copy the VM logs into `data/e1` and `data/e2`.

Rebuild the plots from `project-cc`:

```bash
python3 -m pip install --user matplotlib
python3 analyze.py
```

`analyze.py` writes `plots/e1_cwnd.png`, `plots/e1_model_overlay.png`, `plots/e1_bbr_gain.png`, `plots/e2_utilization.png`, `plots/e2_queue_delay.png`, and `plots/e2_queue_timeseries.png`. Error bars are the standard deviation of the five trials. Throughput skips iperf intervals that start before 5 s. Utilization divides that by 50 Mbps. Queueing delay is `rtt` from `ss` minus 20.1 ms. `cc_parse.py` keeps the socket with the larger `bytes_acked`.

## E1. Single flow, cwnd(t)

Trial 1, buffer = 1 BDP. Losses fall at different times in each trial, so these are single traces.

![cwnd over time](plots/e1_cwnd.png)

Reno slow-starts to about 320 packets, then sawtooths between about 80 and 166. The first peak is about twice the later ones because slow start doubles every round trip and the loss comes back one round trip after the buffer is already full. Later peaks sit at BDP + B ≈ 83 + 83 = 166 packets.

![Reno and CUBIC against the model](plots/e1_model_overlay.png)

From 31.69 s to 34.29 s Reno goes from 79 to 166 packets in 2.60 s. Half of 166 is 83, so the cut is AIMD. The dashed line adds one packet every 20.1 ms and would finish near 208. The dotted line uses this tooth's average RTT, 30.3 ms, and finishes at 165, on the measured peak. The dashed line assumes the round trip stays at RTT_min. Once the window passes the BDP, the extra packets sit in the buffer and each round trip gets longer.

CUBIC peaks near 166 and drops to 112. With β = 0.7 the drop should be 0.7 × 166 = 116. K = ∛(W_max × 0.3 / 0.4) = 4.99 s, and the overlay is W(t) = 0.4(t − K)³ + W_max. The shape matches, but the formula sits above the samples. Linux does not set cwnd equal to W(t); each round trip it only moves part of the way there.

![BBR cwnd and pacing gain](plots/e1_bbr_gain.png)

BBR holds cwnd near 190 packets, about 2× BDP. That is the cwnd_gain = 2 cap. The pacer sets the rate. About every 10 s the window falls to a few packets (41 samples after 5 s have cwnd ≤ 8). Those are ProbeRTT. From 20 s to 22 s the pacing gain repeats 1.25, 0.75, then 1.0, which is ProbeBW, and the gain stays inside 0.75 and 1.25 for the whole run. A full minute of gain looks like a solid band because each step lasts about one round trip, about the same spacing as the samples.

## E2. Vary B / BDP

Five trials at 0.1, 1, and 4 × BDP. The 1 BDP logs are the E1 files. A full buffer should add buf × 20.1 ms: 2.0, 20.1, and 80.4 ms. That is the peak. The average is lower because the queue drains after each loss.

Utilization, mean ± standard deviation:

| Buffer | Reno | CUBIC | BBR |
|---|---|---|---|
| 0.1 BDP | 0.717 ± 0.010 | 0.771 ± 0.018 | 0.927 ± 0.001 |
| 1 BDP | 0.938 ± 0.027 | 0.938 ± 0.005 | 0.930 ± 0.009 |
| 4 BDP | 0.955 ± 0.001 | 0.955 ± 0.001 | 0.938 ± 0.003 |

![Utilization versus buffer size](plots/e2_utilization.png)

Mean queueing delay in ms. The 95th percentile is in parentheses:

| Buffer | Reno | CUBIC | BBR |
|---|---|---|---|
| 0.1 BDP | 0.37 ± 0.01 (1.12) | 0.35 ± 0.01 (1.05) | 0.53 ± 0.01 (1.81) |
| 1 BDP | 10.60 ± 0.27 (19.1) | 13.19 ± 0.56 (19.1) | 5.52 ± 2.55 (10.2) |
| 4 BDP | 56.84 ± 0.14 (78.1) | 65.28 ± 1.87 (79.1) | 3.96 ± 0.15 (7.6) |

![Average queueing delay. Diamonds are a full buffer.](plots/e2_queue_delay.png)

![Queueing delay from 5 to 30 s, trial 1](plots/e2_queue_timeseries.png)

At 0.1 BDP the window at a loss is about 1.1 BDP. Reno cuts to 0.55 BDP and CUBIC to 0.77 BDP, both under one BDP, so the link is idle for part of the cycle. CUBIC is busier (0.77 vs 0.72) because β = 0.7 gives back less window than a half. Mean delay stays near 0.4 ms, well under the 2.0 ms peak, because 8 packets drain in about 2 ms and `ss` reports a smoothed RTT. The 95th percentile is what moves toward 2.0 ms.

At 1 BDP, half of (BDP + B) is one BDP, so Reno's cut no longer empties the pipe and utilization rises to 0.938. At 4 BDP, Reno and CUBIC both sit at 0.955. A 30 s CUBIC transfer in the setup check got 47.6 Mbps at the receiver. MSS is 1448 bytes in a 1514 byte frame, and 50 × 1448/1514 = 47.8 Mbps, so 0.955 is that header limit (0.956), not unused link.

The 95th percentile of delay is a full buffer: 19 ms at 1 BDP and 78–79 ms at 4 BDP, against 20.1 and 80.4. The mean is the middle of the queue left after the cut. Reno at 1 BDP drains from full to about empty. A swing from 0 to 20.1 ms averages 10.1 ms; measured 10.60. CUBIC leaves 0.7(BDP + B) − BDP = 0.4 B queued, and the middle of 0.4 B to B is 14.1 ms; measured 13.19. At 4 BDP the same midpoint is 55.3 ms for Reno (measured 56.84) and 65.3 ms for CUBIC (measured 65.28). CUBIC's higher average is the smaller cut. On the 4 BDP time plot Reno falls to about 30 ms and CUBIC only to about 50 ms.

BBR's delay does not grow with the buffer. At 4 BDP the mean is 4.0 ms and there are 0 retransmissions. The 1.25 pacing phase adds about 0.25 BDP of queue for one round trip, and 0.25 × 20.1 ms = 5.0 ms. That accounts for the 4 ms average and the peaks near 8 ms. Utilization stays near 0.93 at every buffer, about 2% under the header limit, because ProbeRTT cuts inflight for about 200 ms every 10 s: 0.956 × 0.98 = 0.937.

At 0.1 BDP that extra quarter of a BDP is about 21 packets and the buffer holds 8. BBR does not halve its rate on the drops, so the trials retransmit 9163 ± 69 packets and still reach U = 0.927. The queue cannot be deeper than 2 ms; the 95th percentile is 1.81.

At 1 BDP the five BBR delay means split: 8.5 and 8.1 ms, then 3.6, 3.7, and 3.7 ms. That split is the ±2.55 ms bar. Trial 1, the line in the time plot, climbs to 20 ms between ProbeRTT dips, so the 2× BDP window cap filled the 83-packet buffer. The other three trials, and every 4 BDP trial, stay near the 5 ms probe. One CUBIC sample in that trial reported a delay of hundreds of milliseconds. The buffer only holds 20 ms of data, so that sample is a late VM timer. The plot's y-axis stops at 1.15 times the predicted peak.
