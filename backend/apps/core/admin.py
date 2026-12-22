from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import (User, Farmer, Farm, Field, Crop, CropCycle, SoilTest,
                     Supplier, InventoryItem, Employee, Harvest, Sale, FinanceRecord)

@admin.register(User)
class AgriMindUserAdmin(UserAdmin):
    fieldsets = UserAdmin.fieldsets + (('AgriMind', {'fields': ('role',)}),)
    add_fieldsets = UserAdmin.add_fieldsets + (('AgriMind', {'fields': ('role',)}),)

for model in (Farmer, Farm, Field, Crop, CropCycle, SoilTest, Supplier,
              InventoryItem, Employee, Harvest, Sale, FinanceRecord):
    admin.site.register(model)
