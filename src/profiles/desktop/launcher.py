"""Desktop window launcher using pywebview."""

from __future__ import annotations

import logging
import sys
from collections.abc import Callable, Sequence
from pathlib import Path

import webview
from fastapi import HTTPException

from profiles.core.config.models import AppConfig
from profiles.core.telemetry import events
from profiles.desktop.lifecycle import BackgroundServer
from profiles.server.state import ServerState

logger = logging.getLogger("profiles.desktop.launcher")

# Selector and type encoding for WKUIDelegate's media-capture policy hook.
# The decisionHandler block is ``void (^)(WKPermissionDecision)`` — WKPermissionDecision
# is an NSInteger enum, hence ``v@?q`` for the block itself. PyObjC derives the
# block's call signature from this quoted sub-encoding; without it, calling the
# handler raises "cannot call block without a signature" and aborts the app.
_MEDIA_CAPTURE_SELECTOR = (
    b"webView:requestMediaCapturePermissionForOrigin:initiatedByFrame:type:decisionHandler:"
)
_MEDIA_CAPTURE_TYPESTR = b'v@:@@@Q@?"v@?q"'


def _configure_webview_permissions() -> None:
    """Grant camera and media capture permissions in embedded desktop webviews."""
    if sys.platform != "darwin":
        return

    try:
        import objc
        import WebKit
        from webview.platforms import cocoa

        def request_media_permission(  # pylint: disable=unused-argument
            self: object,
            webview_inst: object,
            origin: object,
            frame: object,
            capture_type: object,
            decision_handler: object,
        ) -> None:
            decision_handler(WebKit.WKPermissionDecisionGrant)  # type: ignore[attr-defined]

        delegate_cls = cocoa.BrowserView.BrowserDelegate
        objc.classAddMethod(
            delegate_cls,
            _MEDIA_CAPTURE_SELECTOR,
            objc.selector(  # pyright: ignore[reportAttributeAccessIssue] — untyped pyobjc
                request_media_permission,
                selector=_MEDIA_CAPTURE_SELECTOR,
                signature=_MEDIA_CAPTURE_TYPESTR,
            ),
        )
        events.trace(
            logger, component="webview", message="WKWebView media-capture auto-grant installed"
        )
    except Exception as exc:
        # Auto-grant is best-effort: without it WKWebView shows its own
        # permission prompt, so failing to install it is not fatal.
        events.degraded(
            logger,
            component="webview",
            operation="media-capture-grant",
            error=f"{type(exc).__name__}: {exc}",
        )


def _make_document_applier(state: ServerState) -> Callable[[Sequence[str]], None]:
    """Return the odoc callback applying double-clicked configs in-process.

    Shares :func:`apply_config_from_disk` with ``POST /api/instance/handoff``
    so a double-click landing on the running window is launch-equivalent,
    and buffers the same UI event the frontend toast poll renders
    (issue #188). Documents whose name is not a config name are skipped
    exactly like launch resolution skips them (issue #193): macOS also
    delivers the opened *folder* — or any non-config document — as an
    odoc path, and reporting it as a failed config apply produced a
    spurious failure toast while the launch had already resolved the
    folder's ``a.profiles``-style config. A rejected config-named file
    still degrades to a failure notification — the callback must never
    raise into the GUI event loop.
    """
    from profiles.core.config.io.yaml_io import is_config_file_name
    from profiles.server.routes.config import apply_config_from_disk

    def apply_documents(paths: Sequence[str]) -> None:
        for raw in paths:
            config_path = Path(raw).expanduser().resolve()
            if not is_config_file_name(config_path.name):
                # odoc-adjacent, not webview plumbing: the skipped item is a
                # document of the odoc stream (issue #193 skip rule).
                events.trace(
                    logger,
                    component="odoc",
                    message=f"Skipping non-config odoc document: {config_path}",
                )
                continue
            try:
                apply_config_from_disk(state, config_path)
            except HTTPException as exc:
                state.record_external_event(
                    kind="config_handoff_failed",
                    message=f"Could not apply '{config_path.name}': {exc.detail}",
                    config_applied=False,
                )
                continue
            state.record_external_event(
                kind="config_handoff",
                message=f"Configuration '{config_path.name}' applied from the double-clicked document",
                config_applied=True,
            )

    return apply_documents


def _install_open_document_handler(state: ServerState) -> None:
    """Route later double-click documents to the running instance (issue #188)."""
    from profiles.desktop.appkit_events import install_running_doc_handler

    install_running_doc_handler(_make_document_applier(state))


def launch_desktop_window(
    config: AppConfig,
    port: int = 8088,
    host: str = "127.0.0.1",
    debug: bool = False,
) -> None:
    """Start local server and open native PyWebView window.

    The background server is stopped whenever the window closes, including
    when startup fails, so no orphaned process is left listening.

    The window always opens on a *connectable* URL: when the server is
    bound to ``0.0.0.0`` (serve the LAN), that address is not routable in
    a browser, so the window uses the loopback address instead.
    """
    _configure_webview_permissions()
    server = BackgroundServer(config=config, host=host, port=port)

    window_title = f"ProFiles - {config.title}" if config.title else "ProFiles"
    webview_bind = "127.0.0.1" if host == "0.0.0.0" else host
    url = f"http://{webview_bind}:{server.port}"

    try:
        server.start()
        _install_open_document_handler(server.state)
        if host == "0.0.0.0":
            from profiles.utils.network import get_local_ip

            print("ProFiles web GUI running at:")
            print(f"  Local:   http://127.0.0.1:{server.port}")
            print(f"  Network: http://{get_local_ip()}:{server.port}")
        else:
            print("ProFiles web GUI running at:")
            print(f"  Local:   http://{host}:{server.port}")
        webview.create_window(
            title=window_title,
            url=url,
            width=1200,
            height=700,
            min_size=(1000, 500),
        )
        webview.start(debug=debug)
    finally:
        server.stop()
