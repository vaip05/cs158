# E3 alternate results (Vaishnavi)

These are my E3 runs and plots. The main `README.md` keeps the team E3 writeup. Plots for this writeup are `plots/e3_ratio.png` and `plots/e3_jain.png`. Trial commands are in `scripts/run_e3.py`.

## Setup

Same Multipass `cc` VM as E1/E2 (2 CPUs, 4 GB, Ubuntu 26.04, kernel 7.0). Start with:

```bash
sudo python3 dumbbell.py --bw 50 --delay 10ms --delay1 40ms --buf 1
```

Two flows of the same algorithm share the 50 Mbps bottleneck and a 1× BDP buffer (83 packets). `snd0` has a 10 ms access delay. `snd1` uses `--delay1 40ms`, so its empty-path RTT is about 80 ms, four times `snd0`'s 20.1 ms. Five trials each of Reno and CUBIC. Both senders run for 60 s. Throughput is the mean of the iperf3 intervals that start at 5 s or later. RTT is the mean `ss` sample in that same window.

## Hypothesis

AIMD loss-based control grows the window by about one packet per RTT and cuts on loss. Throughput should then scale roughly as \(1/\mathrm{RTT}\), so the short flow should get more of the link:

\[
\frac{x_0}{x_1} \approx \frac{\mathrm{RTT}_1}{\mathrm{RTT}_0}.
\]

A stronger claim sometimes made for synchronized Reno is that the ratio follows \((\mathrm{RTT}_1/\mathrm{RTT}_0)^2\). With empty-path delays that ratio would be 4, or 16 if squared. Shared queueing should shrink the measured RTT ratio below 4, because both flows wait in the same buffer. Jain's fairness index should stay below 1 for the whole run: the short flow keeps the larger share. CUBIC should be a little fairer than Reno, because a 0.7 cut leaves the long flow with more of its window than Reno's cut in half.

## Results

Steady-state means ± standard deviation of the five trials:

| Algo | \(x_0\) (Mbps) | \(x_1\) (Mbps) | \(x_0/x_1\) | \(\mathrm{RTT}_1/\mathrm{RTT}_0\) | \((\mathrm{RTT}_1/\mathrm{RTT}_0)^2\) | Jain \(J\) |
|---|---|---|---|---|---|---|
| Reno | 36.84 ± 0.76 | 10.33 ± 0.68 | 3.58 ± 0.30 | 2.992 ± 0.006 | 8.95 ± 0.04 | 0.760 ± 0.019 |
| CUBIC | 33.10 ± 2.20 | 14.67 ± 2.30 | 2.32 ± 0.52 | 2.813 ± 0.033 | 7.91 ± 0.19 | 0.868 ± 0.055 |

The empty-path RTT ratio is 4. The measured ratio is about 3 for both algorithms, because both flows share the bottleneck queue and that extra delay shrinks the ratio.

![Throughput ratio versus measured RTT ratio](plots/e3_ratio.png)

Each trial is a point. The dashed line is \(x_0/x_1 = \mathrm{RTT}_1/\mathrm{RTT}_0\). The dotted line is the squared prediction. Reno lands near the dashed line (mean throughput ratio 3.58 against an RTT ratio of 2.99). CUBIC is closer to fair, with a mean throughput ratio of 2.32 against an RTT ratio of 2.81. Both sit far below the squared line near 8–9. The inset is the same figure at full scale so that line is visible.

![Fairness over time](plots/e3_jain.png)

Jain's index on a sliding 5 s window, mean of five trials with an error bar. Reno stays near 0.76 for the whole minute. CUBIC stays higher, near 0.87. Neither reaches 1: the short-delay flow keeps more of the link, as predicted. CUBIC is the fairer of the two.

So the \(1/\mathrm{RTT}\) rule matches Reno. The squared rule does not. CUBIC still favors the short flow, but less strongly than Reno.
