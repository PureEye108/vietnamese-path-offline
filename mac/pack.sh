#!/bin/bash
# mac/pack.sh <program> <folder for the .app> [out.dmg]: Vietnamese Path.app, signed only by itself (no paid Apple account), and the .dmg
set -e; cd "$(dirname "$0")/.."; V=$(grep -m1 '^version' windows/Cargo.toml | cut -d'"' -f2); A="$2/Vietnamese Path.app"; mkdir -p "$A/Contents/MacOS" "$A/Contents/Resources"
cp "$1" "$A/Contents/MacOS/vietnamese-path"; chmod 755 "$A/Contents/MacOS/vietnamese-path"
I=$(mktemp -d)/icon.iconset; mkdir -p "$I"; for s in 16 32 128 256 512; do sips -z $s $s mac/icon.png --out "$I/icon_${s}x$s.png" >/dev/null; [ $s = 512 ] || sips -z $((s*2)) $((s*2)) mac/icon.png --out "$I/icon_${s}x$s@2x.png" >/dev/null; done; iconutil -c icns "$I" -o "$A/Contents/Resources/icon.icns"
cat > "$A/Contents/Info.plist" <<T
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
<key>CFBundleIdentifier</key><string>art.pureeye.vietnamesepath</string>
<key>CFBundleName</key><string>Vietnamese Path</string>
<key>CFBundleDisplayName</key><string>Vietnamese Path</string>
<key>CFBundleExecutable</key><string>vietnamese-path</string>
<key>CFBundleIconFile</key><string>icon</string>
<key>CFBundlePackageType</key><string>APPL</string>
<key>CFBundleShortVersionString</key><string>$V</string>
<key>CFBundleVersion</key><string>$V</string>
<key>LSMinimumSystemVersion</key><string>11.0</string>
<key>LSApplicationCategoryType</key><string>public.app-category.education</string>
<key>NSHighResolutionCapable</key><true/>
<key>NSHumanReadableCopyright</key><string>© 2026 Phùng Quang Hưng, pureeye.art. Free for everyone, not for sale.</string>
<key>NSMicrophoneUsageDescription</key><string>So that you can record yourself and hear your tones.</string>
</dict></plist>
T
plutil -lint "$A/Contents/Info.plist"; codesign --force --deep -s - "$A"; codesign --verify --deep --strict "$A"
if [ -n "$3" ]; then S=$(mktemp -d); cp -R "$A" "$S/"; ln -s /Applications "$S/Applications"; hdiutil create -volname "Vietnamese Path" -srcfolder "$S" -ov -format UDZO "$3" >/dev/null; ls -l "$3"; fi
