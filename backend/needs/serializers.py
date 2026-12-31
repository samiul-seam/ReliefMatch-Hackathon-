from difflib import SequenceMatcher

from rest_framework import serializers
from django.db import models

from .models import Need, NeedComment, NeedInterest, NeedMedia


class NeedMediaSerializer(serializers.ModelSerializer):
    class Meta:
        model = NeedMedia
        fields = ("id", "image", "created_at")
        read_only_fields = fields


class NeedCommentSerializer(serializers.ModelSerializer):
    author_name = serializers.SerializerMethodField()
    author_role = serializers.SerializerMethodField()

    class Meta:
        model = NeedComment
        fields = ("id", "body", "author", "author_name", "author_role", "created_at")
        read_only_fields = ("id", "author", "author_name", "author_role", "created_at")

    def get_author_name(self, obj):
        return obj.author.get_full_name().strip() or obj.author.email or obj.author.username

    def get_author_role(self, obj):
        profile = getattr(obj.author, "profile", None)
        return "admin" if obj.author.is_staff else (profile.role if profile else "volunteer")


class NeedInterestSerializer(serializers.ModelSerializer):
    name = serializers.SerializerMethodField()
    role = serializers.SerializerMethodField()

    class Meta:
        model = NeedInterest
        fields = ("id", "user", "name", "role", "state", "note", "created_at", "updated_at")
        read_only_fields = ("id", "user", "name", "role", "created_at", "updated_at")

    def get_name(self, obj):
        return obj.user.get_full_name().strip() or obj.user.email or obj.user.username

    def get_role(self, obj):
        profile = getattr(obj.user, "profile", None)
        return "admin" if obj.user.is_staff else (profile.role if profile else "volunteer")


class NeedSerializer(serializers.ModelSerializer):
    created_by_email = serializers.SerializerMethodField()
    created_by_name = serializers.SerializerMethodField()
    duplicate_candidates = serializers.SerializerMethodField()
    media = NeedMediaSerializer(many=True, read_only=True)
    interest_count = serializers.SerializerMethodField()
    going_count = serializers.SerializerMethodField()
    helped_count = serializers.SerializerMethodField()
    comment_count = serializers.SerializerMethodField()
    my_interest_state = serializers.SerializerMethodField()
    my_interest_updated_at = serializers.SerializerMethodField()
    is_solved = serializers.SerializerMethodField()

    class Meta:
        model = Need
        fields = "__all__"
        read_only_fields = ("id", "created_by", "created_at", "updated_at", "resolved_at", "status", "duplicate_candidates", "media", "interest_count", "going_count", "helped_count", "comment_count", "my_interest_state", "my_interest_updated_at", "is_solved")

    def to_representation(self, instance):
        data = super().to_representation(instance)
        request = self.context.get("request")
        may_view_precise_location = bool(
            request and request.user.is_authenticated and
            (request.user.is_staff or instance.created_by_id == request.user.id)
        )
        if request and request.user.is_authenticated and not may_view_precise_location:
            may_view_precise_location = instance.deliveries.filter(
                models.Q(organization_id=request.user.id) | models.Q(assigned_volunteer_id=request.user.id)
            ).exists()
        if instance.status != Need.Status.VERIFIED and not may_view_precise_location:
            data["latitude"] = None
            data["longitude"] = None
        elif instance.status == Need.Status.VERIFIED and not may_view_precise_location:
            data["latitude"] = round(float(instance.latitude), 2) if instance.latitude is not None else None
            data["longitude"] = round(float(instance.longitude), 2) if instance.longitude is not None else None
        return data

    def get_created_by_name(self, obj):
        return obj.created_by.get_full_name().strip() or obj.created_by.email or obj.created_by.username

    def get_created_by_email(self, obj):
        request = self.context.get("request")
        if request and request.user.is_authenticated and (request.user.is_staff or obj.created_by_id == request.user.id):
            return obj.created_by.email
        return ""

    def get_interest_count(self, obj):
        return obj.interests.count()

    def get_going_count(self, obj):
        return obj.interests.filter(state=NeedInterest.State.GOING).count()

    def get_helped_count(self, obj):
        return obj.interests.filter(state=NeedInterest.State.HELPED).count()

    def get_comment_count(self, obj):
        return obj.comments.count()

    def get_my_interest_state(self, obj):
        request = self.context.get("request")
        if not request or not request.user.is_authenticated:
            return None
        return obj.interests.filter(user=request.user).values_list("state", flat=True).first()

    def get_my_interest_updated_at(self, obj):
        request = self.context.get("request")
        if not request or not request.user.is_authenticated:
            return None
        return obj.interests.filter(user=request.user).values_list("updated_at", flat=True).first()

    def get_is_solved(self, obj):
        return obj.status == Need.Status.RESOLVED

    def get_duplicate_candidates(self, obj):
        title = " ".join(obj.title.lower().split())
        if not title or obj.status != Need.Status.PENDING:
            return []
        possible = []
        candidates = Need.objects.filter(category=obj.category, district__iexact=obj.district, status=Need.Status.PENDING).exclude(pk=obj.pk).only("id", "title", "location_name")[:100]
        for candidate in candidates:
            ratio = SequenceMatcher(None, title, " ".join(candidate.title.lower().split())).ratio()
            if ratio >= 0.72:
                possible.append({"id": candidate.id, "title": candidate.title, "location_name": candidate.location_name, "similarity": round(ratio, 2)})
        return sorted(possible, key=lambda item: item["similarity"], reverse=True)[:3]

    def validate(self, attrs):
        latitude = attrs.get("latitude", getattr(self.instance, "latitude", None))
        longitude = attrs.get("longitude", getattr(self.instance, "longitude", None))
        if (latitude is None) != (longitude is None):
            raise serializers.ValidationError("Latitude and longitude must be provided together.")
        if latitude is not None and not (-90 <= latitude <= 90):
            raise serializers.ValidationError({"latitude": "Latitude must be between -90 and 90."})
        if longitude is not None and not (-180 <= longitude <= 180):
            raise serializers.ValidationError({"longitude": "Longitude must be between -180 and 180."})
        if attrs.get("quantity", getattr(self.instance, "quantity", 1)) < 1:
            raise serializers.ValidationError({"quantity": "Quantity must be at least 1."})
        if attrs.get("people_affected", getattr(self.instance, "people_affected", 1)) < 1:
            raise serializers.ValidationError({"people_affected": "People affected must be at least 1."})
        return attrs
