from django.contrib.auth.models import User
from django.contrib.auth.password_validation import validate_password
from django.db import transaction
from rest_framework import serializers

from .models import AccountProfile


class AccountSerializer(serializers.ModelSerializer):
    role = serializers.SerializerMethodField()
    organization_name = serializers.SerializerMethodField()
    phone = serializers.SerializerMethodField()
    is_verified = serializers.SerializerMethodField()
    skills = serializers.SerializerMethodField()
    preferred_areas = serializers.SerializerMethodField()
    availability = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = ("id", "username", "email", "first_name", "last_name", "role", "organization_name", "phone", "skills", "preferred_areas", "availability", "is_verified", "is_active", "date_joined")
        read_only_fields = fields

    def get_profile(self, obj):
        return getattr(obj, "profile", None)

    def get_role(self, obj):
        profile = self.get_profile(obj)
        return "admin" if obj.is_staff else (profile.role if profile else "volunteer")

    def get_organization_name(self, obj):
        profile = self.get_profile(obj)
        return profile.organization_name if profile else ""

    def get_phone(self, obj):
        profile = self.get_profile(obj)
        return profile.phone if profile else ""

    def get_is_verified(self, obj):
        profile = self.get_profile(obj)
        return profile.is_verified if profile else False

    def get_skills(self, obj):
        profile = self.get_profile(obj)
        return profile.skills if profile else ""

    def get_preferred_areas(self, obj):
        profile = self.get_profile(obj)
        return profile.preferred_areas if profile else ""

    def get_availability(self, obj):
        profile = self.get_profile(obj)
        return profile.availability if profile else "unavailable"


class RegisterSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True, trim_whitespace=False)
    first_name = serializers.CharField(max_length=150, required=False, allow_blank=True)
    last_name = serializers.CharField(max_length=150, required=False, allow_blank=True)
    role = serializers.ChoiceField(choices=(AccountProfile.Role.USER, AccountProfile.Role.VOLUNTEER, AccountProfile.Role.NGO), default=AccountProfile.Role.USER)
    organization_name = serializers.CharField(max_length=160, required=False, allow_blank=True)
    phone = serializers.CharField(max_length=32, required=False, allow_blank=True)
    skills = serializers.CharField(max_length=500, required=False, allow_blank=True)
    preferred_areas = serializers.CharField(max_length=500, required=False, allow_blank=True)
    availability = serializers.ChoiceField(choices=("available", "limited", "unavailable"), required=False, default="available")

    def validate_email(self, value):
        value = value.strip().lower()
        if User.objects.filter(email__iexact=value).exists():
            raise serializers.ValidationError("An account with this email already exists.")
        return value

    def validate(self, attrs):
        if attrs["role"] == AccountProfile.Role.NGO and not attrs.get("organization_name", "").strip():
            raise serializers.ValidationError({"organization_name": "NGO accounts must include an organization name."})
        validate_password(attrs["password"])
        return attrs

    @transaction.atomic
    def create(self, validated_data):
        password = validated_data.pop("password")
        role = validated_data.pop("role")
        organization_name = validated_data.pop("organization_name", "")
        phone = validated_data.pop("phone", "")
        skills = validated_data.pop("skills", "")
        preferred_areas = validated_data.pop("preferred_areas", "")
        availability = validated_data.pop("availability", "available")
        email = validated_data["email"]
        user = User.objects.create_user(username=email, email=email, password=password, **{
            "first_name": validated_data.get("first_name", ""),
            "last_name": validated_data.get("last_name", ""),
        })
        AccountProfile.objects.create(user=user, role=role, organization_name=organization_name, phone=phone, skills=skills, preferred_areas=preferred_areas, availability=availability)
        return user
