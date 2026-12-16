
from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ('accounts', '0007_delete_restaurantadmin_alter_customer_options_and_more'),
        ('restaurant', '0001_initial'),
    ]

    # Customer.role and Customer.restaurant already exist.
    # They must not be removed and recreated.
    # Customer.phone must remain non-unique.
    operations = []
