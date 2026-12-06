"""Which game of the PS2 trilogy this project is: the one place that names the original disc."""
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ISO_NAME = "Uchuu Senkan Yamato - Nijuu Ginga no Houkai (Japan).iso"   # Redump copy (CRC32 9D34D0EF)
ORIGINAL = os.path.join(ROOT, ISO_NAME)
BOOT = "SLPS_251.64"

# Archive number (slot in the program's file-name table: 100-byte slots at file offset 0x513110) -> DATA file.
ARCH = {0: "DATA00", 1: "DATA01", 2: "DATA02", 11: "DATA11", 20: "DATA20"}
ARCH.update({74 + i: "DATAC%02d" % i for i in range(1, 12)})       # story chapters c01-c11
ARCH.update({90: "DATAR01", 91: "DATAA01"})


def disc_dir(tag):
    """Folder of an archive on the disc: game 3's story archives live in \\DATAC, the rest in \\DATA."""
    return "DATAC" if tag.startswith("DATAC") else "DATA"


def disc_path(tag):
    """Path on the disc ("DATAC/DATAC01.DAT", or the program for tag "ELF")."""
    return BOOT if tag == "ELF" else "%s/%s.DAT" % (disc_dir(tag), tag)


def local_path(tag, root=ROOT):
    """The extracted copy in work/disc."""
    return os.path.join(root, "work", "disc", *disc_path(tag).split("/"))


# The disc is full (4.70 GB): KAME.INF (516 MB of filler, never read by the program) gives up sectors at its
# end for files that grow (tools/ps2/isopatch.py pad=). In our copy it is all zeros (see NOTES.md).
PAD = "KAME.INF"

# References no running script uses that overlap real files (leftovers in unreferenced space): ignored when a
# file must move. (archive, sector, count, name): DATA00 +0x5D8EC, just after vrm/rogo.vrm, names omake.dat at
# 674 (the real one is at 1671), which would pin title2.dat (675-785). Same in games 2 and 3 (shared DATA00).
STALE = {(0, 674, 124, "dat/omake.dat")}
