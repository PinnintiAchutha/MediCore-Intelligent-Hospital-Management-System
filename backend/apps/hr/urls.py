from django.urls import include, path
from rest_framework.routers import DefaultRouter

from apps.hr.views import (
    AttendanceRecordViewSet,
    PayrollRunViewSet,
    PayslipViewSet,
    ShiftScheduleViewSet,
    StaffProfileViewSet,
)

router = DefaultRouter()
router.register("staff", StaffProfileViewSet, basename="staff-profile")
router.register("shifts", ShiftScheduleViewSet, basename="shift-schedule")
router.register("attendance", AttendanceRecordViewSet, basename="attendance-record")
router.register("payroll-runs", PayrollRunViewSet, basename="payroll-run")
router.register("payslips", PayslipViewSet, basename="payslip")

urlpatterns = [
    path("", include(router.urls)),
]
