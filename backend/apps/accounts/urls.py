from django.urls import include, path
from rest_framework.routers import DefaultRouter
from rest_framework_simplejwt.views import TokenRefreshView

from apps.accounts.views import (
    ChangePasswordView,
    LoginView,
    LogoutView,
    MeView,
    MFASetupView,
    RBACMatrixView,
    RegisterView,
    RolePermissionPolicyViewSet,
    UserSessionViewSet,
    UserViewSet,
)

router = DefaultRouter()
router.register("users", UserViewSet, basename="user")
router.register("sessions", UserSessionViewSet, basename="user-session")
router.register("policies", RolePermissionPolicyViewSet, basename="role-policy")

urlpatterns = [
    path("register/", RegisterView.as_view(), name="auth-register"),
    path("login/", LoginView.as_view(), name="auth-login"),
    path("refresh/", TokenRefreshView.as_view(), name="auth-refresh"),
    path("logout/", LogoutView.as_view(), name="auth-logout"),
    path("me/", MeView.as_view(), name="auth-me"),
    path("change-password/", ChangePasswordView.as_view(), name="auth-change-password"),
    path("mfa/", MFASetupView.as_view(), name="auth-mfa"),
    path("rbac-matrix/", RBACMatrixView.as_view(), name="auth-rbac-matrix"),
    path("", include(router.urls)),
]
