from django.db import migrations, models


class Migration(migrations.Migration):
    """Step 3 of 3: every order now has a number, so make it required and unique."""

    dependencies = [
        ('orders', '0003_fill_order_numbers'),
    ]

    operations = [
        migrations.AlterField(
            model_name='order',
            name='order_number',
            field=models.CharField(blank=True, editable=False, max_length=20, unique=True),
        ),
    ]
