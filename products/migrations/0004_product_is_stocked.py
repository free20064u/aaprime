from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("products", "0003_product_image"),
    ]

    operations = [
        migrations.AddField(
            model_name="product",
            name="is_stocked",
            field=models.BooleanField(default=False),
        ),
    ]
