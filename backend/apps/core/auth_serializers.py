from rest_framework import serializers
from django.contrib.auth.password_validation import validate_password
from .models import User

class RegistrationSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, validators=[validate_password])
    class Meta:
        model = User
        fields = ('id', 'username', 'email', 'first_name', 'last_name', 'password')
        read_only_fields = ('id',)
    def create(self, validated_data):
        validated_data['role'] = User.Role.FARMER
        return User.objects.create_user(**validated_data)
