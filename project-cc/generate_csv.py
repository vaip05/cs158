import json
import statistics
import sys

def loadf(filename):
    with open(filename) as f:
        return json.load(f)

def average_key(dicts, key):
    mean=sum(d[key] for d in dicts)/len(dicts)
    dev=statistics.stdev([d[key] for d in dicts], mean)
    return (mean, dev)

def main(output_csv_file, snd0_json_files, snd1_json_files):
    datasets_snd0 = [[interval['streams'][0] for interval in loadf(filename)['intervals']] for filename in snd0_json_files]
    datasets_snd1 = [[interval['streams'][0] for interval in loadf(filename)['intervals']] for filename in snd1_json_files]

    with open(output_csv_file, 'w') as f:
        print('snd0 bits/sec avg,snd0 bits/sec stdev,snd0 rtt avg,snd0 rtt stdev,snd1 bits/sec avg,snd1 bits/sec stdev,snd1 rtt avg,std1 rtt stdev', file=f)
        for (snd0, snd1) in zip(zip(*datasets_snd0), zip(*datasets_snd1)):
            snd0_rate=average_key(snd0, 'bits_per_second')
            snd0_rtt=average_key(snd0, 'rtt')
            snd1_rate=average_key(snd1, 'bits_per_second')
            snd1_rtt=average_key(snd1, 'rtt')
            print(snd0_rate[0], snd0_rate[1], snd0_rtt[0], snd0_rtt[1], snd1_rate[0], snd1_rate[1], snd1_rtt[0], snd1_rtt[1], sep=',', file=f)

if __name__=='__main__':
    if len(sys.argv) < 5:
        print(f'Usage: {sys.argv[0]} {{output CSV file}} {{input JSON file from snd0}} {{input JSON file from snd0}} -- {{input JSON file from snd1}} {{input JSON file from snd1}}')
        sys.exit(1)
    output = sys.argv[1]
    inputs = sys.argv[2:]
    if '--' not in inputs:
        print(f'Usage: {sys.argv[0]} {{output CSV file}} {{input JSON file from snd0}} {{input JSON file from snd0}} -- {{input JSON file from snd1}} {{input JSON file from snd1}}')
        sys.exit(1)
    idx = inputs.index('--')
    snd0_inputs = inputs[:idx]
    snd1_inputs = inputs[idx+1:]
    if len(snd0_inputs) != len(snd1_inputs):
        print(f'snd0 inputs and snd1 inputs must be the same length -- snd0 len is {len(snd0_inputs)} and snd1 len is {len(snd1_inputs)}')
        sys.exit(1)
    main(output, snd0_inputs, snd1_inputs)

