#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Reempacota e REASSINA o VITRA-Player.apk diretamente (sem apktool / sem JDK):

  * mantem a ordem das 307 entradas ZIP, metodos de compressao, flags,
    atributos externos e o alinhamento de 4 bytes das entradas STORED
    (necessario para resources.arsc em Android 11+);
  * troca somente assets/index.html e assets/primeon-player.html pelos
    arquivos corrigidos (em apk_work/patched/assets);
  * remove a assinatura antiga (v1: MANIFEST.MF / *.SF / *.RSA; bloco v2/v3)
    e gera uma nova assinatura v1 (JAR) + v2 + v3;
  * REUTILIZA sempre a chave estavel em signing/vitra-release-key.p12,
    garantindo que cada build instala por cima da anterior como atualizacao
    (sem desinstalar e sem perder a sessao);
  * valida tudo ao final (digests v1, assinatura PKCS#7, digest de conteudo
    v2/v3 e assinaturas RSA).

A chave original (CN=VITRA Player Validation Release) nao esta disponivel:
apenas quem ainda tem o APK de fabrica instalado precisa desinstalar uma vez.
"""
import base64
import datetime
import hashlib
import os
import re
import struct
import sys
import zlib

from cryptography import x509
from cryptography.x509.oid import NameOID
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa, padding
from cryptography.hazmat.primitives.serialization import pkcs7, pkcs12

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ORIG = os.path.join(ROOT, "dropbox", "VITRA-Player.apk")
PATCHED_ASSETS = os.path.join(ROOT, "apk_work", "patched", "assets")
# Nome do release atual (a build anterior continua intacta no repositorio).
# Opcional: passe outro caminho/nome como primeiro argumento.
DEFAULT_RELEASE = "VITRA-Player-3.0.4-corrigido-v3.apk"
FINAL_APK = os.path.join(ROOT, sys.argv[1] if len(sys.argv) > 1 else DEFAULT_RELEASE)
SIGN_DIR = os.path.join(ROOT, "signing")

SIG_NAMES = {
    b"META-INF/MANIFEST.MF",
    b"META-INF/VITRA-TE.SF",
    b"META-INF/VITRA-TE.RSA",
}
ASSET_OVERRIDES = {
    b"assets/index.html": os.path.join(PATCHED_ASSETS, "index.html"),
    b"assets/primeon-player.html": os.path.join(PATCHED_ASSETS, "primeon-player.html"),
}
CHUNK = 1048576
V2_ALGO = 0x0103  # RSASSA-PKCS1-v1_5 with SHA256
V2_BLOCK_ID = 0x7109871A
MAGIC = b"APK Sig Block 42"


# ---------------------------------------------------------------------------
# parsing do ZIP original
# ---------------------------------------------------------------------------
def parse_original(data):
    eocd = data.rfind(b"PK\x05\x06")
    n = struct.unpack_from("<H", data, eocd + 10)[0]
    cd_size = struct.unpack_from("<I", data, eocd + 12)[0]
    cd_off = struct.unpack_from("<I", data, eocd + 16)[0]
    p = cd_off
    entries = []
    for _ in range(n):
        assert data[p : p + 4] == b"PK\x01\x02"
        (vmade, vneed, flags, method, mtime, mdate, crc, csize, usize,
         nlen, elen, clen, disk, iattr, eattr, loff) = struct.unpack_from(
            "<HHHHHHIIIHHHHHII", data, p + 4
        )
        name = data[p + 46 : p + 46 + nlen]
        cdextra = data[p + 46 + nlen : p + 46 + nlen + elen]
        # dados comprimidos (a partir do local header)
        ln, le = struct.unpack_from("<HH", data, loff + 26)
        doff = loff + 30 + ln + le
        raw = data[doff : doff + csize]
        assert flags & 0x8 == 0, "data descriptor inesperado"
        entries.append(dict(
            name=name, vmade=vmade, vneed=vneed, flags=flags, method=method,
            mtime=mtime, mdate=mdate, crc=crc, csize=csize, usize=usize,
            iattr=iattr, eattr=eattr, cdextra=cdextra, raw=raw,
        ))
        p += 46 + nlen + elen + clen
    assert p - cd_off == cd_size
    assert n == 307
    return entries


def uncompressed(e):
    if e["method"] == 0:
        return e["raw"]
    return zlib.decompress(e["raw"], -15)


def raw_deflate(b):
    c = zlib.compressobj(9, zlib.DEFLATED, -15)
    return c.compress(b) + c.flush()


# ---------------------------------------------------------------------------
# v1 (JAR) — MANIFEST.MF / .SF / .RSA
# ---------------------------------------------------------------------------
def b64(b):
    return base64.b64encode(b)


def make72(line):
    """Linha de manifest com quebra em 72 bytes (convencao java.util.jar)."""
    if len(line) <= 72:
        return line + b"\r\n"
    out = bytearray()
    out += line[:1]
    pos = 1
    while len(line) - pos > 72:
        out += line[pos : pos + 72]
        pos += 72
        out += b"\r\n "
    out += line[pos:]
    out += b"\r\n"
    return bytes(out)


def build_v1(entries, final_content, cert, key):
    # MANIFEST.MF
    manifest = bytearray(b"Manifest-Version: 1.0\r\n\r\n")
    named_sections = []
    for e in entries:
        nm = e["name"]
        if nm in SIG_NAMES:
            continue
        digest = b64(hashlib.sha256(final_content[nm]).digest())
        sec = make72(b"Name: " + nm) + b"SHA-256-Digest: " + digest + b"\r\n\r\n"
        manifest += sec
        named_sections.append((nm, sec))
    manifest = bytes(manifest)

    # .SF
    sf = bytearray()
    sf += b"Signature-Version: 1.0\r\n"
    sf += b"Created-By: 1.0 (Android)\r\n"
    sf += b"SHA-256-Digest-Manifest: " + b64(hashlib.sha256(manifest).digest()) + b"\r\n"
    sf += b"X-Android-APK-Signed: 2, 3\r\n\r\n"
    for nm, sec in named_sections:
        sf += make72(b"Name: " + nm)
        sf += b"SHA-256-Digest: " + b64(hashlib.sha256(sec).digest()) + b"\r\n\r\n"
    sf = bytes(sf)

    # .RSA (PKCS#7 detached, sem authenticated attributes — igual ao original)
    rsa_block = (
        pkcs7.PKCS7SignatureBuilder()
        .set_data(sf)
        .add_signer(cert, key, hashes.SHA256())
        .sign(
            serialization.Encoding.DER,
            [pkcs7.PKCS7Options.Binary,
             pkcs7.PKCS7Options.NoAttributes,
             pkcs7.PKCS7Options.DetachedSignature],
        )
    )
    return {
        b"META-INF/MANIFEST.MF": manifest,
        b"META-INF/VITRA-TE.SF": sf,
        b"META-INF/VITRA-TE.RSA": rsa_block,
    }


# ---------------------------------------------------------------------------
# construcao do ZIP (sem bloco de assinatura ainda)
# ---------------------------------------------------------------------------
def build_zip(entries, final_content):
    out = bytearray()
    local_offsets = []
    for e in entries:
        nm = e["name"]
        content = final_content[nm]
        if nm in ASSET_OVERRIDES or nm in SIG_NAMES:
            raw = raw_deflate(content) if e["method"] == 8 else content
            crc = zlib.crc32(content) & 0xFFFFFFFF
            csize, usize = len(raw), len(content)
            base_extra = b""
        else:
            raw = e["raw"]
            crc, csize, usize = e["crc"], e["csize"], e["usize"]
            base_extra = b""

        loff = len(out)
        local_offsets.append(loff)
        nlen = len(nm)
        if e["method"] == 0:
            # alinha o inicio dos dados a 4 bytes (zipalign)
            pad = (-(loff + 30 + nlen + len(base_extra))) % 4
            extra = base_extra + b"\x00" * pad
        else:
            extra = base_extra
        elen = len(extra)

        out += struct.pack(
            "<IHHHHHIIIHH",
            0x04034B50, e["vneed"], e["flags"], e["method"],
            e["mtime"], e["mdate"], crc, csize, usize, nlen, elen,
        )
        out += nm + extra + raw

    cd_off = len(out)
    cd = bytearray()
    for e, loff in zip(entries, local_offsets):
        nm = e["name"]
        if nm in ASSET_OVERRIDES or nm in SIG_NAMES:
            content = final_content[nm]
            raw = raw_deflate(content) if e["method"] == 8 else content
            crc = zlib.crc32(content) & 0xFFFFFFFF
            csize, usize = len(raw), len(content)
        else:
            crc, csize, usize = e["crc"], e["csize"], e["usize"]
        cd += struct.pack(
            "<IHHHHHHIIIHHHHHII",
            0x02014B50, e["vmade"], e["vneed"], e["flags"], e["method"],
            e["mtime"], e["mdate"], crc, csize, usize,
            len(nm), 0, 0, 0, e["iattr"], e["eattr"], loff,
        )
        cd += nm
    cd = bytes(cd)

    eocd = struct.pack(
        "<IHHHHIIH", 0x06054B50, 0, 0, len(entries), len(entries),
        len(cd), cd_off, 0,
    )
    return bytes(out), cd, eocd, cd_off


# ---------------------------------------------------------------------------
# APK Signature Scheme v2
# ---------------------------------------------------------------------------
def lp(b):
    return struct.pack("<I", len(b)) + b


def encode_seq(elements):
    body = b"".join(lp(x) for x in elements)
    return struct.pack("<I", len(body)) + body


def content_digest(sections):
    chunk_digests = []
    for sec in sections:
        mv = memoryview(sec)
        off = 0
        while off < len(mv):
            chunk = bytes(mv[off : off + CHUNK])
            chunk_digests.append(
                hashlib.sha256(b"\xa5" + struct.pack("<I", len(chunk)) + chunk).digest()
            )
            off += CHUNK
    return hashlib.sha256(
        b"\x5a" + struct.pack("<I", len(chunk_digests)) + b"".join(chunk_digests)
    ).digest()


def build_signing_block(local_section, cd, eocd_pre, sb_start, cert, key):
    """Gera bloco APK Signing Block com pares v2 (0x7109871a) e v3
    (0xf05368c0), tal como o APK original (v1 + v2 + v3)."""
    # EOCD usado no digest tem o campo "offset do CD" apontando para o inicio
    # do bloco de assinatura (sb_start), conforme a especificacao v2/v3.
    eocd_for_digest = bytearray(eocd_pre)
    struct.pack_into("<I", eocd_for_digest, 16, sb_start)
    digest = content_digest([local_section, cd, bytes(eocd_for_digest)])

    cert_der = cert.public_bytes(serialization.Encoding.DER)
    pubkey = key.public_key().public_bytes(
        serialization.Encoding.DER, serialization.PublicFormat.SubjectPublicKeyInfo
    )
    digest_elem = struct.pack("<I", V2_ALGO) + lp(digest)
    digests_seq = encode_seq([digest_elem])
    certs_seq = encode_seq([cert_der])

    # --- v2 ---------------------------------------------------------------
    # atributo 0xbeeff00d (stripping protection) = 3: avisa ao verificador v2
    # que existe tambem uma assinatura v3, impedindo downgrade para v2-only.
    strip_v3 = b"\x0d\xf0\xef\xbe" + struct.pack("<I", 3)
    v2_sd = digests_seq + certs_seq + encode_seq([strip_v3])
    # os tres APKs de referencia terminam o signedData v2 com um campo
    # length-prefixed vazio (4 bytes zero); apksigtool aceita (all(b == 0)).
    v2_sd += b"\x00\x00\x00\x00"
    v2_sig = key.sign(v2_sd, padding.PKCS1v15(), hashes.SHA256())
    v2_sigs = encode_seq([struct.pack("<I", V2_ALGO) + lp(v2_sig)])
    v2_signer = lp(v2_sd) + v2_sigs + lp(pubkey)
    v2_value = encode_seq([v2_signer])

    # --- v3 ---------------------------------------------------------------
    # signedData v3 = digests + certs + minSDK + maxSDK + attrs; o signer
    # repete minSDK/maxSDK fora do signedData. Faixa: API 24 .. INT_MAX.
    MIN_SDK, MAX_SDK = 24, 0x7FFFFFFF
    v3_sd = (digests_seq + certs_seq + struct.pack("<II", MIN_SDK, MAX_SDK)
             + encode_seq([]))
    v3_sig = key.sign(v3_sd, padding.PKCS1v15(), hashes.SHA256())
    v3_sigs = encode_seq([struct.pack("<I", V2_ALGO) + lp(v3_sig)])
    v3_signer = (lp(v3_sd) + struct.pack("<II", MIN_SDK, MAX_SDK)
                 + v3_sigs + lp(pubkey))
    v3_value = encode_seq([v3_signer])

    def pair(iid, value):
        return (struct.pack("<Q", 4 + len(value))
                + struct.pack("<I", iid) + value)

    pairs = pair(V2_BLOCK_ID, v2_value) + pair(0xF05368C0, v3_value)
    # VERITY_PADDING_BLOCK_ID: alinha o bloco inteiro a 4096 bytes, como o
    # apksigner fez no APK original (bloco de 4096 bytes).
    overhead = 8 + 8 + 16  # size + size + magic
    target = 4096
    pad_len = target - overhead - len(pairs) - 12
    if pad_len < 0:
        target = ((overhead + len(pairs) + 12 + 4095) // 4096) * 4096
        pad_len = target - overhead - len(pairs) - 12
    pairs += pair(0x42726577, b"\x00" * pad_len)

    size = len(pairs) + 24
    block = struct.pack("<Q", size) + pairs + struct.pack("<Q", size) + MAGIC
    assert len(block) == target, (len(block), target)
    info = dict(digest=digest, cert_der=cert_der, pubkey=pubkey,
                v2_sd=v2_sd, v3_sd=v3_sd, v2_sig=v2_sig, v3_sig=v3_sig)
    return block, info


# ---------------------------------------------------------------------------
# chave / certificado efemeros
# ---------------------------------------------------------------------------
KEYSTORE_PASSWORD = b"vitra2026"


def make_key_cert():
    """Reusa a chave efemera ja salva (para updates futuros manterem a
    assinatura); gera uma nova apenas na primeira execucao."""
    p12_path = os.path.join(SIGN_DIR, "vitra-release-key.p12")
    if os.path.exists(p12_path):
        k, c, _extra = pkcs12.load_key_and_certificates(
            open(p12_path, "rb").read(), KEYSTORE_PASSWORD
        )
        if k is not None and c is not None:
            print("reutilizando chave de assinatura existente:", p12_path)
            return k, c
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    name = x509.Name([
        x509.NameAttribute(NameOID.COMMON_NAME, u"VITRA Player Patched Release"),
        x509.NameAttribute(NameOID.ORGANIZATION_NAME, u"VITRA"),
        x509.NameAttribute(NameOID.COUNTRY_NAME, u"BR"),
    ])
    now = datetime.datetime.now(datetime.timezone.utc)
    cert = (
        x509.CertificateBuilder()
        .subject_name(name).issuer_name(name)
        .public_key(key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(now - datetime.timedelta(days=1))
        .not_valid_after(now + datetime.timedelta(days=365 * 27))
        .add_extension(x509.BasicConstraints(ca=False, path_length=None), critical=True)
        .add_extension(
            x509.KeyUsage(digital_signature=True, content_commitment=False,
                          key_encipherment=False, data_encipherment=False,
                          key_agreement=False, key_cert_sign=False,
                          crl_sign=False, encipher_only=False, decipher_only=False),
            critical=True,
        )
        .add_extension(x509.SubjectKeyIdentifier.from_public_key(key.public_key()), critical=False)
        .sign(key, hashes.SHA256())
    )
    return key, cert


def save_key_material(key, cert):
    os.makedirs(SIGN_DIR, exist_ok=True)
    p12_path = os.path.join(SIGN_DIR, "vitra-release-key.p12")
    if not os.path.exists(p12_path):
        p12 = pkcs12.serialize_key_and_certificates(
            b"vitrarelease", key, cert, None,
            serialization.BestAvailableEncryption(KEYSTORE_PASSWORD),
        )
        open(p12_path, "wb").write(p12)
    open(os.path.join(SIGN_DIR, "senha-keystore.txt"), "wb").write(
        b"keystore: vitra-release-key.p12\nalias: vitrarelease\nsenha: vitra2026\n"
    )
    open(os.path.join(SIGN_DIR, "certificado.pem"), "wb").write(
        cert.public_bytes(serialization.Encoding.PEM)
    )


# ---------------------------------------------------------------------------
# verificacao independente do APK final
# ---------------------------------------------------------------------------
def verify_final(apk, key, cert):
    print("\n== verificacao do APK final ==")
    eocd = apk.rfind(b"PK\x05\x06")
    n = struct.unpack_from("<H", apk, eocd + 10)[0]
    cd_size = struct.unpack_from("<I", apk, eocd + 12)[0]
    cd_off = struct.unpack_from("<I", apk, eocd + 16)[0]
    print("   entradas:", n, "| cd_off:", cd_off, "| tamanho:", len(apk))
    assert n == 307

    # localiza bloco de assinatura
    assert apk[cd_off - 16 : cd_off] == MAGIC
    sb_size = struct.unpack_from("<Q", apk, cd_off - 24)[0]
    sb_start = cd_off - sb_size - 8
    assert struct.unpack_from("<Q", apk, sb_start)[0] == sb_size
    print("   bloco de assinatura em", sb_start, "tamanho", cd_off - sb_start)

    # parseia pares
    p = sb_start + 8
    end = cd_off - 24
    pairs = {}
    while p < end:
        ln = struct.unpack_from("<Q", apk, p)[0]
        iid = struct.unpack_from("<I", apk, p + 8)[0]
        pairs[iid] = apk[p + 12 : p + 8 + ln]
        p += 8 + ln
    assert list(pairs.keys()) == [V2_BLOCK_ID, 0xF05368C0, 0x42726577], list(pairs.keys())
    assert all(b == 0 for b in pairs[0x42726577])

    def lps(b, o):
        l = struct.unpack_from("<I", b, o)[0]
        o += 4
        return b[o : o + l], o + l

    def pseq(s):
        items, q = [], 0
        while q < len(s):
            l = struct.unpack_from("<I", s, q)[0]
            q += 4
            items.append(s[q : q + l])
            q += l
        return items

    # digest de conteudo recalculado (identico para v2 e v3)
    sec1 = apk[0:sb_start]
    sec2 = apk[cd_off : cd_off + cd_size]
    e3 = bytearray(apk[eocd : eocd + 22])
    struct.pack_into("<I", e3, 16, sb_start)
    recomputed = content_digest([sec1, sec2, bytes(e3)])
    print("   digest de conteudo v2/v3: OK", recomputed.hex()[:16])

    expected_cert = cert.public_bytes(serialization.Encoding.DER)
    expected_pubkey = key.public_key().public_bytes(
        serialization.Encoding.DER, serialization.PublicFormat.SubjectPublicKeyInfo
    )

    def verify_scheme(value, label, is_v3):
        sseq, _ = lps(value, 0)
        signers = pseq(sseq)
        assert len(signers) == 1
        signer = signers[0]
        signed_data, o = lps(signer, 0)
        dseq, q = lps(signed_data, 0)
        cseq, q = lps(signed_data, q)
        if is_v3:
            assert struct.unpack_from("<II", signed_data, q) == (24, 0x7FFFFFFF)
            q += 8
        aseq, q = lps(signed_data, q)
        assert all(b == 0 for b in signed_data[q:])  # padding v2 / nada no v3
        digests, certs, attrs = pseq(dseq), pseq(cseq), pseq(aseq)
        assert struct.unpack_from("<I", digests[0], 0)[0] == V2_ALGO
        signed_digest, _ = lps(digests[0], 4)
        assert signed_digest == recomputed, "digest de conteudo %s nao confere" % label
        assert certs == [expected_cert]
        if is_v3:
            assert attrs == []
            assert struct.unpack_from("<II", signer, o) == (24, 0x7FFFFFFF)
            o += 8
        else:
            assert attrs == [b"\x0d\xf0\xef\xbe" + struct.pack("<I", 3)]
        sigs_seq, o = lps(signer, o)
        pubkey, o = lps(signer, o)
        assert all(b == 0 for b in signer[o:])
        assert pubkey == expected_pubkey
        sigs = pseq(sigs_seq)
        assert struct.unpack_from("<I", sigs[0], 0)[0] == V2_ALGO
        signature, _ = lps(sigs[0], 4)
        key.public_key().verify(
            signature, signed_data, padding.PKCS1v15(), hashes.SHA256()
        )
        print("   %s: signedData, certificado, chave e assinatura RSA: OK" % label)

    verify_scheme(pairs[V2_BLOCK_ID], "v2", False)
    verify_scheme(pairs[0xF05368C0], "v3", True)

    # v1: MANIFEST / SF / RSA
    import zipfile, io
    zf = zipfile.ZipFile(io.BytesIO(apk))
    manifest = zf.read("META-INF/MANIFEST.MF")
    sf = zf.read("META-INF/VITRA-TE.SF")
    rsab = zf.read("META-INF/VITRA-TE.RSA")
    key.public_key().verify(
        _extract_v1_sig(rsab), sf, padding.PKCS1v15(), hashes.SHA256()
    )
    print("   v1: assinatura PKCS#7 sobre .SF: OK")
    dm = re.search(br"SHA-256-Digest-Manifest: ([A-Za-z0-9+/=]+)", sf)
    assert dm.group(1) == b64(hashlib.sha256(manifest).digest())
    assert b"X-Android-APK-Signed: 2, 3\r\n" in sf
    # digests por secao do .SF (cada secao termina com CRLF CRLF)
    msecs = _manifest_sections(manifest)
    sfsecs = _manifest_sections(sf)  # _manifest_sections ja descarta a secao principal
    assert len(sfsecs) == len(msecs), (len(sfsecs), len(msecs))
    for msec, sfsec in zip(msecs, sfsecs):
        d = re.search(br"SHA-256-Digest: ([A-Za-z0-9+/=]+)", sfsec).group(1)
        assert d == b64(hashlib.sha256(msec).digest())
    # digests das entradas no MANIFEST
    checked = 0
    for msec in msecs:
        nm = re.search(br"Name: ([^\r\n]+)", msec).group(1)
        d = re.search(br"SHA-256-Digest: ([A-Za-z0-9+/=]+)", msec).group(1)
        assert d == b64(hashlib.sha256(zf.read(nm.decode())).digest()), nm
        checked += 1
    print("   v1: MANIFEST/.SF e %d digests de entradas: OK" % checked)
    print("   alinhamento 4-byte (entradas STORED):", _check_alignment(apk))
    assert _check_alignment(apk)

    # assets corrigidos presentes
    assert b"coverCandidate" in zf.read("assets/index.html")
    assert b"EPG (modo Canais)" in zf.read("assets/primeon-player.html")
    assert b'id="dim"' not in zf.read("assets/primeon-player.html")
    print("   assets corrigidos embutidos no APK: OK")
    print("VERIFICACAO COMPLETA: OK")


def _extract_v1_sig(rsab):
    """Extrai o encryptedDigest (OCTET STRING) do SignedData PKCS#7 DER."""
    from asn1crypto import cms
    info = cms.ContentInfo.load(rsab)
    signed = info["content"]
    signer = signed["signer_infos"][0]
    return signer["signature"].native


def _manifest_sections(manifest):
    secs, pos = [], 0
    # pula a secao principal
    i = manifest.find(b"\r\n\r\n")
    pos = i + 4
    while pos < len(manifest):
        j = manifest.find(b"\r\n\r\n", pos)
        if j < 0:
            break
        secs.append(manifest[pos : j + 4])
        pos = j + 4
    return secs


def _check_alignment(apk):
    eocd = apk.rfind(b"PK\x05\x06")
    n = struct.unpack_from("<H", apk, eocd + 10)[0]
    cd_off = struct.unpack_from("<I", apk, eocd + 16)[0]
    p, bad = cd_off, 0
    for _ in range(n):
        (_, _, _, method, _, _, _, _, _, nlen, elen, clen, _, _, _, loff) = struct.unpack_from(
            "<HHHHHHIIIHHHHHII", apk, p + 4
        )
        ln, le = struct.unpack_from("<HH", apk, loff + 26)
        doff = loff + 30 + ln + le
        if method == 0 and doff % 4:
            bad += 1
        p += 46 + nlen + elen + clen
    return bad == 0


def main():
    data = open(ORIG, "rb").read()
    entries = parse_original(data)
    print("entradas originais:", len(entries))

    # conteudo final (nao-comprimido) de cada entrada
    final_content = {e["name"]: uncompressed(e) for e in entries}
    for nm, path in ASSET_OVERRIDES.items():
        final_content[nm] = open(path, "rb").read()
        print("  override", nm.decode(), len(final_content[nm]), "bytes")

    key, cert = make_key_cert()
    save_key_material(key, cert)

    v1 = build_v1(entries, final_content, cert, key)
    for nm, b in v1.items():
        final_content[nm] = b
    print("v1: MANIFEST.MF %d / .SF %d / .RSA %d bytes" % (
        len(v1[b"META-INF/MANIFEST.MF"]),
        len(v1[b"META-INF/VITRA-TE.SF"]),
        len(v1[b"META-INF/VITRA-TE.RSA"]),
    ))

    local, cd, eocd_pre, cd_off = build_zip(entries, final_content)
    print("ZIP sem assinatura: local=%d cd=%d cd_off=%d" % (len(local), len(cd), cd_off))

    sb_start = cd_off
    block, _info = build_signing_block(
        local, cd, eocd_pre, sb_start, cert, key
    )
    final_cd_off = sb_start + len(block)
    eocd = bytearray(eocd_pre)
    struct.pack_into("<I", eocd, 16, final_cd_off)

    apk = local + block + cd + bytes(eocd)
    open(FINAL_APK, "wb").write(apk)
    print("APK final:", FINAL_APK, len(apk), "bytes")

    verify_final(apk, key, cert)


if __name__ == "__main__":
    main()
