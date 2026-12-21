"""Build ath12k board files with aligned, length-delimited fields for firmware tests."""
import struct

NAME = (b"bus=pci,vendor=17cb,device=1112,subsystem-vendor=105b,subsystem-device=e14f,"
        b"qmi-chip-id=33,qmi-board-id=255")


def field(tag, value):
    # Padding can be printable, including the byte after qmi-board-id=255.
    return struct.pack("<II", tag, len(value)) + value + b"m" * (-len(value) % 4)


def board2(*names, data=b"fixture"):
    record = b"".join(field(0, name) for name in names or (NAME,)) + field(1, data)
    return b"QCA-ATH12K-BOARD\0".ljust(20, b"\0") + field(0, record)
