import struct

import numpy as np

from crowd.anlz import detail, tags


def tag(name, body, head=24):
    return name + struct.pack(">II", head, 12 + len(body)) + body


def file(*parts):
    body = b"".join(parts)
    return b"PMAI" + struct.pack(">II", 28, 28 + len(body)) + b"\0" * 16 + body


def write(tmp_path):
    n = 150 * 20
    e = np.zeros((n, 3), np.uint8)
    e[:, 2] = np.where(np.arange(n) % 75 < 12, 120, 10)  # a kick twice a second, in the low band
    e[:, 1] = 30
    grid = b"".join(struct.pack(">HHI", i % 4 + 1, 12000, i * 500) for i in range(40))
    (tmp_path / "ANLZ0000.DAT").write_bytes(file(tag(b"PQTZ", b"\0" * 4 + struct.pack(">II", 0x80000, 40) + grid)))
    song = struct.pack(">HHHH", 0, 24, 3, 1) + b"\0" * 6 + struct.pack(">HHBB", 40, 0, 0, 0)
    for i, (beat, kind) in enumerate([(1, 1), (9, 2), (17, 5)]):
        song += struct.pack(">HHH", i + 1, beat, kind) + b"\0" * 18
    (tmp_path / "ANLZ0000.EXT").write_bytes(file(tag(b"PSSI", song, 32)))
    (tmp_path / "ANLZ0000.2EX").write_bytes(file(tag(b"PWV7", struct.pack(">III", 3, n, 0x960000) + e.tobytes())))
    return tmp_path / "ANLZ0000.DAT"


def test_detail(tmp_path):
    d = detail(write(tmp_path))
    assert d["rate"] == 75 and d["top"] == 31 and len(d["low"]) == len(d["mid"]) == 1500 and d["low"][0] == "O" and d["low"][20] < "7" and "6" < d["high"][10] < "=" and d["mid"][3] == "0"
    assert d["beats"][:3] == [0, 500, 1000] and d["ones"][:3] == [0, 2000, 4000]
    assert d["parts"] == [[0.0, "Intro"], [4.0, "Up"], [8.0, "Chorus"]]


def test_strange_files_are_left_alone(tmp_path):
    assert tags(b"nope") == {} and tags(b"PMAI" + struct.pack(">II", 28, 9) + b"\0" * 16 + b"PWV7" + struct.pack(">II", 24, 10 ** 9)) == {}
    (tmp_path / "x.DAT").write_bytes(b"")
    assert detail(tmp_path / "x.DAT") is None
