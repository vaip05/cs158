# E5 and E6 runbook

Run these measurements in the same Mininet VM as E1/E2. Keep `--bw 50`,
`--delay 10ms`, and `--buf 1` fixed unless the experiment says otherwise.
This folder has analysis code, but no E5/E6 measurements yet; do not fill in
the report with estimated or invented results.

## E5: random non-congestion loss

Run five trials for Reno, CUBIC, and BBR at each loss setting. Use 30-second
flows: the handout requires at least 30 seconds to observe BBR's ProbeRTT
cycle, and the throughput calculation skips only the first 5 seconds. A setting is
the percentage passed to `--loss`; convert it to probability with
`p = loss_percent / 100` for the Mathis equation.

| `--loss` | p |
|---:|---:|
| 0.01 | 0.0001 |
| 0.1 | 0.001 |
| 0.5 | 0.005 |
| 1 | 0.01 |
| 2 | 0.02 |

For each row, start the network once, run the 15 flows, then `exit` before
starting the next loss setting:

```bash
sudo python3 dumbbell.py --bw 50 --delay 10ms --buf 1 --loss 0.01
```

At the `mininet>` prompt, one example is Reno at 0.01% loss, trial 1:

```text
snd0 timeout 35 sh -c 'while :; do date +%s.%N; ss -tin dst 10.0.0.101:5201; sleep 0.01; done' > e5_l0.01_reno_t1_ss.txt &
snd0 iperf3 -c 10.0.0.101 -C reno -t 30 -i 0.5 -J --logfile e5_l0.01_reno_t1.json
```

Repeat with trials `t2`–`t5`, then CUBIC and BBR. Each flow takes 30 seconds,
so 75 flows require 37.5 minutes of traffic time (roughly 44 minutes
including the 5-second sampler tail for each trial, plus network restarts and
command overhead). Use the same two lines,
replacing the loss tag, algorithm, and trial number in both file names. Start
the sampler before every flow. Wait for iperf3 to finish and about five more
seconds for the sampler to exit before the next trial. Copy each `.json` and
`_ss.txt` file into `data/e5/`. Delete an old JSON file before rerunning a
trial because iperf3 appends to an existing logfile.

The analysis script averages each trial's iperf3 intervals starting at 5 s.
It averages the sampled `rtt` and reads `mss` from the data socket, then
computes the capped Mathis prediction for each Reno trial:

`min(C, (MSS / RTT) * sqrt(3 / (2p)))`

The graph uses log axes, plots each algorithm's measured throughput with
five-trial standard-deviation error bars, and overlays the Reno Mathis
prediction. Copy raw files before running analysis.

## E6: short-flow completion time

**Hypothesis:** For transfers smaller than one BDP, completion times should
be similar across algorithms because startup behavior dominates. For larger
transfers, the algorithms' different congestion-control behavior should
produce more separation. This tests whether the steady-state differences
from E1/E5 also matter to short flows.

Use the same 50 Mbps, 10 ms one-way delay, and 1 BDP buffer, with no random
loss. The measured empty-path RTT was about 20.1 ms, so the BDP is about
126 KB. Test 64 KiB (below one BDP), 1 MiB, and 10 MiB. Run five trials for
each size and algorithm (45 transfers total). Start the network once:

```bash
sudo python3 dumbbell.py --bw 50 --delay 10ms --buf 1
```

At the prompt, one example is a 64 KiB Reno transfer, trial 1:

```text
snd0 iperf3 -c 10.0.0.101 -C reno -n 65536 -J --logfile e6_n64k_reno_t1.json
```

Use `-n 1048576` and filename tag `1m` for 1 MiB; use `-n 10485760` and tag
`10m` for 10 MiB. Repeat for Reno, CUBIC, and BBR, with trials `t1`–`t5`.
Save the JSON files in `data/e6/`. Delete an old JSON file before rerunning.
Wait for each transfer to finish before starting the next one.

Completion time comes from iperf3's `end.sum_sent.seconds` (falling back to
`sum_received.seconds` if needed). The script plots mean completion time
against transfer size on log axes, with standard-deviation error bars.

## Analyze and report

From `project-cc/`, run:

```bash
python3 analyze_e5_e6.py
```

This writes `data/e5_summary.csv`, `data/e6_summary.csv`,
`plots/e5_loss_throughput.png`, and `plots/e6_completion_time.png`. Add those
figures and measured mean ± standard deviation values to the E5/E6 sections
of the main `README.md`. Explain deviations from the hypothesis using the
observed startup, retransmissions, measured RTTs, or emulation behavior.
