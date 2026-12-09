from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("portfolio", "0002_alter_property_country"),
    ]

    operations = [
        migrations.AlterField(
            model_name="property",
            name="address_line1",
            field=models.CharField(blank=True, max_length=200),
        ),
        migrations.AlterField(
            model_name="property",
            name="city",
            field=models.CharField(blank=True, max_length=100),
        ),
    ]
