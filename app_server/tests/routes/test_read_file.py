"""Files route: serve every image format LP and the browser both read, in any case (#164)."""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient


def _url(path: Path) -> str:
    return "/app/v0/files/" + str(path).lstrip("/")


@pytest.mark.parametrize(
    ("name", "content_type"),
    [
        ("img0001.png", "image/png"),
        ("img0001.PNG", "image/png"),
        ("img0001.jpg", "image/jpeg"),
        ("img0001.JPG", "image/jpeg"),
        ("img0001.jpeg", "image/jpeg"),
        ("img0001.webp", "image/webp"),
        ("img0001.avif", "image/avif"),
        ("img0001.bmp", "image/bmp"),
        ("img0001.gif", "image/gif"),
    ],
)
def test_read_file_serves_browser_images_in_any_case(
    client: TestClient, tmp_path: Path, name: str, content_type: str
):
    image = tmp_path / name
    image.write_bytes(b"image bytes")
    resp = client.get(_url(image))
    assert resp.status_code == 200
    assert resp.content == b"image bytes"
    assert resp.headers["content-type"] == content_type
    assert "cache-control" not in resp.headers


@pytest.mark.parametrize("name", ["img0001.tif", "img0001.TIFF", "img0001.jp2"])
def test_read_file_explains_formats_only_lp_reads(
    client: TestClient, tmp_path: Path, name: str
):
    image = tmp_path / name
    image.write_bytes(b"image bytes")
    resp = client.get(_url(image))
    assert resp.status_code == 403
    assert "train in Lightning Pose but cannot be shown" in resp.json()["detail"]


@pytest.mark.parametrize("name", ["id_rsa", "secrets.txt", "config.toml"])
def test_read_file_still_refuses_other_files(
    client: TestClient, tmp_path: Path, name: str
):
    path = tmp_path / name
    path.write_text("secret")
    resp = client.get(_url(path))
    assert resp.status_code == 403
    assert "File type not supported" in resp.json()["detail"]


def test_read_file_keeps_no_cache_for_data_files(client: TestClient, tmp_path: Path):
    csv = tmp_path / "CollectedData.csv"
    csv.write_text("a,b\n")
    resp = client.get(_url(csv))
    assert resp.status_code == 200
    assert resp.headers["cache-control"] == "no-cache"


def _low_contrast_png(path: Path) -> None:
    import cv2
    import numpy as np

    rng = np.random.default_rng(0)
    gray = (100 + rng.integers(0, 12, size=(64, 96))).astype(np.uint8)
    cv2.imwrite(str(path), cv2.merge((gray, gray, gray)))


def test_read_file_enhance_clahe_boosts_local_contrast(
    client: TestClient, tmp_path: Path
):
    import cv2
    import numpy as np

    image = tmp_path / "img0001.png"
    _low_contrast_png(image)
    resp = client.get(_url(image), params={"enhance": "clahe"})
    assert resp.status_code == 200
    assert resp.headers["content-type"] == "image/jpeg"
    out = cv2.imdecode(np.frombuffer(resp.content, np.uint8), cv2.IMREAD_COLOR)
    original = cv2.imread(str(image), cv2.IMREAD_COLOR)
    assert out.shape == original.shape
    assert out.std() > 2 * original.std()


def test_read_file_without_enhance_serves_original_bytes(
    client: TestClient, tmp_path: Path
):
    image = tmp_path / "img0001.png"
    _low_contrast_png(image)
    resp = client.get(_url(image))
    assert resp.content == image.read_bytes()


@pytest.mark.parametrize(
    ("name", "enhance"),
    [("img0001.png", "sharpen"), ("CollectedData.csv", "clahe")],
)
def test_read_file_rejects_unknown_or_non_image_enhancement(
    client: TestClient, tmp_path: Path, name: str, enhance: str
):
    path = tmp_path / name
    path.write_text("a,b\n")
    resp = client.get(_url(path), params={"enhance": enhance})
    assert resp.status_code == 400


def test_read_file_enhance_missing_image_is_404(client: TestClient, tmp_path: Path):
    resp = client.get(_url(tmp_path / "missing.png"), params={"enhance": "clahe"})
    assert resp.status_code == 404


def test_read_file_enhance_falls_back_when_opencv_cannot_decode(
    client: TestClient, tmp_path: Path
):
    image = tmp_path / "img0001.avif"
    image.write_bytes(b"image bytes")
    resp = client.get(_url(image), params={"enhance": "clahe"})
    assert resp.status_code == 200
    assert resp.content == b"image bytes"
