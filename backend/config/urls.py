import mimetypes
from pathlib import Path

from django.conf import settings
from django.contrib import admin
from django.http import FileResponse, Http404, HttpResponse
from django.urls import include, path, re_path

mimetypes.add_type("application/javascript", ".js")
mimetypes.add_type("text/css", ".css")
mimetypes.add_type("image/svg+xml", ".svg")
mimetypes.add_type("image/png", ".png")
mimetypes.add_type("image/jpeg", ".jpg")
mimetypes.add_type("image/webp", ".webp")

def _resolve_frontend_dist() -> Path:
    here = Path(__file__).resolve()
    candidates = [
        here.parent.parent.parent / "frontend" / "dist",
        here.parent.parent / "frontend" / "dist",
        Path(settings.BASE_DIR).resolve() / "frontend" / "dist",
        Path(settings.BASE_DIR).resolve().parent / "frontend" / "dist",
        Path.cwd().resolve() / "frontend" / "dist",
        Path.cwd().resolve().parent / "frontend" / "dist",
    ]
    for candidate in candidates:
        resolved = candidate.resolve()
        if (resolved / "index.html").is_file():
            return resolved
    return candidates[0].resolve()

def serve_frontend(request, path: str = ""):
    dist_dir = _resolve_frontend_dist()
    index_file = dist_dir / "index.html"

    if not index_file.is_file():
        return HttpResponse(
            f"Frontend build not found at {dist_dir}.",
            status=503,
            content_type="text/plain; charset=utf-8",
        )

    clean_path = path.lstrip("/")
    if clean_path:
        target = (dist_dir / clean_path).resolve()
        try:
            target.relative_to(dist_dir)
        except ValueError:
            raise Http404()

        if target.is_file():
            content_type, _ = mimetypes.guess_type(str(target))
            if target.suffix == ".js":
                content_type = "application/javascript"
            elif target.suffix == ".css":
                content_type = "text/css"
            resp = FileResponse(
                open(target, "rb"),
                content_type=content_type or "application/octet-stream",
            )
            resp["Cache-Control"] = "no-cache"
            return resp

        if target.suffix in {".js", ".css", ".png", ".jpg", ".jpeg", ".webp", ".svg", ".ico", ".json", ".map"}:
            raise Http404()

    resp = FileResponse(
        open(index_file, "rb"),
        content_type="text/html; charset=utf-8",
    )
    resp["Cache-Control"] = "no-cache"
    return resp

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/v1/", include("api.urls")),
    re_path(r"^(?!api/|admin/|static/)(?P<path>.*)$", serve_frontend),
]
