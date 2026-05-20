from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("cont_outbox", "0001_initial"),
    ]

    operations = [
        migrations.AddField(
            model_name="outbox",
            name="dedupe_key",
            field=models.CharField(max_length=300, null=True, blank=True),
        ),
        migrations.AddConstraint(
            model_name="outbox",
            constraint=models.UniqueConstraint(
                fields=["dedupe_key"],
                condition=models.Q(dedupe_key__isnull=False),
                name="cont_outbox_dedupe_key_uniq",
            ),
        ),
    ]
