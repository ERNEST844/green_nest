from django.db import migrations, models


class Migration(migrations.Migration):
    """Step 1 of 3: add the order number column (empty for now)."""

    dependencies = [
        ('orders', '0001_initial'),
    ]

    operations = [
        migrations.AddField(
            model_name='order',
            name='order_number',
            field=models.CharField(blank=True, editable=False, max_length=20, null=True),
        ),
    ]
