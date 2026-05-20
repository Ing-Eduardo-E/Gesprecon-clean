"""``python manage.py presu_consumer`` — loop infinito de eventos cross-servicio."""

from __future__ import annotations

from django.core.management.base import BaseCommand

from presu_consumer.consumer import StreamConsumer


class Command(BaseCommand):
    help = "Lee PRESU_CONSUMER_STREAMS y despacha a los handlers."

    def add_arguments(self, parser) -> None:
        parser.add_argument("--once", action="store_true")
        parser.add_argument("--block-ms", type=int, default=None)
        parser.add_argument("--batch", type=int, default=None)
        parser.add_argument("--stream", action="append", default=None)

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
