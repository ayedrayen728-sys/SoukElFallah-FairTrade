
import os
import sys
from pathlib import Path

import django
from django.apps import apps

PROJECT_ROOT = Path(__file__).resolve().parents[2]

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

if not apps.ready:
    django.setup()

from core.models import OnChainZKReceipt
from core.services.web3_service import check_blockchain_connection


def get_blockchain_dashboard_data():
    receipts = list(
        OnChainZKReceipt.objects.order_by("-created_at").values(
            "id",
            "report_id",
            "commitment",
            "proof_digest",
            "tx_hash",
            "contract_address",
            "chain_id",
            "block_number",
            "created_at",
        )
    )

    try:
        connection = check_blockchain_connection()
        connection_error = None
    except Exception as error:
        connection = None
        connection_error = str(error)

    return {
        "receipts": receipts,
        "connection": connection,
        "connection_error": connection_error,
        "total_receipts": len(receipts),
    }
