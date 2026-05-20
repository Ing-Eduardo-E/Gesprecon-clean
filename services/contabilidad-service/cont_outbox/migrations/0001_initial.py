import uuid
from django.db import migrations, models


class Migration(migrations.Migration):

    initial = True

    dependencies = []

    operations = [
        migrations.CreateModel(
            name='Outbox',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('event_type', models.CharField(max_length=200)),
                ('payload', models.JSONField()),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('processed_at', models.DateTimeField(blank=True, null=True)),
                ('attempts', models.IntegerField(default=0)),
                ('last_error', models.TextField(blank=True, default='')),
            ],
            options={
                'db_table': 'contabilidad_outbox',
                'ordering': ['created_at'],
                'indexes': [
                    models.Index(fields=['created_at'], name='cont_out_created_idx'),
                    models.Index(fields=['processed_at'], name='cont_out_processed_idx'),
                    models.Index(fields=['event_type'], name='cont_out_evtype_idx'),
                    models.Index(condition=models.Q(('processed_at__isnull', True)), fields=['created_at'], name='cont_out_pending_idx'),
                ],
            },
        ),
    ]
