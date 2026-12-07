#!/usr/bin/env python3
"""Dumbbell topology for the TCP congestion control project.

    snd0 --[delay d ]--+                                         +-- rcv0
                       |-- s1 ==[bottleneck: C, buffer B]== s2 --|
    snd1 --[delay d1]--+                                         +-- rcv1

Usage:
    sudo python3 dumbbell.py [--bw 50] [--delay 10ms] [--delay1 40ms]
                             [--buf 1] [--loss 0]

Addresses: snd<i> = 10.0.0.<1+i>, rcv<i> = 10.0.0.<101+i>
Bottleneck queue: s1-eth1 (s1 -> s2 direction)

Complete every TODO. Keep the command-line options, host names, and
addresses unchanged: the commands in the handout depend on them.
"""
import argparse
import os

from mininet.cli import CLI
from mininet.link import TCLink
from mininet.log import setLogLevel
from mininet.net import Mininet
from mininet.node import OVSBridge
from mininet.topo import Topo

MTU = 1500  # bytes


def delay_seconds(text):
    """Convert a delay string ('10ms', '500us', '1s') to seconds."""
    text = str(text).strip()
    if text.endswith('ms'):
        return float(text[:-2]) / 1e3
    if text.endswith('us'):
        return float(text[:-2]) / 1e6
    if text.endswith('s'):
        return float(text[:-1])
    return float(text)


class Dumbbell(Topo):
    def build(self, n=2, bw=50, delay='10ms', delay1=None, q=83, loss=0):
        """n:      number of sender/receiver pairs
           bw:     bottleneck capacity C in Mbps
           delay:  one-way delay d on each sender link (e.g. '10ms')
           delay1: one-way delay d1 for snd1 only (E3); None = same as delay
           q:      bottleneck buffer B in packets
           loss:   random loss on the bottleneck in percent (E5)"""
        s1, s2 = self.addSwitch('s1'), self.addSwitch('s2')

        # Bottleneck is the first link, so it is s1-eth1 / s2-eth1.
        # Rate and queue on both directions. No delay here: netem would
        # count delayed packets against max_queue_size and shrink B.
        # loss is only on params1, the s1 -> s2 (data) direction.
        self.addLink(s1, s2,
                     params1=dict(bw=bw, max_queue_size=q, loss=loss),
                     params2=dict(bw=bw, max_queue_size=q))

        for i in range(n):
            snd = self.addHost(f'snd{i}', ip=f'10.0.0.{1 + i}/24')
            rcv = self.addHost(f'rcv{i}', ip=f'10.0.0.{101 + i}/24')

            # TCLink applies delay in each direction, so RTT_min = 2 * delay.
            # snd1 uses delay1 when E3 sets it. A large queue keeps this
            # access link from dropping; only the bottleneck should drop.
            snd_delay = delay1 if (i == 1 and delay1 is not None) else delay
            self.addLink(snd, s1, delay=snd_delay)#, max_queue_size=10000)
            self.addLink(rcv, s2)

def main():
    p = argparse.ArgumentParser()
    p.add_argument('--bw', type=float, default=50,
                   help='bottleneck capacity C in Mbps (default 50)')
    p.add_argument('--delay', default='10ms',
                   help='one-way delay d on each sender link; RTT_min = 2d (default 10ms)')
    p.add_argument('--delay1', default=None,
                   help='one-way delay d1 for snd1 only, for E3 (default: same as --delay)')
    p.add_argument('--buf', type=float, default=1,
                   help='bottleneck buffer B in units of BDP (default 1)')
    p.add_argument('--loss', type=float, default=0,
                   help='random loss on the bottleneck in percent, for E5 (default 0)')
    a = p.parse_args()

    # BDP = C * RTT_min, RTT_min = 2 * snd0's one-way delay. q is packets.
    rtt = 2 * delay_seconds(a.delay)
    bdp_pkts = a.bw * 1e6 * rtt / 8 / MTU
    q = max(1, int(round(a.buf * bdp_pkts)))
    print(f'*** RTT_min = {rtt * 1000:.0f} ms, BDP = {bdp_pkts:.0f} pkts, '
          f'B = {a.buf} x BDP = {q} pkts')

    topo = Dumbbell(bw=a.bw, delay=a.delay, delay1=a.delay1, q=q, loss=a.loss)
    # Standalone learning switches: no OpenFlow controller needed
    net = Mininet(topo=topo, link=TCLink, switch=OVSBridge, controller=None)
    net.start()

    # Clean cwnd traces: no TCP/Generic Segmentation Offload (TSO/GSO) or
    # Generic Receive Offload (GRO) anywhere, so the queue
    # limit counts real 1500 B packets rather than 64 KB super-packets
    for node in net.hosts + net.switches:
        for intf in node.intfNames():
            if intf != 'lo':
                node.cmd(f'ethtool -K {intf} tso off gso off gro off')
                node.cmd(f'tc qdisc pfifo {intf}')

    for h in net.hosts:
        # Don't reuse cached ssthresh from the previous trial
        h.cmd('sysctl -w net.ipv4.tcp_no_metrics_save=1')
        if h.name.startswith('rcv'):
            h.cmd('iperf3 -s -D')

    CLI(net)

    #snd0 = next(x for x in net.hosts if x.name=='snd0')
    #snd1 = next(x for x in net.hosts if x.name=='snd1')

    #for trial in range(1,6):
    #    snd0.sendCmd(f'bash per_node_command.sh 0 {trial}', verbose=True)
    #    snd1.cmd(f'bash per_node_command.sh 1 {trial}', verbose=True)
    #    snd0.waitOutput(True)
    #    import time
    #    time.sleep(5)
    #    print('done with trial', trial)

    os.system('pkill -f "iperf3 -s"')
    net.stop()


if __name__ == '__main__':
    setLogLevel('info')
    main()
