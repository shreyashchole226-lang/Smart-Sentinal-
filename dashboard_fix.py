"""Fix encoding and broken symbols in simulate.html"""

path = 'dashboard/simulate.html'
with open(path, 'rb') as f:
    raw = f.read()

has_bom = raw[:3] == b"\xef\xbb\xbf"
print(f'File size: {len(raw)}, BOM: {has_bom}')

# Strip BOM and decode
if raw[:3] == b'\xef\xbb\xbf':
    text = raw[3:].decode('utf-8', errors='replace')
else:
    text = raw.decode('utf-8', errors='replace')

# Find broken replacement characters
import re
count = text.count('\ufffd')
print(f'Replacement chars (U+FFFD): {count}')

# The broken emojis are sequences like: 0xEF 0xBF 0xBD 0xC2 0xA0 0xEF 0xBF 0xBD 0x8F
# which corresponds to: <replacement_char><nbsp><replacement_char><0x8f>
# These come from: ⚠️ (U+26A0 U+FE0F) and 🕵️ (U+1F575 U+FE0F)
# We need to fix by looking at context

# Replace known broken patterns
replacements = [
    # Broken ⚠️ in preset button
    ('\ufffd\u00a0\ufffd\x8f Suspicious Pattern', '⚠️ Suspicious Pattern'),
    ('\ufffd\x8f Aliaga Case File', '🕵️ Aliaga Case File'),
    ('\ufffd\x8f Aliaga Case File Panel', '🕵️ Aliaga Case File Panel'),
    ('\ufffd\x8f Aliaga Case File Panel ', '🕵️ Aliaga Case File Panel '),
]

for bad, good in replacements:
    n = text.count(bad)
    if n:
        print(f'  Fixing {repr(bad)[:40]} -> {repr(good)}: {n}x')
        text = text.replace(bad, good)

# Also fix any remaining FFFD near context
# Let's just report what remains
remaining = []
for m in re.finditer(r'.{0,15}\ufffd.{0,15}', text):
    remaining.append(m.group())
if remaining:
    print(f'Remaining FFFD ({len(remaining)}):')
    for r in remaining[:20]:
        print(f'  {repr(r)}')

# Write back with proper UTF-8
with open(path, 'w', encoding='utf-8') as f:
    f.write(text)

print('Done writing fixed simulate.html')
