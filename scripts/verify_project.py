#!/usr/bin/env python3
"""Check the packaged UI before a build or inside a built APK, with no dependencies."""
import argparse
import base64
import re
import hashlib
from pathlib import Path
import sys
import zipfile

ROOT = Path(__file__).resolve().parent.parent


def fail(message):
    print(f'ERRO: {message}', file=sys.stderr)
    raise SystemExit(1)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def main():
    parser = argparse.ArgumentParser(description='Confere o HTML e o asset do VITRA Player')
    parser.add_argument('--apk', type=Path, help='APK gerado pelo Gradle')
    args = parser.parse_args()
    source = ROOT / 'index.html'
    asset = ROOT / 'app/src/main/assets/index.html'
    if not source.is_file() or not asset.is_file():
        fail('index.html da raiz ou asset Android ausente')
    content = source.read_bytes()
    if len(content) < 100_000 or content != asset.read_bytes():
        fail('asset ausente, incompleto ou diferente do index.html da raiz')
    for marker in (b'LOGIN XTREAM CODES', b'data:image/jpeg;base64,', b'VitraAndroid'):
        if marker not in content:
            fail(f'marcador essencial ausente: {marker.decode()}')
    if content.count(b'data:image/jpeg;base64,') < 2:
        fail('o fundo ou o QR incorporado não foi encontrado')
    player_asset = ROOT / 'app/src/main/assets/primeon-player.html'
    player_match = re.search(rb"const primePage='([A-Za-z0-9+/=]+)'", content)
    if not player_asset.is_file() or not player_match or base64.b64decode(player_match.group(1)) != player_asset.read_bytes():
        fail('player incorporado ao HTML difere do player Android')
    splash_asset = ROOT / 'app/src/main/res/drawable-nodpi/vitra_splash.jpg'
    splash_match = re.search(rb'id="launch-splash"[^>]*><img src="data:image/jpeg;base64,([A-Za-z0-9+/=]+)"', content)
    if not splash_asset.is_file() or not splash_match or base64.b64decode(splash_match.group(1)) != splash_asset.read_bytes():
        fail('a imagem de splash incorporada difere do recurso Android')
    for name in ('vitra_icon.png', 'vitra_tv_banner.png'):
        if not (ROOT / 'app/src/main/res/drawable-nodpi' / name).is_file():
            fail(f'recurso visual ausente: {name}')
    wrapper = ROOT / 'gradle/wrapper/gradle-wrapper.jar'
    if not wrapper.is_file() or not zipfile.is_zipfile(wrapper):
        fail('Gradle Wrapper JAR ausente ou invalido')
    print(f'OK: HTML e asset idênticos ({len(content)} bytes; SHA-256 {digest(content)})')
    if args.apk:
        try:
            with zipfile.ZipFile(args.apk) as apk:
                packaged = apk.read('assets/index.html')
                packaged_player = apk.read('assets/primeon-player.html')
                for name in ('vitra_icon.png', 'vitra_tv_banner.png', 'vitra_splash.jpg'):
                    apk.read('res/drawable-nodpi-v4/' + name)
        except (OSError, KeyError, zipfile.BadZipFile) as exc:
            fail(f'APK inválido ou sem assets/index.html: {exc}')
        if packaged != content:
            fail('o HTML dentro do APK não corresponde ao HTML atualizado')
        if packaged_player != player_asset.read_bytes():
            fail('player dentro do APK não corresponde ao player incorporado')
        print(f'OK: HTML e player estão íntegros em {args.apk}')


if __name__ == '__main__':
    main()
