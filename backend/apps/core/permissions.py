from rest_framework.permissions import BasePermission, SAFE_METHODS

# Admin: full CRUD. Manager/Farmer: CRUD within owned/managed farms and own
# account-owned supplier/inventory/finance. Officer: read-only all ERP data.
# Employee: no ERP access until an Employee-to-User relationship is modeled.
ROLE_ACTIONS = {
    'admin': {'*'},
    'manager': {'read', 'write'},
    'farmer': {'read', 'write'},
    'officer': {'read'},
    'employee': set(),
}

class RolePermission(BasePermission):
    message = 'Your role does not have permission for this operation.'
    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated: return False
        role = 'admin' if request.user.is_staff else getattr(request.user, 'role', None)
        allowed = ROLE_ACTIONS.get(role, set())
        action = 'read' if request.method in SAFE_METHODS else 'write'
        return '*' in allowed or action in allowed

    def has_object_permission(self, request, view, obj):
        role = 'admin' if request.user.is_staff else getattr(request.user, 'role', None)
        if role == 'admin' or role == 'officer': return True
        if obj.__class__.__name__ == 'Crop': return role in ('manager', 'farmer')
        user = request.user
        if hasattr(obj, 'owner_id'):
            if obj.owner_id == user.pk: return True
            if obj.__class__.__name__ == 'Farm': return obj.manager_id == user.pk
            if getattr(obj, 'farm_id', None):
                farm = obj.farm
                return farm.owner_id == user.pk or farm.manager_id == user.pk
            return False
        farm = None
        if hasattr(obj, 'farm_id'): farm = obj.farm
        elif hasattr(obj, 'field_id'): farm = obj.field.farm
        elif hasattr(obj, 'cycle_id'): farm = obj.cycle.field.farm
        elif hasattr(obj, 'harvest_id'): farm = obj.harvest.cycle.field.farm
        elif hasattr(obj, 'user_id'): return obj.user_id == user.pk
        return bool(farm and (farm.owner_id == user.pk or farm.manager_id == user.pk))
