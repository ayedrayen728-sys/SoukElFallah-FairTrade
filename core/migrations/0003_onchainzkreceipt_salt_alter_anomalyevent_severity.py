
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('core', '0002_onchainzkreceipt'),
    ]

    operations = [
        migrations.AddField(
            model_name='onchainzkreceipt',
            name='salt',
            field=models.CharField(blank=True, default='', max_length=64),
        ),
    ]
