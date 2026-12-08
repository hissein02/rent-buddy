from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.db import transaction

from rest_framework import serializers

from portfolio.models import Owner

from .models import SYSTEM_USERNAME, Role

User = get_user_model()


def validate_username_not_reserved(value):
    if value.lower() == SYSTEM_USERNAME:
        raise serializers.ValidationError("This username is reserved.")
    return value


class SetupSerializer(serializers.Serializer):
    """The first admin account of a new installation."""

    username = serializers.CharField(
        max_length=150, validators=[User.username_validator, validate_username_not_reserved]
    )
    password = serializers.CharField(write_only=True, min_length=8)
    first_name = serializers.CharField(max_length=150, required=False, allow_blank=True)
    last_name = serializers.CharField(max_length=150, required=False, allow_blank=True)
    email = serializers.EmailField(required=False, allow_blank=True)
    code = serializers.CharField(write_only=True, required=False, allow_blank=True)

    def validate_password(self, value):
        validate_password(value)
        return value


class OwnerLinksMixin(serializers.Serializer):
    """`owner_ids`: the property owners a standard account manages."""

    owner_ids = serializers.PrimaryKeyRelatedField(
        source="owner_records", many=True, required=False, queryset=Owner.objects.all()
    )

    def validate_owner_ids(self, owners):
        for owner in owners:
            if owner.account_id and owner.account_id != getattr(self.instance, "pk", None):
                raise serializers.ValidationError(f"{owner} is already linked to another login.")
        return owners

    def link_owners(self, user, owners):
        if user.role != Role.STANDARD:
            user.owner_records.update(account=None)
        elif owners is not None:
            user.owner_records.exclude(pk__in=[o.pk for o in owners]).update(account=None)
            Owner.objects.filter(pk__in=[o.pk for o in owners]).update(account=user)


class UserSerializer(OwnerLinksMixin, serializers.ModelSerializer):
    class Meta:
        model = User
        fields = [
            "id",
            "username",
            "email",
            "first_name",
            "last_name",
            "role",
            "is_active",
            "date_joined",
            "owner_ids",
        ]
        read_only_fields = ["id", "date_joined"]


class MeSerializer(serializers.ModelSerializer):
    """What people can read and change about themselves."""

    class Meta:
        model = User
        fields = [
            "id",
            "username",
            "role",
            "first_name",
            "last_name",
            "email",
            "language",
            "theme",
            "start_page",
            "number_format",
            "default_currency",
        ]
        read_only_fields = ["id", "username", "role"]


class UserCreateSerializer(OwnerLinksMixin, serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, min_length=8)

    def validate_username(self, value):
        return validate_username_not_reserved(value)

    class Meta:
        model = User
        fields = ["username", "email", "first_name", "last_name", "role", "password", "owner_ids"]

    def validate_password(self, value):
        validate_password(value)
        return value

    @transaction.atomic
    def create(self, validated_data):
        password = validated_data.pop("password")
        owners = validated_data.pop("owner_records", None)
        user = User(**validated_data)
        user.set_password(password)
        user.save()
        self.link_owners(user, owners)
        return user


class UserUpdateSerializer(OwnerLinksMixin, serializers.ModelSerializer):
    """Admin update of any user – allows partial updates."""

    def validate_username(self, value):
        return validate_username_not_reserved(value)

    class Meta:
        model = User
        fields = [
            "id",
            "username",
            "email",
            "first_name",
            "last_name",
            "role",
            "is_active",
            "date_joined",
            "owner_ids",
        ]
        read_only_fields = ["id", "date_joined"]

    @transaction.atomic
    def update(self, instance, validated_data):
        owners = validated_data.pop("owner_records", None)
        user = super().update(instance, validated_data)
        self.link_owners(user, owners)
        return user


class ChangePasswordSerializer(serializers.Serializer):
    old_password = serializers.CharField(write_only=True)
    new_password = serializers.CharField(write_only=True, min_length=8)

    def validate_old_password(self, value):
        if not self.context["request"].user.check_password(value):
            raise serializers.ValidationError("Your current password is not correct.")
        return value

    def validate_new_password(self, value):
        validate_password(value, self.context["request"].user)
        return value


class AdminSetPasswordSerializer(serializers.Serializer):
    """Admin resets another user's password – no old password needed."""

    new_password = serializers.CharField(write_only=True, min_length=8)

    def validate_new_password(self, value):
        validate_password(value, self.context.get("user"))
        return value
