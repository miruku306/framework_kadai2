
from django.urls import path, include
from rest_framework.routers import DefaultRouter

from .api import (
    EquipmentViewSet,
    MyLoanViewSet,
    CategoryViewSet,
    OverdueLoanViewSet,
)

from . import views

app_name = "equipment"

router = DefaultRouter()
router.register("equipment", EquipmentViewSet, basename="equipment")
router.register("my-loans", MyLoanViewSet, basename="my-loans")
router.register("categories", CategoryViewSet, basename="categories")
router.register("overdue-loans", OverdueLoanViewSet, basename="overdue-loans")

urlpatterns = [
    path("api/", include(router.urls)),

    path("", views.equipment_list, name="list"),
    path("new/", views.equipment_create, name="create"),
    path("<int:pk>/edit/", views.equipment_update, name="update"),
    path("<int:pk>/delete/", views.equipment_delete, name="delete"),
    path("<int:pk>/lend/", views.equipment_lend, name="lend"),
    path("<int:pk>/return/", views.equipment_return, name="return"),
    path("my/", views.my_loans, name="my_loans"),
    path("accounts/", include("rest_framework.urls")),
]
