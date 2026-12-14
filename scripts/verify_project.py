#!/usr/bin/env python3
"""Check the packaged UI before a build or inside a built APK, with no dependencies."""
import argparse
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
    wrapper = ROOT / 'gradle/wrapper/gradle-wrapper.jar'
    if not wrapper.is_file() or not zipfile.is_zipfile(wrapper):
        fail('Gradle Wrapper JAR ausente ou invalido')
    print(f'OK: HTML e asset idênticos ({len(content)} bytes; SHA-256 {digest(content)})')
    if args.apk:
        try:
            with zipfile.ZipFile(args.apk) as apk:
                packaged = apk.read('assets/index.html')
        except (OSError, KeyError, zipfile.BadZipFile) as exc:
            fail(f'APK inválido ou sem assets/index.html: {exc}')
        if packaged != content:
            fail('o HTML dentro do APK não corresponde ao HTML atualizado')
        print(f'OK: assets/index.html está íntegro em {args.apk}')


if __name__ == '__main__':
    main()
