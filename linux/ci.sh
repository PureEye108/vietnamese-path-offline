#!/bin/bash
# linux/ci.sh build|test|loop, on GitHub's Ubuntu 24.04. What it says also goes to shots/build.txt, so that it can be read in the branch app-test.
cd "$(dirname "$0")/.."; mkdir -p shots; exec > >(tee -a shots/build.txt) 2>&1; set -e -x
if [ "$1" = build ]; then
  sudo apt-get update -q; sudo apt-get install -y -q libwebkit2gtk-4.1-dev libgtk-3-dev xvfb imagemagick dbus-x11 pulseaudio python3-pip; pkg-config --modversion webkit2gtk-4.1; rustc --version
  mkdir -p windows/packs out; cp packs/*.bin windows/packs/; cd windows
  cargo build --release; cp target/release/vietnamese-path ../vnp; cargo build --release --features remote; cp target/release/vietnamese-path ../vnp-test; cd ..
  bash linux/pack.sh vnp out; dpkg-deb -I out/Vietnamese-Path-Linux.deb; sudo apt-get install -y -q ./out/Vietnamese-Path-Linux.deb
elif [ "$1" = loop ]; then
  sudo apt-get update -q; sudo apt-get install -y -q libwebkit2gtk-4.1-0 gstreamer1.0-plugins-base gstreamer1.0-plugins-good gstreamer1.0-plugins-bad gstreamer1.0-libav xvfb imagemagick dbus-x11 pulseaudio gdb; dpkg -s libwebkit2gtk-4.1-0 | grep Version; chmod +x vnp-test
  pulseaudio -D --exit-idle-time=-1 || true; pactl load-module module-null-sink || true
  dbus-run-session xvfb-run -a -s "-screen 0 1200x900x24" python3 test/loop.py linux shots vnp-test 15
else
  pulseaudio -D --exit-idle-time=-1 || true; pactl load-module module-null-sink || true
  VNPATH_TRY=/usr/bin/vietnamese-path dbus-run-session xvfb-run -a -s "-screen 0 1200x900x24" python3 test/app_test.py linux shots vnp-test
fi
