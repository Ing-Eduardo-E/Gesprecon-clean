import uuid
from django.db import migrations, models


class Migration(migrations.Migration):

    initial = True

    dependencies = []

    operations = [
        migrations.CreateModel(
            name='ConsumerCheckpoint',
            fields=[
                ('stream_name', models.CharField(max_length=200, primary_key=True, serialize=False)),
                ('last_id', models.CharField(default='0-0', max_length=64)),
                ('events_processed', models.BigIntegerField(default=0)),
                ('last_error', models.TextField(blank=True, default='')),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
            ],
            options={'db_table': 'contabilidad_consumer_checkpoint'},
        ),
        migrations.CreateModel(
            name='TenantCache',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, primary_key=True, serialize=False)),
                ('schema_name', models.CharField(blank=True, default='', max_length=63)),
                ('nombre', models.CharField(blank=True, default='', max_length=200)),
                ('nit', models.CharField(blank=True, default='', max_length=20)),
                ('last_sync_at', models.DateTimeField(blank=True, null=True)),
            ],
            options={'db_table': 'contabilidad_tenant_cache'},
        ),
        migrations.CreateModel(
            name='UserCache',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, primary_key=True, serialize=False)),
                ('email', models.EmailField(blank=True, default='', max_length=254)),
                ('nombre_completo', models.CharField(blank=True, default='', max_length=200)),
                ('tenant_id', models.UUIDField(blank=True, db_index=True, null=True)),
                ('is_active', models.BooleanField(default=True)),
                ('last_sync_at', models.DateTimeField(blank=True, null=True)),
            ],
            options={'db_table': 'contabilidad_user_cache'},
        ),
    ]
