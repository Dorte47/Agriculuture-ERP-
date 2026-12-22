from django.contrib.auth.models import AbstractUser
from django.conf import settings
from django.core.validators import MinValueValidator, MaxValueValidator
from django.core.exceptions import ValidationError
from django.db import models

class User(AbstractUser):
    class Role(models.TextChoices):
        ADMIN = 'admin', 'Admin'
        MANAGER = 'manager', 'Farm Manager'
        FARMER = 'farmer', 'Farmer'
        EMPLOYEE = 'employee', 'Employee'
        OFFICER = 'officer', 'Agricultural Officer'
    role = models.CharField(max_length=20, choices=Role.choices, default=Role.FARMER)

class Farmer(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='farmer_profile')
    phone = models.CharField(max_length=30, blank=True)
    address = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    def __str__(self): return self.user.get_full_name() or self.user.username

class Farm(models.Model):
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='farms')
    manager = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name='managed_farms')
    name = models.CharField(max_length=120)
    location = models.CharField(max_length=255)
    area_hectares = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(0)])
    created_at = models.DateTimeField(auto_now_add=True)
    def __str__(self): return self.name

class Field(models.Model):
    farm = models.ForeignKey(Farm, on_delete=models.CASCADE, related_name='fields')
    name = models.CharField(max_length=120)
    area_hectares = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(0)])
    soil_type = models.CharField(max_length=80, blank=True)
    def __str__(self): return f'{self.farm.name} - {self.name}'

class Crop(models.Model):
    name = models.CharField(max_length=120, unique=True)
    variety = models.CharField(max_length=120, blank=True)
    description = models.TextField(blank=True)
    def __str__(self): return self.name

class CropCycle(models.Model):
    class Status(models.TextChoices):
        PLANNED = 'planned', 'Planned'
        ACTIVE = 'active', 'Active'
        HARVESTED = 'harvested', 'Harvested'
    field = models.ForeignKey(Field, on_delete=models.CASCADE, related_name='crop_cycles')
    crop = models.ForeignKey(Crop, on_delete=models.PROTECT, related_name='cycles')
    planted_on = models.DateField()
    expected_harvest = models.DateField(null=True, blank=True)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PLANNED)
    def clean(self):
        if self.expected_harvest and self.expected_harvest < self.planted_on:
            raise ValidationError({'expected_harvest': 'Expected harvest cannot precede planting.'})

class SoilTest(models.Model):
    field = models.ForeignKey(Field, on_delete=models.CASCADE, related_name='soil_tests')
    tested_on = models.DateField()
    ph = models.DecimalField(max_digits=4, decimal_places=2, null=True, blank=True, validators=[MinValueValidator(0), MaxValueValidator(14)])
    nitrogen = models.DecimalField(max_digits=8, decimal_places=2, null=True, blank=True, validators=[MinValueValidator(0)])
    phosphorus = models.DecimalField(max_digits=8, decimal_places=2, null=True, blank=True, validators=[MinValueValidator(0)])
    potassium = models.DecimalField(max_digits=8, decimal_places=2, null=True, blank=True, validators=[MinValueValidator(0)])
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

class Supplier(models.Model):
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='suppliers')
    name = models.CharField(max_length=160)
    contact = models.CharField(max_length=120, blank=True)
    phone = models.CharField(max_length=30, blank=True)
    email = models.EmailField(blank=True)
    def __str__(self): return self.name

class InventoryItem(models.Model):
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='inventory_items')
    supplier = models.ForeignKey(Supplier, on_delete=models.SET_NULL, null=True, blank=True, related_name='items')
    name = models.CharField(max_length=160)
    quantity = models.DecimalField(max_digits=12, decimal_places=2, validators=[MinValueValidator(0)])
    unit = models.CharField(max_length=30)
    unit_cost = models.DecimalField(max_digits=12, decimal_places=2, default=0, validators=[MinValueValidator(0)])
    created_at = models.DateTimeField(auto_now_add=True)

class Employee(models.Model):
    farm = models.ForeignKey(Farm, on_delete=models.CASCADE, related_name='employees')
    name = models.CharField(max_length=160)
    role = models.CharField(max_length=100)
    phone = models.CharField(max_length=30, blank=True)
    hired_on = models.DateField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

class Harvest(models.Model):
    cycle = models.ForeignKey(CropCycle, on_delete=models.CASCADE, related_name='harvests')
    harvested_on = models.DateField()
    quantity = models.DecimalField(max_digits=12, decimal_places=2, validators=[MinValueValidator(0)])
    unit = models.CharField(max_length=30, default='kg')
    created_at = models.DateTimeField(auto_now_add=True)

class Sale(models.Model):
    harvest = models.ForeignKey(Harvest, on_delete=models.CASCADE, related_name='sales')
    sold_on = models.DateField()
    quantity = models.DecimalField(max_digits=12, decimal_places=2, validators=[MinValueValidator(0)])
    total_amount = models.DecimalField(max_digits=14, decimal_places=2, validators=[MinValueValidator(0)])
    buyer = models.CharField(max_length=160, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

class FinanceRecord(models.Model):
    class Kind(models.TextChoices):
        INCOME = 'income', 'Income'
        EXPENSE = 'expense', 'Expense'
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='finance_records')
    farm = models.ForeignKey(Farm, on_delete=models.CASCADE, related_name='finance_records', null=True, blank=True)
    kind = models.CharField(max_length=10, choices=Kind.choices)
    amount = models.DecimalField(max_digits=14, decimal_places=2, validators=[MinValueValidator(0)])
    date = models.DateField()
    description = models.CharField(max_length=255)
    created_at = models.DateTimeField(auto_now_add=True)
