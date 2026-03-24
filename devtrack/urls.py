from django.urls import path, include
from issues import views

urlpatterns = [
    path("api/reporters/", views.reporters, name="reporters"),
    path("api/issues/",    views.issues,    name="issues"),
    path("api/issues", include("issues.urls")),
]
