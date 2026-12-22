from rest_framework import serializers
from .models import User, Farmer, Farm, Field, Crop, CropCycle, SoilTest, InventoryItem, Supplier, Employee, Harvest, Sale, FinanceRecord

class ScopedSerializer(serializers.ModelSerializer):
    def admin(self):
        u=self.context['request'].user
        return u.is_staff or u.role=='admin'
    def can_farm(self, farm):
        u=self.context['request'].user
        return self.admin() or u.role=='officer' or farm.owner_id==u.pk or farm.manager_id==u.pk
    def check_farm(self, farm, name):
        if farm and not self.can_farm(farm): raise serializers.ValidationError({name:'You do not have access to this farm.'})
    def validate(self, attrs):
        attrs=super().validate(attrs)
        u=self.context['request'].user
        if 'manager' in attrs and not self.admin() and attrs['manager'] != getattr(self.instance, 'manager', None):
            raise serializers.ValidationError({'manager':'Only administrators may assign or change farm managers.'})
        if 'manager' in attrs and attrs['manager'] and attrs['manager'].role!='manager':
            raise serializers.ValidationError({'manager':'Assigned user must have the Farm Manager role.'})
        for key in ('farm',):
            farm=attrs.get(key, getattr(self.instance,key,None) if self.instance else None)
            if farm: self.check_farm(farm,key)
        field=attrs.get('field',getattr(self.instance,'field',None) if self.instance else None)
        if field: self.check_farm(field.farm,'field')
        cycle=attrs.get('cycle',getattr(self.instance,'cycle',None) if self.instance else None)
        if cycle: self.check_farm(cycle.field.farm,'cycle')
        harvest=attrs.get('harvest',getattr(self.instance,'harvest',None) if self.instance else None)
        if harvest: self.check_farm(harvest.cycle.field.farm,'harvest')
        supplier=attrs.get('supplier',getattr(self.instance,'supplier',None) if self.instance else None)
        if supplier and not self.admin() and supplier.owner_id!=u.pk:
            raise serializers.ValidationError({'supplier':'You do not have access to this supplier.'})
        farm=attrs.get('farm',getattr(self.instance,'farm',None) if self.instance else None)
        if self.Meta.model is FinanceRecord and farm and not self.can_farm(farm):
            raise serializers.ValidationError({'farm':'You do not have access to this farm.'})
        return attrs

class SafeUserSerializer(serializers.ModelSerializer):
    class Meta:
        model=User; fields=('id','username','first_name','last_name','email','role'); read_only_fields=fields
class FarmerSerializer(ScopedSerializer):
    class Meta:
        model=Farmer; fields=('id','user','phone','address','created_at'); read_only_fields=('id','created_at','user')
class FarmSerializer(ScopedSerializer):
    class Meta:
        model=Farm; fields=('id','owner','manager','name','location','area_hectares','created_at'); read_only_fields=('id','owner','created_at')
class FieldSerializer(ScopedSerializer):
    class Meta: model=Field; fields='__all__'; read_only_fields=('id',)
class CropSerializer(ScopedSerializer):
    class Meta: model=Crop; fields='__all__'; read_only_fields=('id',)
class CropCycleSerializer(ScopedSerializer):
    class Meta: model=CropCycle; fields='__all__'; read_only_fields=('id',)
    def validate(self,attrs):
        attrs=super().validate(attrs); planted=attrs.get('planted_on',getattr(self.instance,'planted_on',None)); expected=attrs.get('expected_harvest',getattr(self.instance,'expected_harvest',None))
        if expected and planted and expected<planted: raise serializers.ValidationError({'expected_harvest':'Expected harvest cannot precede planting.'})
        return attrs
class SoilTestSerializer(ScopedSerializer):
    class Meta: model=SoilTest; fields='__all__'; read_only_fields=('id','created_at')
class SupplierSerializer(ScopedSerializer):
    class Meta: model=Supplier; fields=('id','owner','name','contact','phone','email'); read_only_fields=('id','owner')
class InventoryItemSerializer(ScopedSerializer):
    class Meta: model=InventoryItem; fields=('id','owner','supplier','name','quantity','unit','unit_cost','created_at'); read_only_fields=('id','owner','created_at')
class EmployeeSerializer(ScopedSerializer):
    class Meta: model=Employee; fields='__all__'; read_only_fields=('id','created_at')
class HarvestSerializer(ScopedSerializer):
    class Meta: model=Harvest; fields='__all__'; read_only_fields=('id','created_at')
class SaleSerializer(ScopedSerializer):
    class Meta: model=Sale; fields='__all__'; read_only_fields=('id','created_at')
class FinanceRecordSerializer(ScopedSerializer):
    class Meta: model=FinanceRecord; fields=('id','owner','farm','kind','amount','date','description','created_at'); read_only_fields=('id','owner','created_at')
