"""Make numeric chart literals Excel-compatible (12 significant digits).

The analysis CSVs remain unchanged. The maximum display rounding error is recorded.
"""
from pathlib import Path
import json, re, sys, zipfile
from decimal import Decimal

source, destination = map(Path, sys.argv[1:3])
maximum = Decimal(0)
count = 0
pattern = re.compile(rb'(<c:v>)([-+0-9.eE]+)(</c:v>)')

def numeric(match):
    global maximum, count
    old = Decimal(match[2].decode())
    if len(old.normalize().as_tuple().digits) <= 12:
        return match[0]
    new = Decimal(format(old, '.12g'))
    maximum = max(maximum, abs(old-new))
    count += 1
    return match[1] + str(new).encode() + match[3]

with zipfile.ZipFile(source) as src, zipfile.ZipFile(destination, 'w', zipfile.ZIP_DEFLATED) as dst:
    for info in src.infolist():
        data = src.read(info.filename)
        if '/charts/' in info.filename and info.filename.endswith('.xml'):
            data = pattern.sub(numeric, data)
        dst.writestr(info, data)
destination.with_suffix('.precision.json').write_text(json.dumps({
    'rounded_display_literals': count, 'significant_digits': 12,
    'maximum_absolute_rounding': str(maximum), 'analysis_csvs_modified': False
}, indent=2), encoding='utf-8')
