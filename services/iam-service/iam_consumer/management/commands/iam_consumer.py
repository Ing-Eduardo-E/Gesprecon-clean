"""``python manage.py iam_consumer`` — loop infinito de consumo de eventos."""

from __future__ import annotations

from django.core.management.base import BaseCommand

from iam_consumer.consumer import StreamConsumer


class Command(BaseCommand):
    help = "Lee Redis Streams configurados en IAM_CONSUMER_STREAMS y despacha a handlers."

    def add_arguments(self, parser) -> None:
        parser.add_argument(
            "--once", action="store_true",
            help="Procesa un único batch y termina.",
        )
        parser.add_argument(
            "--block-ms", type=int, default=None,
            help="Override IAM_CONSUMER_BLOCK_MS.",
        )
        parser.add_argument(
            "--batch", type=int, default=None,
            help="Override IAM_CONSUMER_BATCH.",
        )
        parser.add_argument(
            "--stream", action="append", default=None,
            help="Override IAM_CONSUMER_STREAMS (repetible).",
        )

    def handle(self, *args, **opts) -> None:
        consumer = StreamConsumer(
            streams=opts.get("stream"),
            block_ms=opts.get("block_ms"),
            batch_size=opts.get("batch"),
        )
        if opts["once"]:
            n = consumer.run_once()
            self.stdout.write(f"Procesados {n} eventos. stats={consumer.stats}")
            return
        try:
            consumer.run_forever()
        except KeyboardInterrupt:
            consumer.shutdown()
        self.stdout.write(f"iam_consumer detenido. stats={consumer.stats}")
