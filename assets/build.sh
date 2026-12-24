#!/usr/bin/env bash
# 在统信 UOS / Debian 系机器上一键打包（优先 dpkg-deb，没有则退回纯 Python 打包）
#
#   bash assets/build.sh           # amd64 + arm64
#   bash assets/build.sh amd64     # 只打 amd64
set -e
cd "$(dirname "$0")"

VERSION=1.0.0
PKG=wifi-hotspot
APP_ROOT="app-root"
DIST_DIR="../dist"
ARCHS="$*"
[ -z "$ARCHS" ] && ARCHS="amd64 arm64"

if ! command -v dpkg-deb >/dev/null 2>&1; then
    echo "未找到 dpkg-deb，改用 scripts/build_deb.py"
    exec python3 ../scripts/build_deb.py $ARCHS
fi

mkdir -p "$DIST_DIR"
for ARCH in $ARCHS; do
    STAGE=$(mktemp -d)
    cp -a "$APP_ROOT/pkg/." "$STAGE/"
    mkdir -p "$STAGE/DEBIAN"
    SIZE=$(du -sk "$APP_ROOT/pkg" | cut -f1)
    sed -e "s/__ARCH__/$ARCH/" -e "s/__SIZE__/$SIZE/" "$APP_ROOT/deb/DEBIAN/control" > "$STAGE/DEBIAN/control"
    cp "$APP_ROOT/deb/DEBIAN/postinst" "$APP_ROOT/deb/DEBIAN/postrm" "$STAGE/DEBIAN/"
    chmod 755 "$STAGE/DEBIAN/postinst" "$STAGE/DEBIAN/postrm"
    chmod 755 "$STAGE/usr/bin/wifi-hotspot"
    dpkg-deb --build --root-owner-group "$STAGE" "$DIST_DIR/${PKG}_${VERSION}_${ARCH}.deb"
    rm -rf "$STAGE"
done
echo "完成，产物在 $DIST_DIR/"
