from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("products", "0004_product_is_stocked"),
    ]

    operations = [
        migrations.AddField(
            model_name="product",
            name="static_image",
            field=models.CharField(blank=True, default="", max_length=180),
        ),
    ]
