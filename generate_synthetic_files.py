"""Generate synthetic datasets in tests/data without reading other fixtures."""

from pathlib import Path

import numpy as np

from umfive import constants as c

DATA = Path(__file__).resolve().parent / "tests" / "data"


def fieldsfile(path):
    """Write seven fields on a 3 by 4 grid and a staggered 2 by 4 grid."""
    cols = 4
    pressure = (
        10,
        30,
        50,
        100,
        150,
        200,
        250,
        300,
        400,
        500,
        600,
        700,
        850,
        950,
        1000,
    )
    hybrid = range(1, 12)
    # STASH code, field code, vertical coordinate, rows, levels
    fields = (
        (1, 8, 129, 3, (9999,)),  # Surface pressure
        (2, 56, 9, 2, hybrid),  # Wind on hybrid levels
        (10, 95, 9, 3, hybrid),  # Specific humidity
        (3217, 178, 9, 3, (9999,)),  # Surface heat flux
        (3238, 23, 6, 3, range(1, 5)),  # Soil temperature
        (15201, 56, 8, 2, pressure),  # Wind on pressure levels
        (16203, 16, 8, 3, pressure),  # Temperature on pressure levels
    )
    records = [
        (day, stash, code, vc, rows, level)
        for day in (1, 2)
        for stash, code, vc, rows, levels in fields
        for level in levels
    ]
    # Fixed-length header pointers are one-based; LBEGIN is zero-based.
    fixed = np.full(256, -32768, dtype=">i8")
    fixed[:9] = (20, 1, 1, 0, 3, 0, 1, 2, 1)
    fixed[11] = 405
    lookup = len(fixed)
    start = lookup + len(records) * c.N_HDR
    fixed[149:152] = (lookup + 1, c.N_HDR, len(records))
    fixed[159:161] = (start + 1, sum(r[4] * cols for r in records))

    with path.open("wb") as f:
        fixed.tofile(f)
        offset = start
        for day, stash, code, vc, rows, level in records:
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
            ints[c.lbvc] = vc
            ints[c.lbegin] = offset
            ints[c.lblev] = level
            offset += size
            ints[c.lbsrce] = 4051111
            ints[c.lbuser1] = 1
            ints[c.lbuser4] = stash
            ints[c.lbuser7] = 1
            ints.tofile(f)

            reals = np.zeros(c.N_REAL_HDR, dtype=">f8")
            if vc == 9:
                # Equally spaced sigma levels with bounds.
                midpoint = 1.0 if level == 9999 else (11.5 - level) / 11
                reals[c.blev] = midpoint
                reals[c.brlev] = min(1, midpoint + 0.5 / 11)
                reals[c.brsvd1] = midpoint - 0.5 / 11
            elif vc != 129:
                reals[c.blev] = level
            reals[c.bplat] = 90
            reals[c.bzy] = -135 if rows == 2 else -180
            reals[c.bzx] = -45 if rows == 2 else -90
            reals[c.bdy] = reals[c.bdx] = 90
            reals[c.bmdi] = -1073741824
            reals[c.bmks] = 1
            reals.tofile(f)

        np.arange(offset - start, dtype=">f8").tofile(f)


if __name__ == "__main__":
    fieldsfile(DATA / "fieldsfile.ff")
