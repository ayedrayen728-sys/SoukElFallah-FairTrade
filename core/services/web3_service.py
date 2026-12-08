import hashlib
import json
import os
from pathlib import Path

from web3 import Web3
from django.db import transaction

from core.models import OnChainZKReceipt


RPC_URL = os.getenv(
    "WEB3_PROVIDER_URI",
    "http://127.0.0.1:8545"
)

CONTRACT_ADDRESS = os.getenv(
    "TUNI_SOVEREIGN_LEDGER_ADDRESS",
    "0x5FbDB2315678afecb367f032d93F642f64180aa3"
)

ACCOUNT_ADDRESS = os.getenv(
    "ANVIL_ACCOUNT_ADDRESS",
    "0xf39Fd6e51aad88F6F4ce6aB8827279cffFb92266"
)

BN128_FIELD = 21888242871839275222246405745257275088548364400416034343698204186575808495617

PROJECT_ROOT = Path(__file__).resolve().parents[2]

ARTIFACT_PATH = (
    PROJECT_ROOT
    / "blockchain"
    / "out"
    / "TuniSovereignLedger.sol"
    / "TuniSovereignLedger.json"
)


def report_id_to_field(report_id):
    try:
        report_id_bytes = Web3.to_bytes(hexstr=report_id)
    except ValueError:
        raise ValueError("Le report_id doit être hexadécimal.")

    if len(report_id_bytes) != 32:
        raise ValueError("Le report_id doit contenir 32 octets.")

    digest = hashlib.sha256(report_id_bytes).digest()

    return str(int.from_bytes(digest, "big") % BN128_FIELD)


def get_contract():
    web3 = Web3(Web3.HTTPProvider(RPC_URL))

    if not web3.is_connected():
        raise ConnectionError("Impossible de connecter Web3 à Anvil.")

    if not ARTIFACT_PATH.exists():
        raise FileNotFoundError(f"ABI introuvable : {ARTIFACT_PATH}")

    with open(ARTIFACT_PATH, "r", encoding="utf-8") as file:
        artifact = json.load(file)

    contract = web3.eth.contract(
        address=Web3.to_checksum_address(CONTRACT_ADDRESS),
        abi=artifact["abi"]
    )

    return web3, contract


def check_blockchain_connection():
    web3, contract = get_contract()

    owner = contract.functions.owner().call()

    return {
        "connected": web3.is_connected(),
        "chain_id": web3.eth.chain_id,
        "contract_address": contract.address,
        "owner": owner,
        "account": Web3.to_checksum_address(ACCOUNT_ADDRESS),
    }


def anchor_receipt(report_id, commitment, salt, proof_digest):
    web3, contract = get_contract()

    account = Web3.to_checksum_address(ACCOUNT_ADDRESS)

    is_authorized = contract.functions.authorizedAgents(account).call()

    if not is_authorized:
        raise PermissionError("Ce compte n'est pas autorisé.")

    if not isinstance(salt, str):
        raise ValueError("Le salt doit être une chaîne de caractères.")

    if salt and len(salt) != 64:
        raise ValueError("Le salt doit contenir exactement 64 caractères hexadécimaux.")

    try:
        if salt:
            bytes.fromhex(salt)

        report_id_bytes = Web3.to_bytes(hexstr=report_id)
        commitment_bytes = Web3.to_bytes(hexstr=commitment)
        proof_digest_bytes = Web3.to_bytes(hexstr=proof_digest)

    except ValueError:
        raise ValueError("Les identifiants et le salt doivent être au format hexadécimal.")

    if not all(len(value) == 32 for value in [
        report_id_bytes,
        commitment_bytes,
        proof_digest_bytes
    ]):
        raise ValueError("Chaque identifiant doit contenir exactement 32 octets.")

    tx = contract.functions.anchorReceipt(
        report_id_bytes,
        commitment_bytes,
        proof_digest_bytes
    ).build_transaction({
        "from": account,
        "nonce": web3.eth.get_transaction_count(account),
        "chainId": web3.eth.chain_id,
        "gas": 300000,
        "gasPrice": web3.eth.gas_price,
    })

    private_key = os.getenv("ANVIL_PRIVATE_KEY")

    if not private_key:
        raise ValueError("ANVIL_PRIVATE_KEY n'est pas configurée.")

    signed_tx = web3.eth.account.sign_transaction(tx, private_key)

    tx_hash = web3.eth.send_raw_transaction(signed_tx.raw_transaction)

    receipt = web3.eth.wait_for_transaction_receipt(tx_hash)

    if receipt.status != 1:
        raise RuntimeError("La transaction blockchain a échoué.")

    with transaction.atomic():
        saved_receipt = OnChainZKReceipt.objects.create(
            report_id=report_id,
            commitment=commitment,
            salt=salt,
            proof_digest=proof_digest,
            tx_hash=tx_hash.hex(),
            contract_address=contract.address,
            chain_id=web3.eth.chain_id,
            block_number=receipt.blockNumber,
        )

    return {
        "success": True,
        "tx_hash": tx_hash.hex(),
        "block_number": receipt.blockNumber,
        "contract_address": contract.address,
        "database_id": saved_receipt.id,
    }


def verify_and_anchor_zk_receipt(report_id):
    from core.services.zk_service import verify_zk_proof

    expected_report_id = report_id_to_field(report_id)

    result = verify_zk_proof(
        expected_report_id=expected_report_id
    )

    if not result["verified"]:
        raise ValueError("La preuve ZK n'est pas valide.")

    public_signals = result["public_signals"]

    if len(public_signals) != 2:
        raise ValueError("Nombre de signaux publics inattendu.")

    commitment_value = int(public_signals[1])

    commitment = "0x" + commitment_value.to_bytes(32, "big").hex()

    return anchor_receipt(
        report_id=report_id,
        commitment=commitment,
        salt="",
        proof_digest=result["proof_digest"],
    )
