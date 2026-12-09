# umfive

## [Read the documentation](https://umfive.readthedocs.io)

`umfive` is a Python open source library for representing UK Met
Office PP, UM fields file, and UM dump datasets with CF-netCDF-like
structures that follow the API of
[pyfive](https://pyfive.readthedocs.io), an HDF5 reader.

The contents of a PP, UM fields file, or UM dump dataset are mapped to
a `umfive.File` object that follows the CF conventions in that it
contains data variables (`umfive.DataVariable` objects); dimensions
and coordinate variables (`umfive.DimensionScale` objects); and
auxiliary coordinate, domain ancillary, bounds, and grid mapping
variables (`umfive.Variable` objects).

32-bit and 64-bit PP, UM fields file, and UM dump datasets of any
endian-ness can be read.

2-d "slices" defined by a single lookup headers are always combined,
where possible, into fields with:

- **3-d data** (such as (time, latitude, longitude) dimensions)
- **4-d data** (such as (time, height, latitude, longitude) or (time,
  pseudolevel, latitude, longitude) dimensions)
- **5-d data** (such as (time, height, pseudolevel, latitude,
  longitude) dimensions)

## A simple example

The dataset
[test.pp](https://raw.githubusercontent.com/NCAS-CMS/umfive/main/tests/data/test.pp)
contains 15 lookup headers, for 3 different times and 5 different
heights, of the same physical variable. This is read with `umfive` as
a single data variable with 9 supporting metadata variables.

```python
>>> import umfive
>>> um = umfive.File('test.pp')  # Open the dataset
>>> print(um)  # Inspect the dataset contents
test.pp: <umfive.File: 1 data variable, 9 metadata variables>
    Data variables:
        UM_m01s15i201_vn405: <umfive.DataVariable: UM_m01s15i201_vn405, shape=(3, 5, 110, 106), dimensions=(time, air_pressure, grid_latitude, grid_longitude)>
    Metadata variables:
        time: <umfive.DimensionScale: time, shape=(3,)>
        bounds2: <umfive.DimensionScale: bounds2, size=2>
        time_bounds: <umfive.Variable: time_bounds, shape=(3, 2), dimensions=(time, bounds2)>
        air_pressure: <umfive.DimensionScale: air_pressure, shape=(5,)>
        grid_latitude: <umfive.DimensionScale: grid_latitude, shape=(110,)>
        grid_latitude_bounds: <umfive.Variable: grid_latitude_bounds, shape=(110, 2), dimensions=(grid_latitude, bounds2)>
        grid_longitude: <umfive.DimensionScale: grid_longitude, shape=(106,)>
        grid_longitude_bounds: <umfive.Variable: grid_longitude_bounds, shape=(106, 2), dimensions=(grid_longitude, bounds2)>
        rotated_latitude_longitude: <umfive.Variable: rotated_latitude_longitude, shape=(), dimensions=()>
>>> um['UM_m01s15i201_vn405'].attrs  # Get a variable's attributes
{'DIMENSION_LIST': (('time',),
                    ('air_pressure',),
                    ('grid_latitude',),
                    ('grid_longitude',)),
 '_FillValue': np.float32(-1.0737418e+09),
 'cell_methods': 'time: mean',
 'coordinates': 'time air_pressure grid_latitude grid_longitude',
 'grid_mapping': 'rotated_latitude_longitude',
 'lbcode': '101',
 'lbpack': '0',
 'lbproc': '128',
 'lbtim': '121',
 'lbvc': '8',
 'long_name': 'U COMPNT OF WIND ON PRESSURE LEVELS',
 'missing_value': np.float32(-1.0737418e+09),
 'runid': 'aaacf',
 'source': 'UM',
 'standard_name': 'eastward_wind',
 'stash_code': '15201',
 'submodel': '1',
 'um_identity': 'UM_m01s15i201_vn405',
 'um_stash_source': 'm01s15i201',
 'um_version': '4.5',
 'units': 'm s-1'}
>>> um['time'][...]  # Get a variable's data array
array([ 510.,  870., 1230.])
```

See the
[documentation](https://umfive.readthedocs.io/en/latest/quickstart.html)
for more information and examples.

## Practical expectation

If your code treats `umfive.File` as a `pyfive.File` object, common
analysis workflows should work, including chunk-level access (UM
records are treated as chunks).

## Authorship

Key authors of this package are:

- David Hassell (@davidhassell)
- Alan Iwi (@alaniwi)
- Bryan Lawrence (@bnlawrence)
