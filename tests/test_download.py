import hashlib

import pytest

from cashea_reco.load.download import ChecksumError, download_dataset


def _serve(tmp_path, payload: bytes) -> str:
    src = tmp_path / "remote.zip"
    src.write_bytes(payload)
    return src.as_uri()


def test_download_rejects_bad_checksum(tmp_path):
    url = _serve(tmp_path, b"not the dataset")
    dest = tmp_path / "data"
    with pytest.raises(ChecksumError):
        download_dataset(dest, url=url, sha256="0" * 64)
    assert not any(dest.glob("*")), "a file with a bad checksum must not stay on disk"


def test_download_accepts_matching_checksum_and_reuses_file(tmp_path):
    payload = b"dataset bytes"
    url = _serve(tmp_path, payload)
    digest = hashlib.sha256(payload).hexdigest()
    dest = tmp_path / "data"
    first = download_dataset(dest, url=url, sha256=digest)
    (tmp_path / "remote.zip").unlink()  # a second call must not need the network
    second = download_dataset(dest, url=url, sha256=digest)
    assert first == second and first.read_bytes() == payload
