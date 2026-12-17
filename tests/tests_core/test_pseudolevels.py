import numpy as np

import umfive


def test_pseudolevels_and_vertical_levels():
    """Z and P are separate axes when both are present.

    tests/data/pseudolevels.pp has 8 records, each an 11x11 field
    whose value at (y, x) is 1000 * B + 11 * y + x, with a lookup
    header derived from the first record of test.pp:

    * STASH 2530, LBVC=8: pressure levels LBLEV=2 (BLEV=700) and
      LBLEV=1 (BLEV=850), each with pseudolevels LBUSER5=3, 1, 2. The
      B is 100 * LBLEV + LBUSER5, and the records are not in the order of
      the axes.

    * STASH 413, LBVC=129, LBLEV=9999: pseudolevels LBUSER5=5 and 7,
      with B = LBUSER5.

    """
    f = umfive.File("tests/data/pseudolevels.pp")
    names = {k: f[k] for k in f.data_variables}

    v = next(var for name, var in names.items() if "s02i530" in name)
    assert v.shape == (1, 2, 3, 11, 11)
    assert v.chunks == (1, 1, 1, 11, 11)

    # Pressure levels are in reverse order of LBLEV
    yx = np.arange(121, dtype="float32").reshape(11, 11)
    data = v[...]
    for zi, lblev in enumerate((2, 1)):
        for pi, p in enumerate((1, 2, 3)):
            assert (data[0, zi, pi] == 1000 * (100 * lblev + p) + yx).all()

    # The pseudolevel coordinate has the real LBUSER5 values
    p_ncvar = v.attrs["DIMENSION_LIST"][2][0]
    assert f[p_ncvar][...].tolist() == [1, 2, 3]

    # Pseudolevels without a vertical axis
    s = next(var for name, var in names.items() if "s00i413" in name)
    assert s.shape == (1, 2, 11, 11)
    assert s.chunks == (1, 1, 11, 11)
    assert f[s.attrs["DIMENSION_LIST"][1][0]][...].tolist() == [5, 7]
    data = s[...]
    for pi, p in enumerate((5, 7)):
        assert (data[0, pi] == 1000 * p + yx).all()


def test_pseudolevels_with_zeroth_level(tmp_path):
    """LBLEV=9999 is a Z level when other levels are also present.

    Set LBLEV=9999 (the zeroth level of rho-level fields) on the
    LBLEV=1 records of the STASH 2530 variable in
    tests/data/pseudolevels.pp. The Z axis must not be dropped.

    """
    from umfive.constants import INDEX_LBLEV

    src = "tests/data/pseudolevels.pp"
    f = umfive.File(src)
    v = next(f[k] for k in f.data_variables if "s02i530" in k)

    # The records are little-endian, with 4-byte words
    buf = bytearray(open(src, "rb").read())
    for rec in v.chunk_records:
        if rec.int_hdr[INDEX_LBLEV] == 1:
            offset = rec.header_offset + 4 * INDEX_LBLEV
            buf[offset : offset + 4] = np.int32(9999).tobytes()

    path = tmp_path / "zeroth_level.pp"
    path.write_bytes(bytes(buf))

    g = umfive.File(str(path))
    v = next(g[k] for k in g.data_variables if "s02i530" in k)
    assert v.shape == (1, 2, 3, 11, 11)

    # Level 2 is before the zeroth level on the reversed pressure axis
    yx = np.arange(121, dtype="float32").reshape(11, 11)
    data = v[...]
    for zi, b in enumerate((2, 1)):
        for pi, p in enumerate((1, 2, 3)):
            assert (data[0, zi, pi] == 1000 * (100 * b + p) + yx).all()


def test_irregular_grid_is_skipped_with_warning(tmp_path, caplog):
    """A variable whose records don't fill its T, Z, P grid is skipped.

    Hide one record of the STASH 2530 variable in
    tests/data/pseudolevels.pp, by giving it another STASH code. The
    other variables must still be read.

    """
    from umfive.constants import INDEX_LBLEV, INDEX_LBUSER4, INDEX_LBUSER5

    src = "tests/data/pseudolevels.pp"
    f = umfive.File(src)
    v = next(f[k] for k in f.data_variables if "s02i530" in k)

    buf = bytearray(open(src, "rb").read())
    for rec in v.chunk_records:
        if rec.int_hdr[INDEX_LBLEV] == 2 and rec.int_hdr[INDEX_LBUSER5] == 1:
            offset = rec.header_offset + 4 * INDEX_LBUSER4
            buf[offset : offset + 4] = np.int32(9999).tobytes()

    path = tmp_path / "irregular.pp"
    path.write_bytes(bytes(buf))

    with caplog.at_level("WARNING"):
        g = umfive.File(str(path))

    assert not any("s02i530" in k for k in g.data_variables)
    assert any("s00i413" in k for k in g.data_variables)
    assert "Skipping" in caplog.text
    assert "LBUSER4=2530" in caplog.text
    assert "5 lookup headers" in caplog.text


SRC = "tests/data/pseudolevels.pp"
YX = np.arange(121, dtype="float32").reshape(11, 11)


def _s02i530(f):
    return next(f[k] for k in f.data_variables if "s02i530" in k)


def test_pseudolevels_partial_reads_and_chunks():
    """Partial reads and chunk iteration work for 5-d data."""
    v = _s02i530(umfive.File(SRC))
    full = v[...]

    assert (v[0, 1, 2, 3:7, 2:5] == full[0, 1, 2, 3:7, 2:5]).all()
    assert (v[0, 1, 1:, 4] == full[0, 1, 1:, 4]).all()
    assert (v[:, :, 0] == full[:, :, 0]).all()
    assert v[0, 1, 2, 3, 4] == 1000 * (100 * 1 + 3) + YX[3, 4]

    # One chunk per (Z, P), in C order
    chunks = [tuple((s.start, s.stop) for s in c) for c in v.iter_chunks()]
    assert chunks == [
        ((0, 1), (z, z + 1), (p, p + 1), (0, 11), (0, 11))
        for z in range(2)
        for p in range(3)
    ]


def test_pseudolevels_multiple_times(tmp_path):
    """T, Z and P are not confused when there is more than one time.

    A second copy of the records is appended, with the year increased
    by one and 1000000 added to the data.

    """
    from umfive.constants import INDEX_LBYR, INDEX_LBYRD

    buf = bytearray(open(SRC, "rb").read())
    f = umfive.File(SRC)
    first = [rec for v in f.data_variables.values() for rec in v.chunk_records]
    copy = bytearray(buf)
    for rec in first:
        for i in (INDEX_LBYR, INDEX_LBYRD):
            offset = rec.header_offset + 4 * i
            year = int(np.frombuffer(copy[offset : offset + 4], "<i4")[0])
            copy[offset : offset + 4] = np.int32(year + 1).tobytes()

        start = rec.data_offset
        values = np.frombuffer(copy, "<f4", rec.disk_length // 4, start)
        values += np.float32(1000000)

    path = tmp_path / "two_times.pp"
    path.write_bytes(bytes(buf) + bytes(copy))

    g = umfive.File(str(path))
    v = _s02i530(g)
    assert v.shape == (2, 2, 3, 11, 11)
    assert v.chunks == (1, 1, 1, 11, 11)
    data = v[...]
    for ti in range(2):
        for zi, lblev in enumerate((2, 1)):
            for pi, p in enumerate((1, 2, 3)):
                expected = 1000 * (100 * lblev + p) + YX + ti * 1000000
                assert (data[ti, zi, pi] == expected).all()


def test_single_pseudolevel(tmp_path):
    """A single pseudolevel still has its own axis.

    Hide the LBUSER5=7 record of the STASH 413 variable in
    tests/data/pseudolevels.pp, by giving it another STASH code.

    """
    from umfive.constants import INDEX_LBUSER4, INDEX_LBUSER5

    f = umfive.File(SRC)
    s = next(f[k] for k in f.data_variables if "s00i413" in k)

    buf = bytearray(open(SRC, "rb").read())
    for rec in s.chunk_records:
        if rec.int_hdr[INDEX_LBUSER5] == 7:
            offset = rec.header_offset + 4 * INDEX_LBUSER4
            buf[offset : offset + 4] = np.int32(9999).tobytes()

    path = tmp_path / "single_pseudolevel.pp"
    path.write_bytes(bytes(buf))

    g = umfive.File(str(path))
    s = next(g[k] for k in g.data_variables if "s00i413" in k)
    assert s.shape == (1, 1, 11, 11)
    assert s.chunks == (1, 1, 11, 11)
    assert g[s.attrs["DIMENSION_LIST"][1][0]][...].tolist() == [5]
    assert (s[0, 0] == 1000 * 5 + YX).all()
