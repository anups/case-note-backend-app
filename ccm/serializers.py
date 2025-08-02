from rest_framework import serializers
from django.contrib.auth.models import User
from django.contrib.auth import authenticate
from .models import Client, CaseNote
import re
from django.contrib.auth import get_user_model
from django.conf import settings

User = get_user_model()

# --- Authentication Serializers ---

class SignupSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, min_length=8)
    confirm_password = serializers.CharField(write_only=True)

    class Meta:
        model = User
        fields = ['username', 'first_name', 'last_name', 'phone', 'email', 'password', 'confirm_password']

    def validate_email(self, value):
        if User.objects.filter(email=value).exists():
            raise serializers.ValidationError("Email already exists.")
        return value

    def validate_phone(self, value):
        pattern = r'^\+?\d{10,15}$'
        if not re.match(pattern, value):
            raise serializers.ValidationError("Enter a valid phone number.")
        if User.objects.filter(phone=value).exists():
            raise serializers.ValidationError("Phone number already exists.")
        return value

    def validate(self, data):
        if data['password'] != data['confirm_password']:
            raise serializers.ValidationError({"confirm_password": "Passwords do not match."})
        return data

    def create(self, validated_data):
        validated_data.pop('confirm_password')
        user = User.objects.create_user(**validated_data)
        return user


class LoginSerializer(serializers.Serializer):
    username = serializers.CharField()
    password = serializers.CharField()

    def validate(self, data):
        user = authenticate(username=data['username'], password=data['password'])
        if not user:
            # fallback: try login with phone
            try:
                user_obj = User.objects.get(phone=data['username'])
                if not user_obj.check_password(data['password']):
                    raise serializers.ValidationError("Invalid credentials.")
                user = user_obj
            except User.DoesNotExist:
                raise serializers.ValidationError("Invalid credentials.")
        if not user.is_active:
            raise serializers.ValidationError("Account is disabled.")
        data['user'] = user
        return data



class ClientCreateSerializer(serializers.ModelSerializer):
    """
    Serializer for creating a new client.
    assigned_caseworker is set automatically in the view.
    """
    class Meta:
        model = Client
        fields = ['client_id', 'first_name', 'last_name']


# --- Client Serializer ---
class ClientSerializer(serializers.ModelSerializer):
    """
    Serializer for Client model.
    Used in search and listing.
    """
    class Meta:
        model = Client
        fields = ['id', 'client_id', 'first_name', 'last_name']


# --- CaseNote Serializers ---
class CaseNoteSerializer(serializers.ModelSerializer):
    """
    Serializer for creating and listing case notes.
    """
    interaction_type = serializers.ChoiceField(choices=[
        ('phone', 'Phone'),
        ('in-person', 'In-Person'),
        ('email', 'Email'),
    ])

    class Meta:
        model = CaseNote
        fields = ['id', 'content', 'interaction_type', 'created_at']
        read_only_fields = ["created_by", "created_at"]

    def validate_content(self, value):
        if len(value.strip()) < 5:
            raise serializers.ValidationError("Content must be at least 5 characters.")
        return value


class CaseNoteListSerializer(serializers.ModelSerializer):
    """
    Detailed serializer for listing case notes with author info.
    """
    created_by = serializers.SerializerMethodField()

    class Meta:
        model = CaseNote
        fields = ['id', 'content', 'interaction_type', 'created_at', 'created_by']

    def get_created_by(self, obj):
        return {
            "id": obj.created_by.id,
            "name": obj.created_by.get_full_name() or obj.created_by.username
        }