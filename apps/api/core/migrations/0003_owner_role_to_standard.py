from django.db import migrations


def rename_role(apps, schema_editor):
    apps.get_model("core", "User").objects.filter(role="owner").update(role="standard")


def restore_role(apps, schema_editor):
    apps.get_model("core", "User").objects.filter(role="standard").update(role="owner")


class Migration(migrations.Migration):
    dependencies = [("core", "0002_alter_user_role")]

    operations = [migrations.RunPython(rename_role, restore_role)]
