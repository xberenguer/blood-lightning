"""Read only the two author-selected Langmuir records from Zenodo 8030739 v1."""

from hashlib import md5, sha256
from io import BytesIO
from pathlib import Path
from struct import pack, unpack_from
import sys
from zipfile import ZipFile
import zlib

ARCHIVE = Path(__file__).with_name("polarity_asymmetries_data.zip")
MD5 = "3566b7c633dfdbc49f0a6cf167623950"  # Zenodo
SHA256 = "c6f2bb8987ee53dd16277af4016001f5b1a7ce8a2dff40cf4442a95e25a19741"
PREFIX = "polarity_asymmetries_data/polarity_asymmetries_data/"
# Member, number of samples, number of I columns, MATLAB column (one-based).
FLASHES = {
    "2014-08-15": ("current_2014Aug15.mat", 238356, 3, 3),
    "2012-07-23": ("current_2012Jul23.mat", 138236, 1, 1),
}


def _matrix(mat, pos, name, rows, cols):
    """Decode this deposit's compressed, real, little-endian MAT v5 doubles."""
    kind, size = unpack_from("<II", mat, pos)
    end = pos + 8 + size  # miCOMPRESSED records have no alignment padding.
    if kind != 15 or end > len(mat):
        raise ValueError("Invalid compressed MAT record")
    raw = zlib.decompress(memoryview(mat)[pos + 8:end])
    nbytes = rows * cols * 8
    header = (
        pack("<II", 14, 48 + nbytes)        # miMATRIX
        + pack("<4I", 6, 8, 6, 0)           # real mxDOUBLE_CLASS
        + pack("<4I", 5, 8, rows, cols)     # 2-D dimensions
        + pack("<HH4s", 1, len(name), name) # short miINT8 name
        + pack("<II", 9, nbytes)            # miDOUBLE payload
    )
    if not raw.startswith(header) or len(raw) != len(header) + nbytes:
        raise ValueError(f"Unexpected MAT matrix for {name!r}")
    return memoryview(raw)[len(header):], end


def _vectors(mat, n, cols, column):
    if sys.byteorder != "little":
        raise RuntimeError("This reader requires a little-endian host")
    if mat[124:128] != b"\x00\x01IM" or not 1 <= column <= cols:
        raise ValueError("Unexpected MAT version, byte order or column")
    data, pos = _matrix(mat, 128, b"I", n, cols)
    times, end = _matrix(mat, pos, b"tI", 1, n)
    if end != len(mat):
        raise ValueError("Unexpected trailing MAT data")
    # MATLAB columns are contiguous. Expose only the requested column.
    start = (column - 1) * n * 8
    amps = bytes(data[start:start + n * 8])
    return times.cast("d"), memoryview(amps).cast("d")


def load_flash(date: str, archive: Path = ARCHIVE) -> tuple[memoryview, memoryview]:
    """Return (time_s, current_A) as full-length read-only binary64 vectors.

    date is '2014-08-15' or '2012-07-23'. No rectification, scaling, cropping,
    synthetic endpoint or time adjustment. Freeze scoring before using current.
    """
    member, n, cols, column = FLASHES[date]
    blob = archive.read_bytes()
    if (len(blob) != 7432402 or md5(blob, usedforsecurity=False).hexdigest() != MD5
            or sha256(blob).hexdigest() != SHA256):
        raise ValueError("Archive size or digest does not match Zenodo 8030739 v1")
    with ZipFile(BytesIO(blob)) as archive:
        mat = archive.read(PREFIX + member)  # Also verifies the ZIP member CRC.
    return _vectors(mat, n, cols, column)
