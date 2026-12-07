# TCP congestion control: Reno, CUBIC, and BBR

## Environment

Mininet only runs on Linux, so these experiments ran in a virtual machine, not on the Mac itself. The VM is named `cc` and was made with Multipass. It has 2 CPUs, 4 GB of memory, and a 10 GB disk. Inside the VM the system is Ubuntu 26.04.1 LTS with kernel 7.0.0-43-generic. The Mac is Apple Silicon (aarch64). Reno, CUBIC, and BBR were all available as TCP congestion control. The VM also had Mininet, Open vSwitch, iperf3, ethtool, and Python 3.14.

On this Mac, if a VM CPU goes idle it wakes up late. The fake delays and BBR's send timing are then late by tens of milliseconds. A second terminal stayed open the whole time, running one low-priority busy loop on each CPU so both CPUs stayed awake. The machine load stayed near 2. That is those two loops, not a CPU that was too busy to run the experiment.

The slow link was 50 Mbps. Each direction of the sender's link added 10 ms of delay, so a round trip with an empty queue should be 20 ms. Ping, after the first reply, was 20.1 ms every time. That measured value is RTT_min, the round trip with no queue. At 50 Mbps and 20.1 ms the path holds about 84 packets (50e6 × 0.0201 / 8 / 1500). The script uses the round 20 ms figure and sets a 1× buffer to 83 packets.

## Running the experiments

In the VM, from the folder that contains `dumbbell.py`:

```bash
sudo python3 dumbbell.py --bw 50 --delay 10ms --buf 1
```

To use a different buffer, exit and start the script again. `--buf 0.1` is 8 packets, `--buf 1` is 83, and `--buf 4` is 333. At the Mininet prompt, `sh tc qdisc show dev s1-eth1` should show that same number as `limit`.

One trial is two commands. Start the window recorder first, or the slow-start part of the trace is missing. This is Reno, Experiment 1, trial 1:

```text
snd0 timeout 65 sh -c 'while :; do date +%s.%N; ss -tin dst 10.0.0.101:5201; sleep 0.01; done' > e1_b1_reno_t1_ss.txt &
snd0 iperf3 -c 10.0.0.101 -C reno -t 60 -i 0.5 -J --logfile e1_b1_reno_t1.json
```

The first line records the congestion window (cwnd, how many packets may be in flight) about every 10 ms for 65 seconds. The second line sends for 60 seconds. Wait until the prompt comes back, then wait about 5 more seconds. Do the same for trials `t2` through `t5`, then five trials with `-C cubic`, then five with `-C bbr`.

File names:

- Experiment 1, and Experiment 2 at a 1× buffer: `e1_b1_<algo>_t<n>_ss.txt` and `.json`
- Experiment 2, 0.1× buffer: `e2_b0.1_<algo>_t<n>_ss.txt` and `.json`
- Experiment 2, 4× buffer: `e2_b4_<algo>_t<n>_ss.txt` and `.json`

If you repeat a trial, delete the old `.json` first. iperf3 adds the new run onto the end of that file instead of replacing it. The logs are written in the VM. Copy them into `data/e1` and `data/e2`.

Rebuild every plot from the `project-cc` folder:

```bash
python3 -m pip install --user matplotlib
python3 analyze.py
```

That writes `plots/e1_cwnd.png`, `plots/e1_model_overlay.png`, `plots/e1_bbr_gain.png`, `plots/e2_utilization.png`, `plots/e2_queue_delay.png`, and `plots/e2_queue_timeseries.png`. Error bars are the standard deviation of the five trials. Throughput is the average of the iperf3 intervals that start at 5 seconds or later, so slow start is left out. Utilization is that throughput divided by 50 Mbps, so 1.0 would mean the link is completely full. Queueing delay is the `rtt` value from `ss` minus 20.1 ms: the extra time a packet spent waiting in the buffer. Each `ss` sample lists two connections. `cc_parse.py` keeps the one with the larger `bytes_acked`. The other is iperf3's control connection, and its window barely changes.

## E1. Single flow, cwnd(t)

These plots are trial 1 with a buffer equal to one bandwidth-delay product (one BDP, about 83 packets). The five trials lose packets at different times. Averaging them would blur the shape, so each plot is one run.

![cwnd over time](plots/e1_cwnd.png)

Reno's window climbs to about 320 packets on the first rise, then settles into a sawtooth between about 80 and 166 packets. The first peak is about twice the later ones. During slow start the window doubles every round trip, and the sender only hears about a lost packet one round trip after the buffer filled, so the window overshoots. After that, the top of each tooth is the BDP plus the buffer, about 83 + 83 = 166 packets. That is the window that just fills this buffer.

![Reno and CUBIC against the model](plots/e1_model_overlay.png)

From 31.69 s to 34.29 s, Reno's window goes from 79 packets to 166 in 2.60 s. Half of 166 is 83, and the bottom of this tooth is 79, so this is the normal AIMD cut: add one packet per round trip, and cut the window in half after a loss. The dashed line adds one packet every 20.1 ms, the empty-path round trip. That would add 129 packets and end near 208, which is too fast. The dotted line adds one packet every 30.3 ms, the average round trip during this tooth, and ends at 165, on the measured peak. The dashed line is too steep because it assumes the round trip stays at 20.1 ms. Once the window is larger than the BDP, the extra packets wait in the buffer, so each round trip gets longer and the same one-packet increase takes more time on the clock.

CUBIC also peaks near 166 packets and then drops to 112. Linux multiplies the window by β = 0.7 after a loss, so the drop should land at 0.7 × 166 = 116. The formula is W(t) = 0.4(t − K)³ + W_max, with K = ∛(W_max × 0.3 / 0.4) = 4.99 s. The curve has the right shape and the right peak, but it sits above the measured points for most of the tooth. Linux does not set the window equal to W(t) all at once. Each round trip it only moves part of the way toward that target, so the real window lags the formula.

![BBR cwnd and pacing gain](plots/e1_bbr_gain.png)

BBR keeps its window near 190 packets, about twice the BDP. BBR uses a window gain of 2, so the window is only a cap. A pacer decides how fast packets actually go out. About every 10 seconds the window falls to a few packets and then comes back. In this trial, 41 samples after the 5 second warmup have a window of 8 packets or fewer. Those dips are ProbeRTT: BBR briefly drains the path so it can remeasure the empty round trip. From 20 s to 22 s the pacing gain repeats 1.25, then 0.75, then 1.0. That cycle is ProbeBW, and for the whole steady part of the run the gain stays between 0.75 and 1.25. A plot of the whole minute looks like a solid band. Each step of the cycle lasts about one round trip, which is about how far apart the samples are, so the steps blur together.

## E2. Vary B / BDP

Five trials of each algorithm with the buffer at 0.1, 1, and 4 times the BDP. The 1× logs are the Experiment 1 files. A full buffer should add buf × 20.1 ms of delay: 2.0 ms, 20.1 ms, and 80.4 ms. Those numbers are the peak, the wait behind a full buffer. The average is lower, because after each loss the window shrinks and part of the queue drains.

Utilization, as a mean ± the standard deviation of the five trials. This is the fraction of the 50 Mbps link that was actually used:

| Buffer | Reno | CUBIC | BBR |
|---|---|---|---|
| 0.1 BDP | 0.717 ± 0.010 | 0.771 ± 0.018 | 0.927 ± 0.001 |
| 1 BDP | 0.938 ± 0.027 | 0.938 ± 0.005 | 0.930 ± 0.009 |
| 4 BDP | 0.955 ± 0.001 | 0.955 ± 0.001 | 0.938 ± 0.003 |

![Utilization versus buffer size](plots/e2_utilization.png)

Average queueing delay in milliseconds. The number in parentheses is the 95th percentile, close to the highest delay the flow usually reached:

| Buffer | Reno | CUBIC | BBR |
|---|---|---|---|
| 0.1 BDP | 0.37 ± 0.01 (1.12) | 0.35 ± 0.01 (1.05) | 0.53 ± 0.01 (1.81) |
| 1 BDP | 10.60 ± 0.27 (19.1) | 13.19 ± 0.56 (19.1) | 5.52 ± 2.55 (10.2) |
| 4 BDP | 56.84 ± 0.14 (78.1) | 65.28 ± 1.87 (79.1) | 3.96 ± 0.15 (7.6) |

![Average queueing delay. Diamonds are a full buffer.](plots/e2_queue_delay.png)

![Queueing delay from 5 to 30 seconds, trial 1](plots/e2_queue_timeseries.png)

With the small buffer, a loss happens when the window is about 1.1 BDP. Reno cuts that in half, to 0.55 BDP. CUBIC multiplies by 0.7 and lands near 0.77 BDP. Both are below one BDP, so after the cut the link is idle until the window grows back. CUBIC stays busier (0.77 versus 0.72) because it only gives up 30% of the window, not half. The average delay stays near 0.4 ms, far under the 2.0 ms peak. Eight packets drain in about 2 ms, and `ss` reports a smoothed round trip, so the average never sits on a spike that short. The 95th percentile is the value that moves toward 2.0 ms.

With a 1× buffer, half of (BDP + buffer) is exactly one BDP. Reno's cut no longer leaves the link idle, and utilization rises to 0.938. With a 4× buffer, Reno and CUBIC both reach 0.955 ± 0.001. That is not unused capacity. In the setup check, a 30 second CUBIC transfer got 47.6 Mbps at the receiver. Each packet carries 1448 bytes of payload inside a 1514 byte frame, and 50 × 1448/1514 = 47.8 Mbps. So 0.955 matches that header limit of 0.956. The link is full. The missing 4.5% is packet headers, not idle time.

For delay, the 95th percentile is a full buffer: about 19 ms with a 1× buffer and 78–79 ms with a 4× buffer, against the predicted peaks of 20.1 ms and 80.4 ms. The average is about the middle of the queue that is still there after the cut. At 1×, Reno drains the queue from full down to about empty. A rise and fall between 0 and 20.1 ms averages 10.1 ms, and the measurement is 10.60 ms. CUBIC's 0.7 cut leaves 0.7 × (BDP + buffer) − BDP = 0.4 of the buffer still queued. The middle of a swing from 0.4 of the buffer to a full buffer is 14.1 ms, and the measurement is 13.19 ms. The same midpoint at 4× is 55.3 ms for Reno (measured 56.84) and 65.3 ms for CUBIC (measured 65.28). CUBIC's average is higher because its cut empties less of the buffer. On the 4× time plot, Reno falls to about 30 ms after a loss and CUBIC only falls to about 50 ms. Both climb back up to the dashed line.

BBR's delay does not grow when the buffer grows. At 4× the average is 4.0 ms and there were 0 retransmissions. BBR's 1.25 send phase puts about a quarter of a BDP of extra data in flight for one round trip, and 0.25 × 20.1 ms = 5.0 ms. That matches the 4 ms average and the peaks near 8 ms. It is not using the 333-packet buffer. Utilization stays near 0.93 at every buffer size, about 2% under the header limit. ProbeRTT slows the flow for about 200 ms every 10 seconds, which is 2% of the time: 0.956 × 0.98 = 0.937.

The 0.1× buffer cannot hold that extra quarter of a BDP. A quarter of a BDP is about 21 packets, and the buffer holds 8. BBR does not cut its sending rate in half when those packets are dropped, so the five trials retransmit 9163 ± 69 packets and still reach a utilization of 0.927. The queue still cannot be deeper than about 2 ms, and BBR's 95th percentile there is 1.81 ms.

At a 1× buffer, BBR's five average delays split into two groups: 8.5 ms and 8.1 ms on the first two trials, then 3.6, 3.7, and 3.7 ms. That split is the wide ±2.55 ms error bar. Trial 1 is the line in the time plot. Between ProbeRTT dips it climbs to 20 ms, so on that run the window cap of about 2 BDPs filled the whole 83-packet buffer. The other three trials, and all five trials at 4×, stay near the 5 ms probe. One CUBIC sample in the plotted trial reported a delay of hundreds of milliseconds. An 83-packet buffer at 50 Mbps can only hold 20 ms of data, so that sample is a late VM timer, not a real queue. The plot stops at 1.15 times the predicted peak so that one sample does not squash the rest of the trace.

## E5. Random non-congestion loss

These runs used the same 50 Mbps link, 10 ms one-way delay, and 1× buffer as E1. Random loss was applied only on the data direction of the bottleneck. Each trial is a 30 second flow, and throughput is the mean of the iperf3 intervals that start at 5 seconds or later. The Mathis curve is `min(50 Mbps, (MSS / RTT) · √(3 / (2p)))`, with MSS and RTT taken from that trial's `ss` samples. At the smallest loss the formula is above the link rate, so the cap is 50 Mbps.

E5 and E6 ran in a QEMU guest rather than the Multipass VM from E1/E2. It is the same Ubuntu 26.04.1 userland, with kernel 7.0.0-44-generic, 2 CPUs, and 4 GB of RAM. The idle-priority CPU loops were running. A validation ping, after the ARP reply, was 20.10 ms on every sample. The bottleneck `netem` limit was 83 packets.

Steady-state throughput in Mbps, mean ± standard deviation of five trials:

| p | Reno | CUBIC | BBR | Mathis (Reno) |
|---|---|---|---|---|
| 0.0001 | 45.15 ± 0.70 | 46.78 ± 0.49 | 46.89 ± 0.15 | 50.00 ± 0.00 |
| 0.001 | 22.13 ± 2.04 | 21.88 ± 1.32 | 47.01 ± 0.19 | 21.82 ± 0.11 |
| 0.005 | 10.14 ± 0.42 | 8.78 ± 0.61 | 46.82 ± 0.25 | 9.62 ± 0.02 |
| 0.01 | 6.82 ± 0.36 | 5.94 ± 0.37 | 46.76 ± 0.16 | 6.70 ± 0.02 |
| 0.02 | 4.50 ± 0.18 | 3.93 ± 0.35 | 46.25 ± 0.21 | 4.60 ± 0.01 |

![Throughput versus random loss](plots/e5_loss_throughput.png)

Reno follows Mathis once loss, rather than the buffer, is what limits the window. At p = 0.0001 the prediction is the 50 Mbps cap, and Reno's 45.15 Mbps is the same header-limited region as E2: a full 50 Mbps link carries about 47.8 Mbps of payload. The measured RTT there is 26.7 ms, so the queue is still occupied. From p = 0.001 upward the measured RTT falls to about 21 ms, just above the 20.1 ms empty-path RTT, and the throughput sits on the Mathis line (22.13 versus 21.82, then 10.14 versus 9.62, 6.82 versus 6.70, and 4.50 versus 4.60). CUBIC stays a little under Reno at the higher loss rates. CUBIC's smaller cut helps when the only losses are buffer overflows, but here the losses continue while the window is small, and CUBIC does not get back to the Mathis rate.

BBR stays near 47 Mbps at every loss rate, including p = 0.02. It does not halve its sending rate when a packet disappears, so the pipe stays full and the random drops are repaired by retransmission instead of by emptying the window. That is why its retransmission count climbs from 232 ± 37 at p = 0.0001 to 2651 ± 111 at p = 0.02, while Reno stays near 200 retransmissions and its throughput collapses. BBR is sending a full link's worth of packets, so the same loss probability hits many more of them. Its RTT stays between 22 and 24 ms, a small queue, not the deep buffer Reno builds when loss is rare.

Regenerate the figure from `project-cc/` with `python3 analyze_e5_e6.py`. The raw logs are `data/e5/e5_l<loss>_<algorithm>_t<trial>.json` and the matching `_ss.txt`.

## E6. Short-flow completion time

Hypothesis: a transfer smaller than one BDP should finish in about the same time under Reno, CUBIC, and BBR, because slow start has not yet given the algorithms room to diverge. A transfer of many BDPs should separate, in the same direction as the steady-state gap in E1 and E5. The empty-path BDP is about 126 KB. The sizes are 64 KiB (below one BDP), 1 MiB (about 8 BDPs), and 10 MiB.

The network is the E1 network with no random loss. Five trials per size and algorithm. Completion time is iperf3's `end.sum_sent.seconds`. This iperf3 refuses a report interval shorter than 0.1 s, and a byte-count test ends on that tick, so a transfer that finishes anywhere inside a tenth of a second is reported at the tick. The 64 KiB runs also set the write size to 64 KiB. The default 128 KiB write was sending a whole extra block.

Completion time in seconds:

| Size | Reno | CUBIC | BBR |
|---|---|---|---|
| 64 KiB | 0.102 ± 0.003 | 0.102 ± 0.002 | 0.101 ± 0.001 |
| 1 MiB | 0.101 ± 0.001 | 0.181 ± 0.045 | 0.101 ± 0.001 |
| 10 MiB | 1.502 ± 0.071 | 1.661 ± 0.054 | 1.361 ± 0.090 |

![Completion time versus transfer size](plots/e6_completion_time.png)

The 64 KiB result matches the hypothesis only up to the resolution of the tool. Every trial of every algorithm ends on the first 0.1 s tick, so no algorithm is slower than the others by a tenth of a second. A difference smaller than that tick is invisible here. One BDP is only about 20 ms of transmission, and 64 KiB is half of that, so the whole transfer is inside the tick.

At 1 MiB the same tick still hides Reno and BBR: both finish inside 0.1 s on every trial. CUBIC does not. Four of its five trials end on the 0.2 s tick, and one ends on the 0.1 s tick, which is the ±0.045 s bar. CUBIC is already slower on a transfer of about eight BDPs, before the flow is long enough for a full congestion cycle.

At 10 MiB the three algorithms separate cleanly, and the order is the E5 order. BBR finishes in 1.36 s, Reno in 1.50 s, and CUBIC in 1.66 s. A 10 MiB payload at the 47.8 Mbps header limit would take 1.75 s if the flow were in steady state the whole time. BBR is faster than that because it does not spend the opening RTTs in a loss-limited sawtooth. Reno and CUBIC lose more of the opening to slow start and to the first loss recovery, so their average rate over this short file is lower than the long-flow rate in E1. The hypothesis holds for the large transfer: the steady-state difference shows up once the file is many BDPs long. It does not hold as a claim that everything below 10 MiB looks the same, because CUBIC is already slower at 1 MiB.

Regenerate this figure with the same `python3 analyze_e5_e6.py` command. The logs are `data/e6/e6_n<size>_<algorithm>_t<trial>.json`.
