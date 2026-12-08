from rest_framework import serializers

from core.scoping import ScopedRelationsMixin, is_standard, scope_leases, scope_properties

from .models import Note


class NoteSerializer(ScopedRelationsMixin, serializers.ModelSerializer):
    scoped_relations = {"property": scope_properties, "lease": scope_leases}

    author = serializers.CharField(source="created_by.username", read_only=True)
    can_edit = serializers.SerializerMethodField()

    class Meta:
        model = Note
        fields = [
            "id",
            "property",
            "lease",
            "date",
            "category",
            "body",
            "shared_with_owner",
            "author",
            "can_edit",
            "created_at",
        ]
        read_only_fields = ["id", "created_at"]

    def get_can_edit(self, note):
        user = self.context["request"].user
        return not is_standard(user) or note.created_by_id == user.pk

    def validate(self, attrs):
        prop = attrs.get("property", getattr(self.instance, "property", None))
        lease = attrs.get("lease", getattr(self.instance, "lease", None))
        if bool(prop) == bool(lease):
            raise serializers.ValidationError("A note belongs to a property or a lease, not both.")
        # What an owner writes is by definition visible to them.
        if is_standard(self.context["request"].user):
            attrs["shared_with_owner"] = True
        return attrs
