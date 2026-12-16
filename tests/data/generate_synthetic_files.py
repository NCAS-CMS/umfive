"""Generate synthetic datasets in tests/data."""

import csv
from pathlib import Path

import numpy as np

from umfive import constants as c

VERTICAL_LOOKUP = Path("fieldsfile_vertical_lookup.csv")
VERTICAL_INTS = ("LBVC", "LBRVC", "LBLEV", "LBUSER5")
VERTICAL_REALS = ("BLEV", "BRLEV", "BHLEV", "BHRLEV", "BRSVD1", "BRSVD2")
INT_INDICES = [getattr(c, f"INDEX_{word}") for word in VERTICAL_INTS]
REAL_INDICES = [getattr(c, f"INDEX_{word}") for word in VERTICAL_REALS]

# STASH code: (field code, rows)
FIELDS = {
    1: (8, 3),  # Surface pressure
    2: (56, 2),  # Wind on hybrid levels
    10: (95, 3),  # Specific humidity
    3217: (178, 3),  # Surface heat flux
    3238: (23, 3),  # Soil temperature
    15201: (56, 2),  # Wind on pressure levels
    16203: (16, 3),  # Temperature on pressure levels
}


def fieldsfile(path):
    """Write seven fields on a 3 by 4 grid and a staggered 2 by 4
    grid."""
    cols = 4
    with VERTICAL_LOOKUP.open(encoding="utf-8", newline="") as f:
        levels = [
            (
                int(row["stash_code"]),
                [int(row[word]) for word in VERTICAL_INTS],
                [float(row[word]) for word in VERTICAL_REALS],
            )
            for row in csv.DictReader(f)
        ]

    days = (1, 2)
    record_count = len(days) * len(levels)
    data_words = len(days) * sum(
        FIELDS[stash][1] * cols for stash, *_ in levels
    )
    # Fixed-length header pointers are one-based; LBEGIN is zero-based.
    fixed = np.full(256, -32768, dtype=">i8")
    fixed[:9] = (20, 1, 1, 0, 3, 0, 1, 2, 1)
    fixed[11] = 405
    lookup = len(fixed)
    start = lookup + record_count * c.N_HDR
    fixed[149:152] = (lookup + 1, c.N_HDR, record_count)
    fixed[159:161] = (start + 1, data_words)

    with path.open("wb") as f:
        fixed.tofile(f)
        offset = start
        for day, (stash, vertical_ints, vertical_reals) in (
            (day, level) for day in days for level in levels
        ):
            code, rows = FIELDS[stash]
            size = rows * cols
            ints = np.zeros(c.N_INT_HDR, dtype=">i8")
            ints[:6] = ints[6:12] = (2000, 1, day, 0, 0, day)
            ints[c.lbtim] = 1
            ints[c.lblrec] = ints[c.lbnrec] = size
            ints[c.lbcode] = 1
            ints[c.lbrow] = rows
            ints[c.lbnpt] = cols
            ints[c.lbrel] = 2
            ints[c.lbfc] = code
            ints[c.lbegin] = offset
            ints[INT_INDICES] = vertical_ints
            offset += size
            ints[c.lbsrce] = 4051111
            ints[c.lbuser1] = 1
            ints[c.lbuser4] = stash
            ints[c.lbuser7] = 1
            ints.tofile(f)

            reals = np.zeros(c.N_REAL_HDR, dtype=">f8")
            reals[REAL_INDICES] = vertical_reals
            reals[c.bplat] = 90
            reals[c.bzy] = -135 if rows == 2 else -180
            reals[c.bzx] = -45 if rows == 2 else -90
            reals[c.bdy] = reals[c.bdx] = 90
            reals[c.bmdi] = -1073741824
            reals[c.bmks] = 1
            reals.tofile(f)

        np.arange(data_words, dtype=">f8").tofile(f)


if __name__ == "__main__":
    fieldsfile(Path("fieldsfile.ff"))
