from datetime import date
from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase
from rest_framework import status
from .models import Farm, Field, Crop, CropCycle, SoilTest, Supplier, InventoryItem, Employee, Harvest, Sale, FinanceRecord
from .serializers import InventoryItemSerializer

User = get_user_model()

class ApiCrudTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='apiuser', password='safe-password-1')
        self.client.force_authenticate(self.user)

    def test_user_profile_does_not_expose_password(self):
        response = self.client.get('/api/v1/users/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        item = response.data['results'][0]
        self.assertNotIn('password', item)

    def test_farm_crud_and_owner_is_server_assigned(self):
        response = self.client.post('/api/v1/farms/', {'name':'North','location':'Valley','area_hectares':'2.50'}, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        farm_id = response.data['id']
        self.assertEqual(Farm.objects.get(pk=farm_id).owner, self.user)
        self.assertEqual(self.client.get(f'/api/v1/farms/{farm_id}/').status_code, status.HTTP_200_OK)
        response = self.client.patch(f'/api/v1/farms/{farm_id}/', {'name':'North Farm'}, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['name'], 'North Farm')
        self.assertEqual(self.client.delete(f'/api/v1/farms/{farm_id}/').status_code, status.HTTP_204_NO_CONTENT)

    def test_field_creation_and_invalid_foreign_key(self):
        farm = Farm.objects.create(owner=self.user, name='Farm', location='Here', area_hectares='5.00')
        good = self.client.post('/api/v1/fields/', {'farm':farm.pk,'name':'A','area_hectares':'1.00'}, format='json')
        self.assertEqual(good.status_code, status.HTTP_201_CREATED)
        bad = self.client.post('/api/v1/fields/', {'farm':99999,'name':'B','area_hectares':'1'}, format='json')
        self.assertEqual(bad.status_code, status.HTTP_400_BAD_REQUEST)

    def test_negative_quantity_rejected(self):
        serializer = InventoryItemSerializer(data={'name':'Seed','quantity':'-1','unit':'kg','unit_cost':'2'})
        self.assertFalse(serializer.is_valid())
        self.assertIn('quantity', serializer.errors)

    def test_crop_crud(self):
        response = self.client.post('/api/v1/crops/', {'name':'Wheat','variety':'Spring'}, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        crop_id=response.data['id']
        self.assertEqual(self.client.get(f'/api/v1/crops/{crop_id}/').status_code, status.HTTP_200_OK)
        self.assertEqual(self.client.patch(f'/api/v1/crops/{crop_id}/', {'variety':'Winter'}, format='json').status_code, status.HTTP_200_OK)
        self.assertEqual(self.client.delete(f'/api/v1/crops/{crop_id}/').status_code, status.HTTP_204_NO_CONTENT)

class ApiAuthenticationTests(APITestCase):
    def test_business_api_requires_authentication(self):
        response = self.client.get('/api/v1/farms/')
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)


class AuthAndIsolationTests(APITestCase):
    def test_registration_creates_farmer_role_without_returning_password(self):
        response = self.client.post('/api/v1/auth/register/', {'username':'newfarmer','password':'StrongPass!93','email':'f@example.com'}, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertNotIn('password', response.data)
        self.assertEqual(User.objects.get(username='newfarmer').role, User.Role.FARMER)

    def test_login_returns_safe_profile(self):
        User.objects.create_user(username='loginuser', password='StrongPass!93')
        response = self.client.post('/api/v1/auth/login/', {'username':'loginuser','password':'StrongPass!93'}, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertNotIn('password', response.data)

    def test_farmer_cannot_view_other_users_farm(self):
        first = User.objects.create_user(username='owner1', password='x')
        second = User.objects.create_user(username='owner2', password='x')
        farm = Farm.objects.create(owner=first, name='Private', location='A', area_hectares='1.00')
        self.client.force_authenticate(second)
        self.assertEqual(self.client.get('/api/v1/farms/').data['count'], 0)
        self.assertEqual(self.client.get(f'/api/v1/farms/{farm.pk}/').status_code, status.HTTP_404_NOT_FOUND)


class RoleSecurityTests(APITestCase):
    endpoints=['farmers','farms','fields','crops','crop-cycles','soil-tests','inventory','suppliers','employees','harvests','sales','finance']
    def user(self,role,name): return User.objects.create_user(username=name,password='StrongPass!93',role=role)
    def test_role_matrix_reads_all_modules(self):
        for role in ('admin','manager','farmer','employee','officer'):
            self.client.force_authenticate(self.user(role,'r_'+role))
            for endpoint in self.endpoints:
                response=self.client.get(f'/api/v1/{endpoint}/')
                self.assertEqual(response.status_code,403 if role=='employee' else 200,(role,endpoint))
    def test_role_matrix_writes(self):
        for role in ('admin','manager','farmer','employee','officer'):
            self.client.force_authenticate(self.user(role,'w_'+role))
            response=self.client.post('/api/v1/crops/',{'name':'Crop '+role},format='json')
            self.assertEqual(response.status_code,201 if role in ('admin','manager','farmer') else 403,(role,response.data))
    def test_related_farm_tampering_and_manager_assignment(self):
        owner=self.user('farmer','scope_owner'); intruder=self.user('farmer','scope_intruder'); manager=self.user('manager','scope_manager')
        farm=Farm.objects.create(owner=owner,manager=manager,name='Private',location='X',area_hectares='1')
        self.client.force_authenticate(intruder)
        self.assertEqual(self.client.get(f'/api/v1/farms/{farm.pk}/').status_code,404)
        self.assertEqual(self.client.post('/api/v1/fields/',{'farm':farm.pk,'name':'X','area_hectares':'1'},format='json').status_code,400)
        self.client.force_authenticate(manager)
        self.assertIn(self.client.patch(f'/api/v1/farms/{farm.pk}/',{'manager':intruder.pk},format='json').status_code,(400,403))
        self.assertEqual(self.client.get(f'/api/v1/farms/{farm.pk}/').status_code,200)


class IncrementalSecurityTests(APITestCase):
    def test_unknown_role_is_denied(self):
        user=User.objects.create_user(username='unknownrole',password='test-pass',role='unknown')
        self.client.force_authenticate(user)
        self.assertEqual(self.client.get('/api/v1/farms/').status_code,status.HTTP_403_FORBIDDEN)
        self.assertEqual(self.client.post('/api/v1/crops/',{'name':'Unknown Role Crop'},format='json').status_code,status.HTTP_403_FORBIDDEN)

    def test_officer_cannot_update_or_delete_farm(self):
        owner=User.objects.create_user(username='officer_test_owner',password='test-pass',role='farmer')
        officer=User.objects.create_user(username='officer_test_user',password='test-pass',role='officer')
        farm=Farm.objects.create(owner=owner,name='Officer Read Only',location='North',area_hectares='1.00')
        self.client.force_authenticate(officer)
        self.assertEqual(self.client.get(f'/api/v1/farms/{farm.pk}/').status_code,status.HTTP_200_OK)
        self.assertEqual(self.client.patch(f'/api/v1/farms/{farm.pk}/',{'name':'Tampered'},format='json').status_code,status.HTTP_403_FORBIDDEN)
        self.assertEqual(self.client.put(f'/api/v1/farms/{farm.pk}/',{'name':'Tampered','location':'North','area_hectares':'1'},format='json').status_code,status.HTTP_403_FORBIDDEN)
        self.assertEqual(self.client.delete(f'/api/v1/farms/{farm.pk}/').status_code,status.HTTP_403_FORBIDDEN)
        farm.refresh_from_db()
        self.assertEqual(farm.name,'Officer Read Only')

    def test_farm_owner_cannot_change_owner_with_put_or_patch(self):
        owner=User.objects.create_user(username='owner_change_user',password='test-pass',role='farmer')
        other=User.objects.create_user(username='other_owner_user',password='test-pass',role='farmer')
        farm=Farm.objects.create(owner=owner,name='Protected Owner',location='South',area_hectares='2.00')
        self.client.force_authenticate(owner)
        patch=self.client.patch(f'/api/v1/farms/{farm.pk}/',{'owner':other.pk,'name':'Safe'},format='json')
        put=self.client.put(f'/api/v1/farms/{farm.pk}/',{'owner':other.pk,'manager':'','name':'Protected Owner','location':'South','area_hectares':'2.00'},format='json')
        self.assertEqual(patch.status_code,status.HTTP_200_OK)
        self.assertEqual(put.status_code,status.HTTP_200_OK)
        farm.refresh_from_db()
        self.assertEqual(farm.owner_id,owner.pk)


class ForeignKeySecurityTests(APITestCase):
    def setUp(self):
        self.owner=User.objects.create_user(username='fk_owner',password='test-pass',role='farmer')
        self.other=User.objects.create_user(username='fk_other',password='test-pass',role='farmer')
        self.farm=Farm.objects.create(owner=self.owner,name='Owned',location='A',area_hectares='10')
        self.other_farm=Farm.objects.create(owner=self.other,name='Other',location='B',area_hectares='10')
        self.field=Field.objects.create(farm=self.farm,name='F1',area_hectares='2')
        self.other_field=Field.objects.create(farm=self.other_farm,name='F2',area_hectares='2')
        self.crop=Crop.objects.create(name='FK Crop')
        self.cycle=CropCycle.objects.create(field=self.field,crop=self.crop,planted_on='2026-01-01')
        self.other_cycle=CropCycle.objects.create(field=self.other_field,crop=self.crop,planted_on='2026-01-01')
        self.harvest=Harvest.objects.create(cycle=self.cycle,harvested_on='2026-05-01',quantity='10')
        self.other_harvest=Harvest.objects.create(cycle=self.other_cycle,harvested_on='2026-05-01',quantity='10')
        self.supplier=Supplier.objects.create(owner=self.owner,name='Mine')
        self.other_supplier=Supplier.objects.create(owner=self.other,name='Theirs')
        self.client.force_authenticate(self.owner)

    def test_foreign_farm_relationships_rejected_and_owned_accepted(self):
        cases=[
          ('fields',{'farm':self.other_farm.pk,'name':'X','area_hectares':'1'},{'farm':self.farm.pk,'name':'X','area_hectares':'1'}),
          ('crop-cycles',{'field':self.other_field.pk,'crop':self.crop.pk,'planted_on':'2026-01-01'},{'field':self.field.pk,'crop':self.crop.pk,'planted_on':'2026-01-01'}),
          ('soil-tests',{'field':self.other_field.pk,'tested_on':'2026-02-01'},{'field':self.field.pk,'tested_on':'2026-02-01'}),
          ('employees',{'farm':self.other_farm.pk,'name':'X','role':'worker'},{'farm':self.farm.pk,'name':'X','role':'worker'}),
          ('harvests',{'cycle':self.other_cycle.pk,'harvested_on':'2026-05-01','quantity':'1'},{'cycle':self.cycle.pk,'harvested_on':'2026-05-01','quantity':'1'}),
          ('sales',{'harvest':self.other_harvest.pk,'sold_on':'2026-05-02','quantity':'1','total_amount':'2'},{'harvest':self.harvest.pk,'sold_on':'2026-05-02','quantity':'1','total_amount':'2'}),
          ('finance',{'farm':self.other_farm.pk,'kind':'expense','amount':'2','date':'2026-05-02','description':'x'},{'farm':self.farm.pk,'kind':'expense','amount':'2','date':'2026-05-02','description':'x'}),
        ]
        for endpoint,bad,good in cases:
            denied=self.client.post(f'/api/v1/{endpoint}/',bad,format='json')
            self.assertEqual(denied.status_code,400,(endpoint,denied.data))
            allowed=self.client.post(f'/api/v1/{endpoint}/',good,format='json')
            self.assertEqual(allowed.status_code,201,(endpoint,allowed.data))

    def test_inventory_rejects_foreign_supplier_and_accepts_owned_supplier(self):
        base={'name':'Seed','quantity':'2','unit':'kg','unit_cost':'1'}
        denied=self.client.post('/api/v1/inventory/',{**base,'supplier':self.other_supplier.pk},format='json')
        self.assertEqual(denied.status_code,400)
        allowed=self.client.post('/api/v1/inventory/',{**base,'supplier':self.supplier.pk},format='json')
        self.assertEqual(allowed.status_code,201)
        self.assertEqual(InventoryItem.objects.get(pk=allowed.data['id']).owner,self.owner)

    def test_post_owner_ids_are_ignored_for_owned_resources(self):
        other_id=self.other.pk
        supplier=self.client.post('/api/v1/suppliers/',{'owner':other_id,'name':'New'},format='json')
        farm=self.client.post('/api/v1/farms/',{'owner':other_id,'name':'New Farm','location':'C','area_hectares':'1'},format='json')
        finance=self.client.post('/api/v1/finance/',{'owner':other_id,'farm':self.farm.pk,'kind':'income','amount':'3','date':'2026-05-03','description':'x'},format='json')
        self.assertEqual((supplier.status_code,farm.status_code,finance.status_code),(201,201,201))
        self.assertEqual(Supplier.objects.get(pk=supplier.data['id']).owner,self.owner)
        self.assertEqual(Farm.objects.get(pk=farm.data['id']).owner,self.owner)
        self.assertEqual(FinanceRecord.objects.get(pk=finance.data['id']).owner,self.owner)

    def test_patch_and_put_reject_unauthorized_relationship_reassignment(self):
        owned_field=Field.objects.create(farm=self.farm,name='Owned 2',area_hectares='1')
        owned_cycle=CropCycle.objects.create(field=owned_field,crop=self.crop,planted_on='2026-01-01')
        owned_harvest=Harvest.objects.create(cycle=owned_cycle,harvested_on='2026-05-01',quantity='4')
        records=[
          ('fields',owned_field.pk,{'farm':self.other_farm.pk},{'farm':self.other_farm.pk,'name':'Owned 2','area_hectares':'1'}),
          ('crop-cycles',owned_cycle.pk,{'field':self.other_field.pk},{'field':self.other_field.pk,'crop':self.crop.pk,'planted_on':'2026-01-01','status':'planned'}),
          ('soil-tests',SoilTest.objects.create(field=self.field,tested_on='2026-02-01').pk,{'field':self.other_field.pk},{'field':self.other_field.pk,'tested_on':'2026-02-01'}),
          ('inventory',InventoryItem.objects.create(owner=self.owner,supplier=self.supplier,name='Item',quantity='1',unit='kg').pk,{'supplier':self.other_supplier.pk},{'supplier':self.other_supplier.pk,'name':'Item','quantity':'1','unit':'kg','unit_cost':'0'}),
          ('employees',Employee.objects.create(farm=self.farm,name='Worker',role='Worker').pk,{'farm':self.other_farm.pk},{'farm':self.other_farm.pk,'name':'Worker','role':'Worker'}),
          ('harvests',owned_harvest.pk,{'cycle':self.other_cycle.pk},{'cycle':self.other_cycle.pk,'harvested_on':'2026-05-01','quantity':'4','unit':'kg'}),
          ('sales',Sale.objects.create(harvest=owned_harvest,sold_on='2026-05-02',quantity='1',total_amount='2').pk,{'harvest':self.other_harvest.pk},{'harvest':self.other_harvest.pk,'sold_on':'2026-05-02','quantity':'1','total_amount':'2','buyer':''}),
          ('finance',FinanceRecord.objects.create(owner=self.owner,farm=self.farm,kind='expense',amount='1',date='2026-05-01',description='x').pk,{'farm':self.other_farm.pk},{'farm':self.other_farm.pk,'kind':'expense','amount':'1','date':'2026-05-01','description':'x'}),
        ]
        for endpoint,pk,patch_data,put_data in records:
            self.assertEqual(self.client.patch(f'/api/v1/{endpoint}/{pk}/',patch_data,format='json').status_code,400,endpoint)
            self.assertEqual(self.client.put(f'/api/v1/{endpoint}/{pk}/',put_data,format='json').status_code,400,endpoint)


class FinalSecurityAcceptanceTests(APITestCase):
    def test_farmer_profile_user_is_immutable_and_other_user_cannot_read(self):
        from .models import Farmer
        owner=User.objects.create_user(username='profile_guard',password='test-pass',role='farmer')
        other=User.objects.create_user(username='profile_other_guard',password='test-pass',role='farmer')
        profile=Farmer.objects.create(user=owner,phone='111')
        self.client.force_authenticate(owner)
        response=self.client.patch(f'/api/v1/farmers/{profile.pk}/',{'user':other.pk,'phone':'222'},format='json')
        self.assertEqual(response.status_code,200)
        profile.refresh_from_db(); self.assertEqual(profile.user_id,owner.pk)
        self.client.force_authenticate(other)
        self.assertEqual(self.client.get(f'/api/v1/farmers/{profile.pk}/').status_code,404)

    def test_inventory_and_finance_owners_survive_put_patch(self):
        owner=User.objects.create_user(username='owner_integrity',password='test-pass',role='farmer')
        other=User.objects.create_user(username='other_integrity',password='test-pass',role='farmer')
        farm=Farm.objects.create(owner=owner,name='Integrity',location='X',area_hectares='1')
        item=InventoryItem.objects.create(owner=owner,name='Seed',quantity='2',unit='kg')
        finance=FinanceRecord.objects.create(owner=owner,farm=farm,kind='expense',amount='5',date='2026-05-01',description='Seed')
        self.client.force_authenticate(owner)
        self.client.patch(f'/api/v1/inventory/{item.pk}/',{'owner':other.pk},format='json')
        self.client.put(f'/api/v1/inventory/{item.pk}/',{'owner':other.pk,'name':'Seed','quantity':'2','unit':'kg','unit_cost':'0'},format='json')
        self.client.patch(f'/api/v1/finance/{finance.pk}/',{'owner':other.pk},format='json')
        self.client.put(f'/api/v1/finance/{finance.pk}/',{'owner':other.pk,'farm':farm.pk,'kind':'expense','amount':'5','date':'2026-05-01','description':'Seed'},format='json')
        item.refresh_from_db(); finance.refresh_from_db()
        self.assertEqual(item.owner_id,owner.pk); self.assertEqual(finance.owner_id,owner.pk)

    def test_admin_access_and_manager_farmer_scope_for_finance(self):
        owner=User.objects.create_user(username='finance_owner2',password='test-pass',role='farmer')
        outsider=User.objects.create_user(username='finance_outsider2',password='test-pass',role='farmer')
        manager=User.objects.create_user(username='finance_manager2',password='test-pass',role='manager')
        admin=User.objects.create_user(username='finance_admin2',password='test-pass',role='admin')
        farm=Farm.objects.create(owner=owner,manager=manager,name='Scoped',location='X',area_hectares='1')
        record=FinanceRecord.objects.create(owner=owner,farm=farm,kind='expense',amount='3',date='2026-05-01',description='x')
        self.client.force_authenticate(outsider); self.assertEqual(self.client.get(f'/api/v1/finance/{record.pk}/').status_code,404)
        self.client.force_authenticate(manager); self.assertEqual(self.client.get(f'/api/v1/finance/{record.pk}/').status_code,200)
        self.client.force_authenticate(admin); self.assertEqual(self.client.get(f'/api/v1/finance/{record.pk}/').status_code,200)
        self.assertEqual(self.client.delete(f'/api/v1/finance/{record.pk}/').status_code,204)
