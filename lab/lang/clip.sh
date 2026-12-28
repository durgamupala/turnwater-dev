# clip.sh LANG: teller, hero, Bram, hero, Pia, Tove one after the other
cd /tmp/vox/raw/$1; D=/mnt/project-files/turnwater/languages/samples_28dec; a=(); n=0; f=""
for k in teller_you_can_stop hero_bread bram_eat hero_thanks pia_write tove_morning; do x=$(ls ${k}*_[0-9].wav | tail -1); a+=(-i $x); f+="[$n]aresample=24000,silenceremove=start_periods=1:start_threshold=-45dB,loudnorm=I=-18,aresample=24000,apad=pad_dur=0.6[a$n];"; n=$((n+1)); done
c=""; for i in $(seq 0 $((n-1))); do c+="[a$i]"; done
ffmpeg -v error -y "${a[@]}" -filter_complex "$f${c}concat=n=$n:v=0:a=1" -b:a 96k $D/$2.mp3; ffprobe -v error -show_entries format=duration -of csv=p=0 $D/$2.mp3
