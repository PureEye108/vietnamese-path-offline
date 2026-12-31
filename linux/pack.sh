#!/bin/bash
# linux/pack.sh <program> <out folder>: the .deb for Ubuntu 24.04, Debian 13, Mint 22 and newer; older ones have a GStreamer with which the web process dies after a film. The system brings the web view and the decoders for films (Depends).
set -e; cd "$(dirname "$0")/.."; V=$(grep -m1 '^version' windows/Cargo.toml | cut -d'"' -f2); D=$(mktemp -d); mkdir -p "$2"
install -Dm755 "$1" "$D/usr/bin/vietnamese-path"; install -Dm644 mac/icon.png "$D/usr/share/icons/hicolor/512x512/apps/vietnamese-path.png"
mkdir -p "$D/usr/share/applications" "$D/DEBIAN"
cat > "$D/usr/share/applications/vietnamese-path.desktop" <<T
[Desktop Entry]
Type=Application
Name=Vietnamese Path
Comment=Learn Vietnamese, also without internet
Comment[vi]=Học tiếng Việt, cả khi không có mạng
Exec=vietnamese-path
Icon=vietnamese-path
Categories=Education;Languages;
StartupWMClass=vietnamese-path
T
cat > "$D/DEBIAN/control" <<T
Package: vietnamese-path
Version: $V
Architecture: amd64
Maintainer: Phùng Quang Hưng <PureEye108@users.noreply.github.com>
Installed-Size: $(du -sk "$D/usr" | cut -f1)
Depends: libwebkit2gtk-4.1-0 (>= 2.51), libgstreamer1.0-0 (>= 1.24), libgtk-3-0t64 | libgtk-3-0, gstreamer1.0-plugins-base, gstreamer1.0-plugins-good, gstreamer1.0-plugins-bad, gstreamer1.0-libav, xdg-utils
Section: education
Priority: optional
Homepage: https://vietnamese.pureeye.art
Description: Learn Vietnamese, also without internet
 Free course with 300 lessons, voices from Hanoi and Saigon, films and exams.
 Free for everyone, not for sale.
T
dpkg-deb --root-owner-group --build "$D" "$2/Vietnamese-Path-Linux.deb"
