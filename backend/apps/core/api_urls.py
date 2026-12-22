from django.urls import path
from rest_framework.routers import DefaultRouter
from .views import (UserViewSet, FarmerViewSet, FarmViewSet, FieldViewSet, CropViewSet,
    CropCycleViewSet, SoilTestViewSet, InventoryItemViewSet, SupplierViewSet,
    EmployeeViewSet, HarvestViewSet, SaleViewSet, FinanceRecordViewSet)
from .auth_views import RegisterView, LoginView, LogoutView

router = DefaultRouter()
for prefix, view, name in (
    ('users',UserViewSet,'user'),('farmers',FarmerViewSet,'farmer'),('farms',FarmViewSet,'farm'),
    ('fields',FieldViewSet,'field'),('crops',CropViewSet,'crop'),('crop-cycles',CropCycleViewSet,'crop-cycle'),
    ('soil-tests',SoilTestViewSet,'soil-test'),('inventory',InventoryItemViewSet,'inventory'),
    ('suppliers',SupplierViewSet,'supplier'),('employees',EmployeeViewSet,'employee'),
    ('harvests',HarvestViewSet,'harvest'),('sales',SaleViewSet,'sale'),('finance',FinanceRecordViewSet,'finance')):
    router.register(prefix, view, basename=name)
urlpatterns = [path('auth/register/', RegisterView.as_view()), path('auth/login/', LoginView.as_view()),
               path('auth/logout/', LogoutView.as_view())] + router.urls
