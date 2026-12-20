#!/bin/bash
ids=(t_man2 t_man3 t_man4 t_man5 t_man6 t_woman2 t_woman3 t_woman4 t_woman5 t_woman6 t_teen1 t_teen2 t_child1 t_child2 t_child3)
lane(){ for i in $(seq $1 2 14); do /tmp/tr/tone/one.sh ${ids[$i]}; done; }
lane 0 > /tmp/tr/tone/lane0.log 2>&1 &
lane 1 > /tmp/tr/tone/lane1.log 2>&1
wait; echo ALL_DONE
