"""
Writes T2B's camera data into rendered PNG files (no bpy needed).

A PNG file is a signature followed by a list of chunks. Each chunk is:
    4 bytes  length of the data (big-endian)
    4 bytes  chunk type, e.g. b"IHDR", b"IDAT", b"IEND"
    N bytes  data
    4 bytes  CRC-32 checksum of type + data
Text is stored in "iTXt" chunks (UTF-8 text with a keyword). T2B adds one
iTXt chunk with the keyword "t2b" holding a JSON block, just before the
final IEND chunk. Image viewers ignore it; the pixels are untouched.

Some web pipelines (image optimizers, CDNs) strip text chunks, so the same
JSON is also written to a sidecar file next to the image (name.json).
"""

import json
import os
import struct
import zlib

PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
METADATA_KEYWORD = "t2b"


def build_chunk(chunk_type, data):
    """:return: bytes of one complete PNG chunk (length, type, data, CRC)."""
    checksum = zlib.crc32(chunk_type + data) & 0xFFFFFFFF
    return struct.pack(">I", len(data)) + chunk_type + data + struct.pack(">I", checksum)


def build_itxt_data(keyword, text):
    """
    iTXt data layout: keyword, NUL, compression flag (0 = none),
    compression method (0), language tag + NUL (empty), translated
    keyword + NUL (empty), then the UTF-8 text.
    """
    return keyword.encode("latin-1") + b"\x00" + b"\x00\x00" + b"\x00" + b"\x00" + text.encode("utf-8")


def split_chunks(png_bytes):
    """
    :return: list of (chunk_type, data) in file order.
    :raises ValueError: if the bytes are not a PNG file.
    """
    if not png_bytes.startswith(PNG_SIGNATURE):
        raise ValueError("Not a PNG file")
    chunks = []
    position = len(PNG_SIGNATURE)
    while position < len(png_bytes):
        length = struct.unpack(">I", png_bytes[position:position + 4])[0]
        chunk_type = png_bytes[position + 4:position + 8]
        data = png_bytes[position + 8:position + 8 + length]
        chunks.append((chunk_type, data))
        position += 12 + length  # length + type + data + CRC
    return chunks


def add_text_chunk(png_path, keyword, text):
    """
    Inserts (or replaces) an iTXt chunk with the given keyword, just
    before IEND, and rewrites the file.
    """
    with open(png_path, "rb") as png_file:
        chunks = split_chunks(png_file.read())

    output = bytearray(PNG_SIGNATURE)
    for chunk_type, data in chunks:
        if chunk_type == b"iTXt" and data.startswith(keyword.encode("latin-1") + b"\x00"):
            continue  # an older entry with the same keyword is replaced
        if chunk_type == b"IEND":
            output += build_chunk(b"iTXt", build_itxt_data(keyword, text))
        output += build_chunk(chunk_type, data)

    with open(png_path, "wb") as png_file:
        png_file.write(output)


def read_text_chunks(png_path):
    """
    :return: {keyword: text} for every uncompressed iTXt chunk in the file
             (used to check the metadata; websites read it the same way).
    """
    with open(png_path, "rb") as png_file:
        chunks = split_chunks(png_file.read())
    texts = {}
    for chunk_type, data in chunks:
        if chunk_type != b"iTXt":
            continue
        keyword, rest = data.split(b"\x00", 1)
        compression_flag = rest[0]
        if compression_flag != 0:
            continue
        # skip compression flag + method, then language tag and translated keyword
        language_and_translated = rest[2:]
        language_tag, after_language = language_and_translated.split(b"\x00", 1)
        translated_keyword, text = after_language.split(b"\x00", 1)
        texts[keyword.decode("latin-1")] = text.decode("utf-8")
    return texts


def sidecar_path(png_path):
    """:return: "image.json" for "image.png"."""
    return os.path.splitext(png_path)[0] + ".json"


def embed_metadata(png_path, metadata):
    """
    Writes ``metadata`` (a JSON-serializable dict) into the PNG under the
    "t2b" keyword and into the sidecar .json file.
    """
    text = json.dumps({METADATA_KEYWORD: metadata}, separators=(",", ":"))
    add_text_chunk(png_path, METADATA_KEYWORD, text)
    with open(sidecar_path(png_path), "w", encoding="utf-8") as sidecar_file:
        json.dump({METADATA_KEYWORD: metadata}, sidecar_file, indent=2)
