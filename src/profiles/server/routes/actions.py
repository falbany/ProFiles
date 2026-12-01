"""Actions endpoints for OS launch, explorer reveal, and hash generation."""

from __future__ import annotations

import base64
import binascii
import hashlib
import logging
import time
from io import BytesIO
from types import ModuleType
from typing import TYPE_CHECKING

from fastapi import APIRouter, HTTPException, Request
from PIL import Image
from pydantic import BaseModel, ConfigDict, Field

from profiles.core import actions
from profiles.core.processing.file_metadata import FileMetadata, get_file_metadata
from profiles.core.telemetry import events
from profiles.core.telemetry.diagnostics import default_log_path
from profiles.server.state import ServerState
from profiles.utils.file_utils import open_file_explorer
from profiles.utils.network import get_username
from profiles.utils.path_utils import normalize_user_path

if TYPE_CHECKING:
    from zxingcpp import BarcodeFormat, BarcodeFormats

logger = logging.getLogger("profiles.server.actions")

# Telemetry logger — same module-level lookup as routes/scan.py: the
# "profiles" logger writes profiles.log (issue #268 §7 route-level events).
_LOGGER = logging.getLogger("profiles")

router = APIRouter(prefix="/api/actions", tags=["actions"])


class LaunchRequest(BaseModel):
    directory: str = ""
    filename: str = ""
    # Absolute scanned-row path (#262): wins over ``directory``/``filename``
    # — multi-path scans (#255) commit a config-group NAME as the active
    # directory echo, which no filesystem consumer can resolve.
    path: str | None = None
    release: str = ""
    args: str = ""


class PathRequest(BaseModel):
    file_path: str


class LaunchWithArgsRequest(BaseModel):
    file_path: str
    args: str = ""


@router.post("/open-folder")
async def open_folder(payload: PathRequest) -> dict:
    """Open folder in host file manager.

    The open runs inline through the utils helper (no core detour), so the
    EXTERNAL_OPENED event is emitted right here at the route — the same
    route-level emission precedent as ``routes/scan.py`` (issue #268 §7).
    """
    path = normalize_user_path(payload.file_path)
    target_dir = path if path.is_dir() else path.parent
    if not target_dir.exists():
        raise HTTPException(status_code=404, detail="Directory does not exist")
    success = open_file_explorer(str(target_dir))
    if success:
        events.external_opened(_LOGGER, kind="folder", path=str(target_dir), status="ok")
    else:
        events.external_opened(
            _LOGGER,
            kind="folder",
            path=str(target_dir),
            status="failed",
            reason="file manager open failed",
        )
    return {"success": success}


@router.post("/open-terminal")
async def open_terminal(payload: PathRequest) -> dict:
    """Open host terminal in file's directory."""
    path = normalize_user_path(payload.file_path)
    target_dir = path if path.is_dir() else path.parent
    if not target_dir.exists():
        raise HTTPException(status_code=404, detail="Directory does not exist")
    res = actions.open_terminal_in_directory(target_dir, logger=_LOGGER)
    return {
        "status": str(res.status.value) if hasattr(res.status, "value") else str(res.status),
        "message": res.message,
    }


@router.post("/launch-with-args")
async def launch_with_args(payload: LaunchWithArgsRequest) -> dict:
    """Launch file with explicit arguments."""
    path = normalize_user_path(payload.file_path)
    if not path.exists():
        raise HTTPException(status_code=404, detail="File does not exist")
    launched = actions.launch_file_with_args(path, payload.args)
    if not launched:
        raise HTTPException(status_code=400, detail=f"Failed to launch file: {path}")
    return {
        "status": "success",
        "message": f"Launched {path}",
    }


@router.post("/open-log")
async def open_log() -> dict:
    """Open log file in default application."""
    log_path = default_log_path()
    res = actions.open_log_file(log_path)
    return {
        "status": str(res.status.value) if hasattr(res.status, "value") else str(res.status),
        "message": res.message,
    }


@router.post("/open-config")
async def open_config(request: Request) -> dict:
    """Open the active configuration file in default application."""
    state: ServerState = request.app.state.server_state
    res = actions.open_config_file(state.active_config_path())
    return {
        "status": str(res.status.value) if hasattr(res.status, "value") else str(res.status),
        "message": res.message,
    }


class HashRequest(BaseModel):
    file_path: str
    algorithm: str = "md5"


@router.post("/launch")
async def launch_file(payload: LaunchRequest, request: Request) -> dict:
    """Launch selected program via OS association and workflow actions.

    ``path`` (the scanned row's absolute path, #262) wins over the legacy
    ``directory``/``filename`` pair — multi-path scans (#255) commit a
    config-group NAME as the active directory echo, which a filesystem
    consumer cannot resolve. Containment: a provided path must sit under
    one of the active selection's scan roots (the same roots the scan
    walked); the legacy pair keeps its historical shape.
    """
    state = getattr(request.app.state, "server_state", None)
    config = getattr(state, "config", None) if state else None
    logger = getattr(state, "logger", None) if state else None
    directory, filename = payload.directory, payload.filename
    if payload.path:
        target = normalize_user_path(payload.path)
        roots = state.scan_roots() if state else []
        if roots and not any(target.is_relative_to(root) for root in roots):
            raise HTTPException(
                status_code=400,
                detail=f"File is outside the scanned directories: {target}",
            )
        directory, filename = str(target.parent), target.name
    res = actions.launch_selected_file(
        directory=directory,
        filename=filename,
        release=payload.release,
        username=get_username(),
        args=payload.args,
        config=config,
        logger=logger,
    )
    if res.status != actions.ActionStatus.SUCCESS:
        raise HTTPException(status_code=400, detail=res.message)
    return {
        "status": str(res.status.value) if hasattr(res.status, "value") else str(res.status),
        "message": res.message,
        "path": str(res.path) if res.path else None,
    }


@router.post("/reveal")
async def reveal_file(payload: PathRequest) -> dict:
    """Reveal file in host file explorer."""
    path = normalize_user_path(payload.file_path)
    result = actions.reveal_in_file_manager(path, logger=_LOGGER)
    if result.status != actions.ActionStatus.SUCCESS:
        status_code = 404 if result.status == actions.ActionStatus.NOT_FOUND else 500
        raise HTTPException(status_code=status_code, detail=result.message)
    return {
        "status": str(result.status.value),
        "message": result.message,
        "path": str(result.path) if result.path else None,
    }


@router.post("/metadata")
async def file_metadata(payload: PathRequest) -> FileMetadata:
    """Return basic metadata for a file."""
    path = normalize_user_path(payload.file_path)
    if not path.exists():
        raise HTTPException(status_code=404, detail="File does not exist")
    try:
        return get_file_metadata(path)
    except OSError as exc:
        raise HTTPException(status_code=500, detail=f"Failed to read file metadata: {exc}") from exc


@router.post("/delete")
async def delete_file(payload: PathRequest) -> dict:
    """Delete a file after the client has obtained user confirmation."""
    path = normalize_user_path(payload.file_path)
    result = actions.clear_file(path)
    if result.status != actions.ActionStatus.SUCCESS:
        status_code = 404 if result.status == actions.ActionStatus.NOT_FOUND else 400
        raise HTTPException(status_code=status_code, detail=result.message)
    return {
        "status": str(result.status.value),
        "message": result.message,
        "path": str(result.path) if result.path else None,
    }


@router.post("/hash")
async def compute_hash(payload: HashRequest) -> dict:
    """Compute cryptographic hash of file.

    Emits HASH_COMPUTED (issue #268 §7): ``status="ok"`` with the measured
    ``duration_ms`` on success, ``status="failed"`` before the 500 when the
    read fails. The 404/400 pre-checks are client errors, not telemetry.
    """
    path = normalize_user_path(payload.file_path)
    if not path.exists() or not path.is_file():
        raise HTTPException(status_code=404, detail="File does not exist")

    algo = payload.algorithm.lower()
    if algo == "sha256":
        hasher = hashlib.sha256()
    elif algo == "md5":
        hasher = hashlib.md5()
    else:
        raise HTTPException(status_code=400, detail="Unsupported hash algorithm")

    started = time.perf_counter()
    try:
        with open(path, "rb") as f:
            for chunk in iter(lambda: f.read(65536), b""):
                hasher.update(chunk)
    except OSError as exc:
        events.hash_computed(
            _LOGGER, algorithm=algo, path=str(path), status="failed", error=str(exc)
        )
        raise HTTPException(status_code=500, detail="Error reading file") from exc
    duration_ms = (time.perf_counter() - started) * 1000

    events.hash_computed(
        _LOGGER, algorithm=algo, path=str(path), status="ok", duration_ms=duration_ms
    )
    return {"algorithm": algo, "hash": hasher.hexdigest()}


class BarcodeRequest(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    file_path: str | None = Field(default=None, alias="filePath")
    content: str | None = None


@router.post("/barcode")
async def generate_barcode(payload: BarcodeRequest):
    """Generate a QR code image encoding the file location as a ProFiles barcode payload.

    The QR content uses the structured ``key=value`` format that the ProFiles
    barcode scanner understands so the recipient can scan it directly into
    their instance.

    **Payload format (default):** ``dir=<parent>;filter=<filename>;scan=1``
    """
    import qrcode
    from qrcode import constants

    if payload.content:
        qr_content = payload.content
    elif payload.file_path:
        path = normalize_user_path(payload.file_path)
        if not path.exists():
            raise HTTPException(status_code=404, detail="File does not exist")

        # Build the barcode payload that the scanner can parse back
        if path.is_dir():
            dir_str = str(path)
            filename = ""
            ext = ""
        else:
            dir_str = str(path.parent)
            filename = path.name
            ext = path.suffix

        parts = [f"dir={dir_str}"]
        if filename:
            parts.append(f"filter={filename}")
        if ext:
            parts.append(f"ext={ext}")
        parts.append("scan=1")

        qr_content = ";".join(parts)
    else:
        raise HTTPException(status_code=400, detail="Missing file_path or content")

    qr = qrcode.QRCode(
        version=2,
        error_correction=constants.ERROR_CORRECT_M,
        box_size=10,
        border=4,
    )
    qr.add_data(qr_content)
    qr.make(fit=True)
    img = qr.make_image(fill_color="#0f172a", back_color="#ffffff")

    buf = BytesIO()
    # Positional: BaseImage.save names it ``kind``, PilImage.save ``format``.
    img.save(buf, "PNG")
    png_b64 = base64.b64encode(buf.getvalue()).decode("ascii")

    return {
        "image": f"data:image/png;base64,{png_b64}",
        "content": qr_content,
    }


class BarcodeDecodeRequest(BaseModel):
    # Camera frames arrive as ~25-35 KB of base64 (400x400 JPEG); the cap is a
    # generous abuse guard so oversized payloads fail fast instead of decoding.
    image_base64: str = Field(max_length=2_000_000)
    formats: list[str] | None = None


def _decode_base64_image(image_base64: str) -> bytes:
    """Decode a base64 image payload, tolerating an optional data-URL prefix."""
    if image_base64.startswith("data:"):
        _, _, image_base64 = image_base64.partition(",")
    try:
        return base64.b64decode(image_base64.strip(), validate=True)
    except (binascii.Error, ValueError) as exc:
        raise HTTPException(status_code=400, detail=f"Invalid base64 image payload: {exc}") from exc


def _load_frame_image(image_bytes: bytes) -> Image.Image:
    """Parse image bytes into an RGB PIL image for the decoder."""
    try:
        frame = Image.open(BytesIO(image_bytes))
        frame.load()
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Unsupported image payload: {exc}") from exc
    return frame if frame.mode == "RGB" else frame.convert("RGB")


def _resolve_decode_formats(
    zxingcpp: ModuleType, formats: list[str] | None
) -> BarcodeFormats | None:
    """Map client format names (BarcodeDetector style) to zxing-cpp formats.

    Unknown names are skipped; a request naming only unknown formats is
    rejected so a client typo cannot silently broaden the scan to all formats.
    """
    if not formats:
        return None
    parsed: list[BarcodeFormat] = []
    for name in formats:
        try:
            parsed.append(zxingcpp.barcode_format_from_str(name))
        except ValueError:
            events.degraded(
                logger,
                component="barcode",
                operation="format-request",
                error=f"unknown barcode format requested: {name}",
            )
    if not parsed:
        raise HTTPException(status_code=400, detail="No valid barcode formats in request")
    return zxingcpp.BarcodeFormats(parsed)


@router.post("/barcode/decode")
def decode_barcode(payload: BarcodeDecodeRequest) -> dict:
    """Decode a barcode from a base64-encoded camera frame with zxing-cpp.

    Fallback for webviews without the native BarcodeDetector API (desktop
    WebView2 / WebKitGTK shells): the client POSTs downscaled JPEG frames of
    its viewfinder at a modest rate; the server decodes them locally.

    Returns ``{"decoded": null}`` when no barcode is visible in the frame.
    """
    try:
        import zxingcpp
    except ImportError as exc:
        raise HTTPException(
            status_code=503,
            detail="Server-side barcode decoding is unavailable (zxing-cpp not installed)",
        ) from exc

    frame = _load_frame_image(_decode_base64_image(payload.image_base64))
    formats = _resolve_decode_formats(zxingcpp, payload.formats)

    try:
        barcodes = (
            zxingcpp.read_barcodes(frame, formats=formats)
            if formats
            else zxingcpp.read_barcodes(frame)
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Barcode decoding failed: {exc}") from exc

    if not barcodes:
        return {"decoded": None}
    barcode = barcodes[0]
    return {"decoded": barcode.text, "format": str(barcode.format)}


class ExportCsvRequest(BaseModel):
    content: str
    filename: str = ""


@router.post("/export-csv")
async def export_csv(payload: ExportCsvRequest) -> dict:
    """Save CSV export content to the user's Downloads directory.

    The desktop webview cannot perform browser downloads, so the server
    persists the file and reports the path back to the UI.
    """
    res = actions.save_csv_export(payload.content, payload.filename)
    return {
        "status": str(res.status.value),
        "message": res.message,
        "path": str(res.path) if res.path else None,
    }


class SaveImageRequest(BaseModel):
    image_base64: str = Field(max_length=8_000_000)
    filename: str = ""


@router.post("/save-image")
async def save_image(payload: SaveImageRequest) -> dict:
    """Save a generated image (e.g. a QR code PNG) to the user's Downloads
    directory.

    The desktop webview cannot perform browser downloads (an
    ``<a download>`` click is a no-op), so the server persists the decoded
    bytes and reports the path back to the UI — same mechanism as
    ``/export-csv`` (issue #31).
    """
    data = _decode_base64_image(payload.image_base64)
    res = actions.save_image_export(data, payload.filename)
    return {
        "status": str(res.status.value),
        "message": res.message,
        "path": str(res.path) if res.path else None,
    }
