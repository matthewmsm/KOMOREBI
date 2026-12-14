from pathlib import Path
import mimetypes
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
        Path.cwd() / "frontend" / "dist",
        Path.cwd().parent / "frontend" / "dist",
    ]
    for candidate in candidates:
        resolved = candidate.resolve()
        if (resolved / "index.html").is_file():
            return resolved
    return candidates[0].resolve()

def _file_response(file_path: Path, content_type: str, served_by: str) -> FileResponse:
    resp = FileResponse(open(file_path, "rb"), content_type=content_type)
    resp["X-Served-By"] = served_by
    resp["Cache-Control"] = "no-cache"
    return resp

def serve_frontend(request, path: str = ""):
    dist_dir = _resolve_frontend_dist()
    index_file = dist_dir / "index.html"

    if not index_file.is_file():
        return HttpResponse(
            f"Frontend build not found. Checked dist_dir={dist_dir}, cwd={Path.cwd()}",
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
            return _file_response(
                target,
                content_type or "application/octet-stream",
                f"django-asset:{clean_path}",
            )

    return _file_response(
        index_file,
        "text/html; charset=utf-8",
        f"django-index:requested={clean_path or '/'}",
    )

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/v1/", include("api.urls")),
    re_path(r"^(?!api/|admin/|static/).*$", serve_frontend),
]
