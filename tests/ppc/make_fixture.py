"""Produce a tiny big-endian ELF for XenonRecomp. It contains no game bytes."""
import struct
import sys
from pathlib import Path

TEXT_ADDRESS = 0x1000
TEXT_OFFSET = 0x100
# Register and address conventions are shared with runner.cpp. Function addresses
# are explicit so change the branch words and the TOML map together if moving code.
TEXT = (
    0x9421FFE0,  # 1000: stwu r1, -32(r1)
    0x7C0802A6,  # mflr r0
    0x90010018,  # stw r0, 24(r1)
    0x80600100,  # lwz r3, 0x100(0)
    0x39801044,  # li r12, 0x1044
    0x7D8903A6,  # mtctr r12
    0x4E800421,  # bctrl
    0x90600104,  # stw r3, 0x104(0)
    0x38600104,  # li r3, 0x104 (first compare address)
    0x38800108,  # li r4, 0x108 (second compare address)
    0x38A00004,  # li r5, 4 (byte count)
    0x48000021,  # 102c: bl 0x104c (fixture import thunk)
    0x9060010C,  # stw r3, 0x10c(0)
    0x80010018,  # lwz r0, 24(r1)
    0x7C0803A6,  # mtlr r0
    0x38210020,  # addi r1, r1, 32
    0x4E800020,  # blr
    0x38630007,  # 1044: addi r3, r3, 7
    0x4E800020,  # blr
    0x39802000,  # 104c: li r12, 0x2000 (synthetic import binding)
    0x7D8903A6,  # mtctr r12
    0x4E800420,  # bctr (tail call)
)


def make_elf() -> bytes:
    code = struct.pack(f">{len(TEXT)}I", *TEXT)
    strings = b"\0.text\0.pdata\0.shstrtab\0"
    strings_offset = TEXT_OFFSET + len(code)
    section_offset = (strings_offset + len(strings) + 3) & ~3
    ident = b"\x7fELF\x01\x02\x01" + bytes(9)
    # ELF32 PPC, big-endian, one PT_LOAD and four section headers.
    header = ident + struct.pack(">HHIIIIIHHHHHH", 2, 20, 1, TEXT_ADDRESS,
                                 52, section_offset, 0, 52, 32, 1, 40, 4, 3)
    load = struct.pack(">8I", 1, TEXT_OFFSET, TEXT_ADDRESS, TEXT_ADDRESS,
                       len(code), len(code), 5, 0x100)

    def section(name, kind, flags, addr, offset, size, align):
        return struct.pack(">10I", name, kind, flags, addr, offset, size, 0, 0, align, 0)

    return (header + load).ljust(TEXT_OFFSET, b"\0") + code + strings + (
        bytes(section_offset - strings_offset - len(strings)) + bytes(40)
        + section(1, 1, 6, TEXT_ADDRESS, TEXT_OFFSET, len(code), 4)
        # Required by the analyzer; explicit function extents stand in for unwind records.
        + section(7, 1, 2, TEXT_ADDRESS + len(code), strings_offset, 0, 4)
        + section(14, 3, 0, 0, strings_offset, len(strings), 1)
    )


if __name__ == "__main__":
    Path(sys.argv[1]).write_bytes(make_elf())
