import datetime
import logging
import os

from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone

from disturbance.components.proposals.models import ProposalMapDocument

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = "Fix stored filenames for affected ProposalMapDocument records"

    def add_arguments(self, parser):
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="Preview changes without saving them",
        )

    def handle(self, *args, **options):
        dry_run = options["dry_run"]
        # Restrict the repair to map documents attached to a previous application
        # and uploaded before the filename change cutoff.
        documents = ProposalMapDocument.objects.filter(
            proposal__previous_application__isnull=False,
            hidden=False,
            uploaded_date__lt=timezone.make_aware(
                datetime.datetime(2026, 11, 18), timezone.get_default_timezone()
            ),
        ).order_by("proposal_id", "pk")

        processed_count = 0
        updated_count = 0
        dry_run_count = 0
        error_count = 0

        logger.info("Starting ProposalMapDocument filename fix (dry run: %s)", dry_run)

        for document in documents.iterator():
            processed_count += 1
            try:
                # Get the storage instance
                storage = document._file.storage
                # Build the old and new file paths
                old_path = document._file.name
                # The document name is the intended filename; the FileField's
                # upload_to function rebuilds the expected storage path.
                filename = os.path.basename(document.name)
                new_path = document._file.field.generate_filename(document, filename)

                # Only rename if paths are different
                if old_path != new_path:
                    # Check if new file already exists
                        if storage.exists(new_path):
                            # New file already exists, just update the database record
                                if not dry_run:
                                    document._file.name = new_path
                                    document.save(update_fields=['_file'])
                                    updated_count += 1
                                else:
                                    dry_run_count += 1

                                logger.info(
                                    "%s doc. %s (prop. %s) : %s -> %s",
                                    "Would update" if dry_run else "Updated",
                                    document.id,
                                    document.proposal_id,
                                    old_path,
                                    new_path,
                                )
                        else:
                            logger.warning(
                                "File not found in storage for document %s (proposal %s): %s (new path does not exist: %s)",
                                document.id,
                                document.proposal_id,
                                old_path,
                                new_path,
                            )

            except Exception:
                # Continue processing other records, then return a command
                # failure after reporting the total number of errors.
                error_count += 1
                logger.exception("Failed to process ProposalMapDocument %s", document.id)

        logger.info(
            "ProposalMapDocument filename fix complete: %s processed,  %s updated, %s errors",
            processed_count,
            updated_count,
            error_count,
        )
        if error_count:
            raise CommandError(f"Failed to process {error_count} ProposalMapDocument(s)")
