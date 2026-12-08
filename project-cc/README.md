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

### Experiment 3.

Two flows, both TCP Reno, buffer equal to 1 BDP (83 packets).  One flow has 40ms latency to the switch, the other has 10ms latency to the switch.  TCP Reno should be RTT-unfair and should bottleneck the 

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

## E3/4 

Test was performed on kernel version 7.2.4 (NixOS), on bare metal, 8 cores, 16 threads.

Data was collected using Sean's modified version of `dumbbell.py`, and the following `per_node_command.sh`:
```bash
set -x
iperf3 -c 10.0.0.$(($1+101)) -C reno -t 60 -i 0.5 -J --logfile data/e3/d40_reno/t$2_snd$1.json
wait
```

This version of dumbbell.py does not present the user with a command prompt; instead, it automatically starts five trial runs, each time running the shell script `per_node_command.sh` on each host, waiting for both hosts to complete before starting the next run.  The commands on each host are automatically started at exactly the same time.  This is to avoid skewing the data by having one iperf3 process start a few seconds before the other and briefly have the congested link all to itself as the user pastes the second command in.

After data was gathered, it was converted into `averages.csv` using `generate_csv.py data/e3/d40_reno/averages.csv data/e3/d40_reno/t*_snd0.json -- data/e3/d40_reno/t*_snd1.json`.  This uses the RTT field present in the JSON file produced by iperf3 rather than attempting to extract it from the log file produced by the sampler.  The data was then loaded into LibreOffice Calc, two columns were created dividing snd0 throughput by snd1 throughput, and dividing snd1 RTT by snd0 RTT.  A scatter plot was created over these two columns.  Another column was added to calculate the Jain fairness index over a moving window, using the formula `=POWER(AVERAGE(B17:B26)+AVERAGE(F17:F26),2) / (2 * (POWER( AVERAGE(B17:B26) ,2) + POWER( AVERAGE(F17:F26), 2) ) )`.  The .ods files from which the chart images were extracted have been uploaded to GitHub in the data/e3/ and data/e4/ folders.

## E3

The results were as expected: TCP Reno is massively RTT-unfair.  The node with 40ms to the switch had roughly 3x the RTT of the node with 10ms (~90ms vs ~30ms), and 1/3 the bandwidth (36Mbps vs 12Mbps).  Jain fairness hovered around 0.8 throughout the test run.  The plot of bandwidth ratio vs RTT ratio, however, was completely flat, rather than observing the expected curve; RTT ratio was approximately 3 throughout the entire test regardless of bandwidth ratio.  My only theory is that this may have to do with my testing setup that starts the two processes at the same time.  Regardless, the bandwidth ratio being 3 provides ample evidence that TCP Reno is RTT unfair.

TCP Reno is RTT unfair because a sender using TCP Reno must wait a round trip time for an acknowledgement before it can increase its sending rate, and whichever node increases its sending rate the fastest will dominate the link.  When the link is saturated and a packet gets dropped, both senders will detect it and reset their cwnd to 1, and since this happens at the same time, the sender with the higher RTT will never have a chance to have a higher cwnd (and hence a higher bandwidth) than the sender with the lower RTT.

![Plot of throughput ratio vs RTT ratio, which is inexplicably flat](plots/e3_throughput_vs_rtt.png)

![Plot of throughput vs time](plots/e3_throughput.png)
![Plot of RTT vs time](plots/e3_rtt.png)
![Plot of Jain fairness index vs time](plots/e3_jain_fairness.png)

## E4

With a buffer size of 0.1\*BDP (8 packets), as expected, BBR curbstomped CUBIC.  Barely any CUBIC traffic got through.  The run had an average Jain fairness index of 0.536 -- close to the 0.5 that is the lowest that metric can possibly get with N=2.  TCP BBR is estimating the delay, trying to time its packets to keep link utilization high while keeping the number of packets in the buffer as close as possible to zero.  This means it emits packets close to a fixed distance apart, optimal for transmission over the slowest segment of the link.  TCP CUBIC can only transmit an algorithm-specified number of packets as fast as its connection to the switch will allow, and if any of them get dropped it will assume the link is congested and back off.  With a buffer size of 0.1\*BDP, CUBIC sends 1 packet, gets back 1 ACK, sends 2 packets, gets back 2 ACKs, repeat for 4, then 8, then 16, and detects 8 dropped packets, because the buffer was full even though the link has room for 76 more.  TCP CUBIC assumes the link is congested and backs off to 4 packets and tries again, never coming even close to fully utilizing the link.  BBR can estimate the bandwidth of the link and time its packets accordingly, maintaining throughput even at small buffer sizes.

![Plot of throughput ratio vs RTT ratio, which is inexplicably flat](plots/e4_buf0.1_throughput_vs_rtt.png)

![Plot of throughput vs time](plots/e4_buf0.1_throughput.png)
![Plot of RTT vs time](plots/e4_buf0.1_rtt.png)
![Plot of Jain fairness index vs time](plots/e4_buf0.1_jain_fairness.png)

With a buffer size of 1\*BDP (84 packets), CUBIC was able to get a little more traffic through, but the bandwidth utilization was still heavily unfair in BBR's favor (Jain fairness index ~0.63).  There is now enough space in the buffer for TCP CUBIC to send enough packets to saturate the link before detecting a loss, but it still backs off to halfway each time it does, and BBR is able to sneak in more packets during these lulls since it is able to estimate the network's actual throughput.  It then steals bandwidth from CUBIC and saturates the link, causing CUBIC to detect packet loss when less than 84 of CUBIC's packets are on the wire and reducing its bandwidth further.

![Plot of throughput ratio vs RTT ratio, which is inexplicably flat](plots/e4_buf1_throughput_vs_rtt.png)

![Plot of throughput vs time](plots/e4_buf1_throughput.png)
![Plot of RTT vs time](plots/e4_buf1_rtt.png)
![Plot of Jain fairness index vs time](plots/e4_buf1_jain_fairness.png)

It isn't until the buffer size becomes much larger than the BDP (4\*BDP) that CUBIC and BBR are able to share the same connection fairly.  Average Jain fairness index was 0.938, close to perfect fairness, and the two senders trade blows for which one has more bandwidth than the other.  CUBIC sends bursts of packets rapid-fire, as fast as its network adapter can get them to the switch, then waiting for acknowledgements, until the buffer contains 4 times the number of packets that will fit on the link, then backs off to twice that many.  Therefore, at virtually all times, the buffer will be full of packets sent by CUBIC, and it will contain far more data than can concurrently fit on the wire.  However, CUBIC must wait until it has received acknowledgements for all packets it has sent so far before it will send another burst, which means that in between bursts, CUBIC will wait for the buffer in switch s1 to completely drain before attempting to fill it again.  This is BBR's time to strike.  It can send its data while CUBIC is waiting for acknowledgements, but it will be quickly swamped by queueing delay when all the acknowledgements come through and CUBIC fills up the switch's buffer again.

![Plot of throughput ratio vs RTT ratio, which is inexplicably flat](plots/e4_buf4_throughput_vs_rtt.png)

![Plot of throughput vs time](plots/e4_buf4_throughput.png)
![Plot of RTT vs time](plots/e4_buf4_rtt.png)
![Plot of Jain fairness index vs time](plots/e4_buf4_jain_fairness.png)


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
