"""Prepare the Lingering Grace icon and embed SceneBuilder output in a Windows DLL.

To rebuild the installed v136 variant, start from the v136 tag and apply
``distribution/patches/v136-lingering-grace.patch`` with ``git apply --unidiff-zero``.
Build native/Cargo.toml in release mode with TOWER_PRODUCT_VERSION=2.5.2.
Run ``prepare-art`` with art-source/lingering-grace-icon.png, then invoke the
updated SceneBuilder as ``<game-dir> <output> <base-assets> retry-item-icon <rgba>``.
The base assets must include regulation.bin and both high-resolution menu atlases.
Pass that output to ``embed`` and use the matching distribution/Tower-Loader.ps1.
"""

import argparse
import ctypes
import hashlib
import json
import shutil
import struct
import tempfile
from ctypes import wintypes
from pathlib import Path


RESOURCES = {
    65001: "regulation.bin",
    65002: "menu/hi/01_common.tpf.dcx",
    65003: "menu/hi/01_common.sblytbnd.dcx",
    65004: "locales/en-US/menu/hi/01_common.tpf.dcx",
    65005: "locales/en-US/menu/hi/01_common.sblytbnd.dcx",
}


def prepare_artwork(source, output):
    from PIL import Image

    with Image.open(source) as original:
        icon = original.convert("RGBA")
    icon.thumbnail((146, 146), Image.Resampling.LANCZOS)
    canvas = Image.new("RGBA", (160, 160))
    canvas.paste(icon, ((160 - icon.width) // 2, (160 - icon.height) // 2))
    if canvas.getchannel("A").getextrema() != (0, 255):
        raise ValueError("Expected an icon with opaque and transparent pixels")
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_bytes(canvas.tobytes())


def sha256(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest().upper()


def executable_section(path):
    with path.open("rb") as stream:
        stream.seek(60)
        pe_offset = struct.unpack("<I", stream.read(4))[0]
        stream.seek(pe_offset)
        if stream.read(4) != b"PE\0\0":
            raise ValueError(f"Invalid Windows DLL: {path}")
        _, count, _, _, _, optional_header_size, flags = struct.unpack("<HHIIIHH", stream.read(20))
        if not flags & 0x2000:
            raise ValueError(f"Expected a Windows DLL: {path}")
        stream.seek(optional_header_size, 1)
        for _ in range(count):
            section = struct.unpack("<8sIIIIIIHHI", stream.read(40))
            if section[0].rstrip(b"\0") == b".text":
                stream.seek(section[4])
                return hashlib.sha256(stream.read(section[3])).digest()
    raise ValueError(f"Missing executable section: {path}")


def write_resources(dll, manifest, assets):
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    begin = kernel.BeginUpdateResourceW
    begin.argtypes = [wintypes.LPCWSTR, wintypes.BOOL]
    begin.restype = wintypes.HANDLE
    write = kernel.UpdateResourceW
    write.argtypes = [wintypes.HANDLE, ctypes.c_void_p, ctypes.c_void_p, wintypes.WORD, ctypes.c_char_p, wintypes.DWORD]
    write.restype = wintypes.BOOL
    finish = kernel.EndUpdateResourceW
    finish.argtypes = [wintypes.HANDLE, wintypes.BOOL]
    finish.restype = wintypes.BOOL

    handle = begin(str(dll.resolve()), False)
    if not handle:
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        if not write(handle, 10, 65000, 0, manifest, len(manifest)):
            raise ctypes.WinError(ctypes.get_last_error())
        for resource_id, path in assets.items():
            data = path.read_bytes()
            if not write(handle, 10, resource_id, 0, data, len(data)):
                raise ctypes.WinError(ctypes.get_last_error())
    except BaseException:
        finish(handle, True)
        raise
    if not finish(handle, False):
        raise ctypes.WinError(ctypes.get_last_error())


def embed(dll, assets, base_regulation, output):
    if dll.resolve() == output.resolve():
        raise ValueError("Choose an output path separate from the original DLL")
    resources = {resource_id: assets / path for resource_id, path in RESOURCES.items()}
    manifest = json.dumps({
        "Version": 1,
        "BaseRegulation": sha256(base_regulation),
        "Hashes": {resource_id: sha256(path) for resource_id, path in resources.items()},
    }, separators=(",", ":")).encode("utf-8")
    code = executable_section(dll)
    output = output.resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="tower-icon-", dir=output.parent) as temporary:
        candidate = Path(temporary) / output.name
        shutil.copyfile(dll, candidate)
        write_resources(candidate, manifest, resources)
        if executable_section(candidate) != code:
            raise ValueError("Embedding resources changed the DLL's executable section")
        candidate.replace(output)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    prepare = commands.add_parser("prepare-art", help="convert the source PNG to 160 x 160 RGBA")
    prepare.add_argument("source", type=Path)
    prepare.add_argument("output", type=Path)
    package = commands.add_parser("embed", help="write the icon resource package into a copy of the DLL")
    package.add_argument("dll", type=Path)
    package.add_argument("assets", type=Path, help="output directory from SceneBuilder retry-item-icon")
    package.add_argument("base_regulation", type=Path, help="original regulation.bin from the same release")
    package.add_argument("output", type=Path)
    args = parser.parse_args()
    if args.command == "prepare-art":
        prepare_artwork(args.source, args.output)
    else:
        embed(args.dll, args.assets, args.base_regulation, args.output)
    print(args.output.resolve())


if __name__ == "__main__":
    main()
