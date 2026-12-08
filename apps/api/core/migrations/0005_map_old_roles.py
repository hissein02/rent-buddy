from django.db import migrations


def map_old_roles(apps, schema_editor):
    """Former staff roles become owner accounts with nothing linked, so nobody
    gains access. An admin can promote them afterwards."""
    User = apps.get_model("core", "User")
    User.objects.exclude(role__in=["admin", "owner"]).update(role="owner")


class Migration(migrations.Migration):
    dependencies = [("core", "0004_two_roles")]

    operations = [migrations.RunPython(map_old_roles, migrations.RunPython.noop)]
