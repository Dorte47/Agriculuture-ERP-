from django.db.models import Q
from rest_framework import viewsets
from rest_framework.permissions import IsAuthenticated
from .models import User, Farmer, Farm, Field, Crop, CropCycle, SoilTest, InventoryItem, Supplier, Employee, Harvest, Sale, FinanceRecord
from .serializers import (SafeUserSerializer, FarmerSerializer, FarmSerializer, FieldSerializer,
    CropSerializer, CropCycleSerializer, SoilTestSerializer, InventoryItemSerializer,
    SupplierSerializer, EmployeeSerializer, HarvestSerializer, SaleSerializer, FinanceRecordSerializer)
from .permissions import RolePermission

class AuthenticatedViewSet(viewsets.ModelViewSet):
    permission_classes = (IsAuthenticated, RolePermission)
    def is_admin(self): return self.request.user.is_staff or self.request.user.role == 'admin'
    def farms(self, qs, prefix=''):
        if self.is_admin() or self.request.user.role == 'officer': return qs
        user=self.request.user
        return qs.filter(Q(**{f'{prefix}owner':user}) | Q(**{f'{prefix}manager':user}))
    def scoped_user(self, qs, field='owner'):
        return qs if self.is_admin() or self.request.user.role == 'officer' else qs.filter(**{field:self.request.user})

class UserViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class=SafeUserSerializer; permission_classes=(IsAuthenticated,)
    def get_queryset(self): return User.objects.filter(pk=self.request.user.pk).order_by('pk')

class FarmerViewSet(AuthenticatedViewSet):
    serializer_class=FarmerSerializer
    def get_queryset(self): return (Farmer.objects.all() if self.is_admin() or self.request.user.role=='officer' else Farmer.objects.filter(user=self.request.user)).order_by('pk')
    def perform_create(self,serializer): serializer.save(user=self.request.user)
class FarmViewSet(AuthenticatedViewSet):
    serializer_class=FarmSerializer
    def get_queryset(self): return self.farms(Farm.objects.all()).order_by('pk')
    def perform_create(self,serializer): serializer.save(owner=self.request.user)
class FieldViewSet(AuthenticatedViewSet):
    serializer_class=FieldSerializer
    def get_queryset(self): return self.farms(Field.objects.select_related('farm'),'farm__').order_by('pk')
class CropViewSet(AuthenticatedViewSet):
    queryset=Crop.objects.all().order_by('pk'); serializer_class=CropSerializer
class CropCycleViewSet(AuthenticatedViewSet):
    serializer_class=CropCycleSerializer
    def get_queryset(self): return self.farms(CropCycle.objects.select_related('field__farm'),'field__farm__').order_by('pk')
class SoilTestViewSet(AuthenticatedViewSet):
    serializer_class=SoilTestSerializer
    def get_queryset(self): return self.farms(SoilTest.objects.select_related('field__farm'),'field__farm__').order_by('pk')
class InventoryItemViewSet(AuthenticatedViewSet):
    serializer_class=InventoryItemSerializer
    def get_queryset(self): return self.scoped_user(InventoryItem.objects.select_related('supplier')).order_by('pk')
    def perform_create(self,serializer): serializer.save(owner=self.request.user)
class SupplierViewSet(AuthenticatedViewSet):
    serializer_class=SupplierSerializer
    def get_queryset(self): return self.scoped_user(Supplier.objects.all()).order_by('pk')
    def perform_create(self,serializer): serializer.save(owner=self.request.user)
class EmployeeViewSet(AuthenticatedViewSet):
    serializer_class=EmployeeSerializer
    def get_queryset(self): return self.farms(Employee.objects.select_related('farm'),'farm__').order_by('pk')
class HarvestViewSet(AuthenticatedViewSet):
    serializer_class=HarvestSerializer
    def get_queryset(self): return self.farms(Harvest.objects.select_related('cycle__field__farm'),'cycle__field__farm__').order_by('pk')
class SaleViewSet(AuthenticatedViewSet):
    serializer_class=SaleSerializer
    def get_queryset(self): return self.farms(Sale.objects.select_related('harvest__cycle__field__farm'),'harvest__cycle__field__farm__').order_by('pk')
class FinanceRecordViewSet(AuthenticatedViewSet):
    serializer_class=FinanceRecordSerializer
    def get_queryset(self):
        qs=FinanceRecord.objects.select_related('farm')
        return (qs if self.is_admin() or self.request.user.role=='officer' else qs.filter(Q(owner=self.request.user)|Q(farm__owner=self.request.user)|Q(farm__manager=self.request.user))).order_by('pk').order_by('pk')
    def perform_create(self,serializer): serializer.save(owner=self.request.user)
