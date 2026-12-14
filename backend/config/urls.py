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

def _find_frontend_dist() -> Path | None:
    roots = [
        Path(__file__).resolve().parent.parent.parent,
        Path(settings.BASE_DIR).resolve(),
        Path(settings.BASE_DIR).resolve().parent,
        Path.cwd().resolve(),
        Path.cwd().resolve().parent,
    ]
    checked = set()
    for root in roots:
        for base in [root, *root.parents[:3]]:
            if base in checked:
                continue
            checked.add(base)
            candidate = (base / "frontend" / "dist").resolve()
            if (candidate / "index.html").is_file() and (candidate / "assets").is_dir():
                return candidate
            # На случай если dist лежит прямо в корне
            alt = (base / "dist").resolve()
            if (alt / "index.html").is_file() and (alt / "assets").is_dir():
                return alt
    return None

def serve_frontend(request, path: str = ""):
    dist_dir = _find_frontend_dist()
    if dist_dir is None:
        return HttpResponse(
            f"Frontend dist with assets not found. cwd={Path.cwd()}, base_dir={settings.BASE_DIR}, file={Path(__file__).resolve()}",
            status=503,
            content_type="text/plain; charset=utf-8",
        )

    index_file = dist_dir / "index.html"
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

        # Если запросили несуществующий файл/ассет — не отдаём index.html вместо .js/.css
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
    re_path(r"^(?!api/|admin/|static/).*$", serve_frontend),
]
