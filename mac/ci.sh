#!/bin/bash
# mac/ci.sh build|test, on a Mac of GitHub. What it says also goes to shots/build.txt, so that it can be read in the branch app-test.
cd "$(dirname "$0")/.."; mkdir -p shots; exec > >(tee -a shots/build.txt) 2>&1; set -e -x
if [ "$1" = build ]; then
  sw_vers; rustup target add x86_64-apple-darwin aarch64-apple-darwin; export MACOSX_DEPLOYMENT_TARGET=11.0
  mkdir -p windows/packs out real probe; cp packs/*.bin windows/packs/; cd windows
  for a in aarch64 x86_64; do cargo build --release --target $a-apple-darwin; done
  lipo -create -output ../vnp target/aarch64-apple-darwin/release/vietnamese-path target/x86_64-apple-darwin/release/vietnamese-path; lipo -info ../vnp
  H=$(rustc -vV | sed -n 's/^host: //p'); cargo build --release --target $H --features remote; cp target/$H/release/vietnamese-path ../vnp-test; cd ..
  bash mac/pack.sh vnp real "$PWD/out/Vietnamese-Path-Mac.dmg"; bash mac/pack.sh vnp-test probe
else
  hdiutil attach out/Vietnamese-Path-Mac.dmg -mountpoint /tmp/vnp-dmg; mkdir -p /tmp/apps; cp -R "/tmp/vnp-dmg/Vietnamese Path.app" /tmp/apps/; hdiutil detach /tmp/vnp-dmg
  VNPATH_TRY="/tmp/apps/Vietnamese Path.app/Contents/MacOS/vietnamese-path" python3 test/app_test.py mac shots "probe/Vietnamese Path.app/Contents/MacOS/vietnamese-path"
fi
