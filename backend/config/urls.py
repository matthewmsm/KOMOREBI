from pathlib import Path
import mimetypes
from django.conf import settings
from django.contrib import admin
from django.http import FileResponse, Http404, HttpResponse
from django.urls import include, path, re_path

def _resolve_frontend_dist() -> Path:
    repo_root = Path(__file__).resolve().parent.parent.parent
    base = Path(settings.BASE_DIR).resolve()
    candidates = [
        repo_root / "frontend" / "dist",
        base / "frontend" / "dist",
        base.parent / "frontend" / "dist",
    ]
    for candidate in candidates:
        if (candidate / "index.html").is_file():
            return candidate.resolve()
    return candidates[0].resolve()

def serve_frontend(request, path: str = ""):
    dist_dir = _resolve_frontend_dist()
    index_file = dist_dir / "index.html"

    if not index_file.is_file():
        return HttpResponse(
            f"Frontend build not found at {dist_dir}. Run `npm run build` inside `frontend/`.",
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
            return FileResponse(
                open(target, "rb"),
                content_type=content_type or "application/octet-stream",
            )

    return FileResponse(
        open(index_file, "rb"),
        content_type="text/html; charset=utf-8",
    )

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/v1/", include("api.urls")),
    re_path(r"^(?!api/|admin/|static/).*$", serve_frontend),
]
