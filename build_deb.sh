#!/usr/bin/env bash
set -euo pipefail

# Build script to assemble and package strong-term_1.0.0_all.deb for Ubuntu/Debian.

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PKG_NAME="strong-term"
PKG_VERSION="1.0.0"
ARCH="all"
BUILD_ROOT="${SCRIPT_DIR}/build/${PKG_NAME}_${PKG_VERSION}_${ARCH}"
DEB_OUT="${SCRIPT_DIR}/${PKG_NAME}_${PKG_VERSION}_${ARCH}.deb"

rm -rf "${BUILD_ROOT}"
mkdir -p \
    "${BUILD_ROOT}/DEBIAN" \
    "${BUILD_ROOT}/usr/bin" \
    "${BUILD_ROOT}/usr/share/strong-term" \
    "${BUILD_ROOT}/usr/share/applications" \
    "${BUILD_ROOT}/usr/share/icons/hicolor/scalable/apps" \
    "${BUILD_ROOT}/usr/share/doc/strong-term"

# Copy application files
cp "${SCRIPT_DIR}/src/strong_term.py" "${BUILD_ROOT}/usr/share/strong-term/"
cp "${SCRIPT_DIR}/src/renderer.py" "${BUILD_ROOT}/usr/share/strong-term/"
cp "${SCRIPT_DIR}/src/themes.py" "${BUILD_ROOT}/usr/share/strong-term/"
cp "${SCRIPT_DIR}/src/audio.py" "${BUILD_ROOT}/usr/share/strong-term/"
cp "${SCRIPT_DIR}/src/sb_helpers.sh" "${BUILD_ROOT}/usr/share/strong-term/"
chmod 0755 "${BUILD_ROOT}/usr/share/strong-term/strong_term.py"

mkdir -p "${BUILD_ROOT}/usr/share/strong-term/commands"
cp -r "${SCRIPT_DIR}/src/commands/"* "${BUILD_ROOT}/usr/share/strong-term/commands/"
chmod 0755 "${BUILD_ROOT}/usr/share/strong-term/commands/"*

# Copy sound and graphic assets into package
if [ -d "${SCRIPT_DIR}/resources" ]; then
    mkdir -p "${BUILD_ROOT}/usr/share/strong-term/resources"
    cp -r "${SCRIPT_DIR}/resources/"* "${BUILD_ROOT}/usr/share/strong-term/resources/"
fi

# Create /usr/bin/strong-term launcher using system Python3 (for PyGObject/APT packages)
cat << 'EOF' > "${BUILD_ROOT}/usr/bin/strong-term"
#!/bin/sh
exec /usr/bin/python3 /usr/share/strong-term/strong_term.py "$@"
EOF
chmod 0755 "${BUILD_ROOT}/usr/bin/strong-term"

# Desktop entry & SVG icon
cp "${SCRIPT_DIR}/data/strong-term.desktop" "${BUILD_ROOT}/usr/share/applications/"
cp "${SCRIPT_DIR}/data/strong-term.svg" "${BUILD_ROOT}/usr/share/icons/hicolor/scalable/apps/"

# Debian control metadata
cat << EOF > "${BUILD_ROOT}/DEBIAN/control"
Package: ${PKG_NAME}
Version: ${PKG_VERSION}
Section: x11
Priority: optional
Architecture: ${ARCH}
Depends: python3, python3-gi, python3-gi-cairo, python3-cairo, gir1.2-gtk-3.0, gir1.2-vte-2.91
Recommends: pulseaudio-utils | pipewire-bin | alsa-utils | sox
Maintainer: Strong Bad <strongbad@homestarrunner.local>
Homepage: https://homestarrunner.com
Description: Strong Bad Email Linux Terminal Emulator
 A fully functional VTE-based Linux terminal emulator styled after
 Strong Bad checking his email in Homestar Runner.
 .
 Features a floating retro CRT computer bezel (switchable between the
 Compy 386, Tandy 400, and Lappy 486) and an over-the-shoulder view
 of the back of Strong Bad's luchador mask head and animated boxing
 gloves that punch the keyboard as you type.
EOF

# Post-install script to refresh desktop and icon caches & register x-terminal-emulator alternative
cat << 'EOF' > "${BUILD_ROOT}/DEBIAN/postinst"
#!/bin/sh
set -e
if [ "$1" = "configure" ]; then
    if command -v update-desktop-database >/dev/null 2>&1; then
        update-desktop-database -q /usr/share/applications || true
    fi
    if command -v gtk-update-icon-cache >/dev/null 2>&1; then
        gtk-update-icon-cache -q -t -f /usr/share/icons/hicolor || true
    fi
    if command -v update-alternatives >/dev/null 2>&1; then
        update-alternatives --install /usr/bin/x-terminal-emulator \
            x-terminal-emulator /usr/bin/strong-term 20 || true
    fi
fi
exit 0
EOF
chmod 0755 "${BUILD_ROOT}/DEBIAN/postinst"

cat << 'EOF' > "${BUILD_ROOT}/DEBIAN/prerm"
#!/bin/sh
set -e
if [ "$1" = "remove" ]; then
    if command -v update-alternatives >/dev/null 2>&1; then
        update-alternatives --remove x-terminal-emulator /usr/bin/strong-term || true
    fi
fi
exit 0
EOF
chmod 0755 "${BUILD_ROOT}/DEBIAN/prerm"

# Copyright file
cat << 'EOF' > "${BUILD_ROOT}/usr/share/doc/strong-term/copyright"
Format: https://www.debian.org/doc/packaging-manuals/copyright-format/1.0/
Upstream-Name: strong-term

Files: *
Copyright: 2026 StrongTerm Contributors
License: MIT
EOF

# Fix permissions for dpkg-deb
find "${BUILD_ROOT}" -type d -exec chmod 0755 {} +

dpkg-deb --root-owner-group --build "${BUILD_ROOT}" "${DEB_OUT}"
echo "Built Debian package: ${DEB_OUT}"
