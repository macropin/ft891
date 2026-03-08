from pathlib import Path

INPUT  = "AH065_M_V0110.SFL"
OUTPUT = "ft891_v0110.bin"

FLASH_SIZE = 0x60000  # 384 KiB

# ------------------------------------------------------------
# Load SFL payload lines
# ------------------------------------------------------------
lines = [
    l for l in Path(INPUT).read_text().splitlines()
    if l and not l.startswith(";")
]

# ------------------------------------------------------------
# Base-78 alphabet (auto-detected)
# ------------------------------------------------------------
alphabet = sorted(set("".join(lines)))
BASE = len(alphabet)
VAL = {c: i for i, c in enumerate(alphabet)}

print(f"Detected Base-{BASE} alphabet:")
print("".join(alphabet))
print()

# ------------------------------------------------------------
# Base-N decoder (5 chars → 4 bytes)
# ------------------------------------------------------------
def decode_baseN(s: str) -> bytes:
    out = bytearray()
    i = 0
    while i < len(s):
        chunk = s[i:i+5]
        i += 5

        acc = 0
        for c in chunk:
            acc = acc * BASE + VAL[c]

        out.extend(acc.to_bytes(4, "big"))

    return bytes(out)

decoded = [decode_baseN(l) for l in lines]

# ------------------------------------------------------------
# Classify records
# ------------------------------------------------------------
records_36 = []
record_32  = None

for rec in decoded:
    if len(rec) == 36:
        records_36.append(rec)
    elif len(rec) == 32:
        record_32 = rec
    # 28-byte header and 8-byte EOF are ignored

print(f"36-byte data records : {len(records_36)}")
print(f"32-byte init record  : {'yes' if record_32 else 'no'}")
print()

# ------------------------------------------------------------
# Assemble flash image
# ------------------------------------------------------------
flash = bytearray()

# Initial 32-byte block (vector/config)
if record_32:
    flash.extend(record_32)

# Streamed flash rows (strip trailing CRC)
for rec in records_36:
    flash.extend(rec[:32])

# ------------------------------------------------------------
# Pad untouched flash with 0xFF
# ------------------------------------------------------------
if len(flash) > FLASH_SIZE:
    raise RuntimeError("Firmware stream exceeds flash size")

flash.extend(b"\xFF" * (FLASH_SIZE - len(flash)))

# ------------------------------------------------------------
# Write output
# ------------------------------------------------------------
Path(OUTPUT).write_bytes(flash)

print(f"Wrote {len(flash)} bytes → {OUTPUT}")

