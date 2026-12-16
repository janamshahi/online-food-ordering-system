
import django.utils.timezone
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('accounts', '0006_restaurantadminloginlog'),
        ('restaurant', '0001_initial'),
    ]

    operations = [
        # Remove the old RestaurantAdmin proxy model from migration state.
        # This does not delete customer records.
        migrations.DeleteModel(
            name='RestaurantAdmin',
        ),

        migrations.AlterModelOptions(
            name='customer',
            options={
                'ordering': ['-id'],
                'verbose_name': 'Customer',
                'verbose_name_plural': 'Customers',
            },
        ),

        migrations.AlterModelOptions(
            name='restaurantadminloginlog',
            options={
                'ordering': ['-login_at'],
                'verbose_name': 'Restaurant Staff Login Log',
                'verbose_name_plural': 'Restaurant Staff Login Logs',
            },
        ),

        # Add the missing created_at column.
        migrations.AddField(
            model_name='customer',
            name='created_at',
            field=models.DateTimeField(
                auto_now_add=True,
                default=django.utils.timezone.now,
            ),
            preserve_default=False,
        ),

        # Add updated_at.
        migrations.AddField(
            model_name='customer',
            name='updated_at',
            field=models.DateTimeField(auto_now=True),
        ),
    ]
