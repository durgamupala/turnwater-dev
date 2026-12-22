#!/bin/bash
# gen.sh ref out size steps seed prompt : one short job per call (text+ref cached, one denoise step), resumes from rt/ck_*; done when out exists
cd /tmp/lab/out/e_generate/tmp; export SDREPACK=1 SDCK=rt/ck_$(basename $2 .png)
for i in $(seq 40); do [ $(free -m | awk 'NR==2{print $7}') -gt 5000 ] && break; sleep 5; done
timeout 540 sdcpp/build/bin/sd-cli --mmap --vae-tiling --diffusion-model m/dit.gguf --llm m/te.gguf --vae m/vae.safetensors -r $1 -p "$6" --cfg-scale 1.0 --steps $4 -W $3 -H $3 -t 4 --diffusion-fa -s $5 -o $2 > gen.log 2>&1; echo EXIT $? >> gen.log
