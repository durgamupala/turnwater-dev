#!/usr/bin/env bash
# Runs inside the emulator job: installs the signed test APK, opens Turnwater, screenshots it.
set -x
R=android/test/results; rm -rf $R; mkdir -p $R
adb shell getprop ro.build.version.release > $R/device.txt
adb shell dumpsys package com.android.chrome | grep -m1 versionName >> $R/device.txt
# Skip Chrome's first-run screens so the app opens straight into the game.
adb shell am set-debug-app --persistent com.android.chrome
adb shell 'echo "_ --disable-fre --no-default-browser-check --no-first-run" > /data/local/tmp/chrome-command-line'
adb install -r android/test/turnwater-test.apk > $R/install.txt 2>&1
adb shell monkey -p com.wavecairn.turnwater -c android.intent.category.LAUNCHER 1
for t in 5 20 45 90; do
  sleep $(( t - ${last:-0} )); last=$t
  adb exec-out screencap -p > $R/shot_${t}s.png
done
adb shell dumpsys activity activities | grep -E 'mResumedActivity|topResumedActivity' > $R/activity.txt
adb logcat -d | grep -iE 'TWA|TrustedWeb|customtabs|chromium|turnwater|assetlinks|DigitalAssetLinks' | tail -300 > $R/logcat.txt
true
