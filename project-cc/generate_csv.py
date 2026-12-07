import json
import statistics

def loadf(filename):
    with open(filename) as f:
        return json.load(f)

def average_key(dicts, key):
    mean=sum(d[key] for d in dicts)/len(dicts)
    dev=statistics.stdev([d[key] for d in dicts], mean)
    return (mean, dev)

def main():
    datasets_snd0 = [[interval['streams'][0] for interval in loadf(f'data/e3/d40_reno/t{i}_snd0.json')['intervals']] for i in range(1,6)]
    datasets_snd1 = [[interval['streams'][0] for interval in loadf(f'data/e3/d40_reno/t{i}_snd1.json')['intervals']] for i in range(1,6)]

    with open('data/e3/d40_reno/averages.csv', 'w') as f:
        print('snd0 bits/sec avg,snd0 bits/sec stdev,snd0 rtt avg,snd0 rtt stdev,snd1 bits/sec avg,snd1 bits/sec stdev,snd1 rtt avg,std1 rtt stdev', file=f)
        for (snd0, snd1) in zip(zip(*datasets_snd0), zip(*datasets_snd1)):
            snd0_rate=average_key(snd0, 'bits_per_second')
            snd0_rtt=average_key(snd0, 'rtt')
            snd1_rate=average_key(snd1, 'bits_per_second')
            snd1_rtt=average_key(snd1, 'rtt')
            print(snd0_rate[0], snd0_rate[1], snd0_rtt[0], snd0_rtt[1], snd1_rate[0], snd1_rate[1], snd1_rtt[0], snd1_rtt[1], sep=',', file=f)

if __name__=='__main__':
    main()
