import numpy as np

import umfive
from umfive.stash import _parse_cf_extra


def test_parse_cf_extra_below():
    assert _parse_cf_extra("below=690nm") == {"below": ["690", "nm"]}
    assert _parse_cf_extra("below_690nm") == {}


def test_below_gives_radiation_wavelength_coordinate():
    """STASH 1204 has a 'below=690nm' qualifier, on a surface field.

    The file contains a single 10x12 record whose value at (y, x) is
    12 * y + x, with a lookup header derived from the first record of
    test.pp by setting
    LBUSER4=1204, LBUSER5=0, LBVC=129, LBLEV=9999, LBSRCE=13081111,
    LBUSER7=1, LBROW=10, LBNPT=12, LBLREC=120 and LBNREC=120.

    """
    f = umfive.File("tests/data/below_radiation_wavelength.pp")
    v = f["UM_m01s01i204_vn1308"]
    assert v.shape == (1, 10, 12)
    assert v.DIMENSION_LIST == (
        ("time",),
        ("grid_latitude",),
        ("grid_longitude",),
    )
    assert (v[...] == np.arange(120, dtype="float32").reshape(1, 10, 12)).all()
    assert "radiation_wavelength" in v.attrs["coordinates"].split()

    rwl = f["radiation_wavelength"]
    assert rwl.attrs["units"] == "nm"
    assert rwl[...] == 690
    assert (f["radiation_wavelength_bounds"][...] == [0, 690]).all()
