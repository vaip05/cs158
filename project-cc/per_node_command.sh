set -x
#timeout 65 sh -c "while :; do date +%s.%N; ss -tin dst 10.0.0.$(($1+101)):5201; echo; echo; echo; sleep 0.01; done" > data/e3/d40_reno/t$2_snd$1_ss.txt &
#sleep 2
iperf3 -c 10.0.0.$(($1+101)) -C reno -t 60 -i 0.5 -J --logfile data/e3/d40_reno/t$2_snd$1.json
wait
