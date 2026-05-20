"""Management command — corre `OutboxDispatcher` en loop infinito."""

from __future__ import annotations

from django.core.management.base import BaseCommand

from core_platform.worker.dispatcher import OutboxDispatcher


class Command(BaseCommand):
    help = "Publica eventos pendientes del Outbox en Redis Streams (loop infinito)."

    def add_arguments(self, parser) -> None:
        parser.add_argument("--batch-size", type=int, default=100, help="Eventos por ciclo (default 100)")
        parser.add_argument("--idle-seconds", type=float, default=1.0, help="Sleep cuando no hay trabajo")
        parser.add_argument("--once", action="store_true", help="Procesa un único batch y termina")
        parser.add_argument("--stream-maxlen", type=int, default=None, help="Override OUTBOX_STREAM_MAXLEN")

    def handle(self, *args, **opts) -> None:
        dispatcher = OutboxDispatcher(
            batch_size=opts["batch_size"],
            idle_seconds=opts["idle_seconds"],
            stream_maxlen=opts.get("stream_maxlen"),
        )
        if opts["once"]:
            n = dispatcher.run_once()
            self.stdout.write(f"Procesados {n} eventos. stats={dispatcher.stats}")
            return
        try:
            dispatcher.run_forever()
        except KeyboardInterrupt:
            dispatcher.shutdown()
        self.stdout.write(f"Dispatcher detenido. stats={dispatcher.stats}")
