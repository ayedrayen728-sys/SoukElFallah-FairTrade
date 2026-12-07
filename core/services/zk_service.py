
import hashlib
import json
import shlex
import subprocess
from pathlib import Path

from django.conf import settings


PROJECT_ROOT = Path(settings.BASE_DIR)
ZK_DIR = PROJECT_ROOT / "zk"


def verify_zk_proof(expected_report_id=None):
    required_files = [
        "build/verification_key.json",
        "build/public.json",
        "build/proof.json",
    ]

    for file_path in required_files:
        if not (ZK_DIR / file_path).exists():
            raise FileNotFoundError(f"Fichier introuvable : {file_path}")

    zk_linux_path = (
        str(ZK_DIR)
        .replace("\\", "/")
        .replace("C:", "/mnt/c")
        .replace("c:", "/mnt/c")
    )

    result = subprocess.run(
        [
            "wsl.exe",
            "-d",
            "Ubuntu-24.04",
            "--",
            "bash",
            "-lc",
            (
                "source ~/.nvm/nvm.sh && "
                f"cd {shlex.quote(zk_linux_path)} && "
                "snarkjs groth16 verify "
                "build/verification_key.json "
                "build/public.json "
                "build/proof.json"
            ),
        ],
        capture_output=True,
        text=True,
        timeout=120,
    )

    output = result.stdout + result.stderr

    if result.returncode != 0 or "OK!" not in output:
        raise ValueError(f"Preuve ZK invalide : {output}")

    proof = json.loads(
        (ZK_DIR / "build/proof.json").read_text(encoding="utf-8")
    )

    public_signals = json.loads(
        (ZK_DIR / "build/public.json").read_text(encoding="utf-8")
    )

    if len(public_signals) != 2:
        raise ValueError("La preuve doit contenir deux valeurs publiques")

    public_report_id = str(public_signals[0])
    commitment = str(public_signals[1])

    if expected_report_id is not None:
        if public_report_id != str(expected_report_id):
            raise ValueError("Le reportId de la preuve ne correspond pas au rapport")

    proof_data = json.dumps(
        {"proof": proof, "public": public_signals},
        sort_keys=True,
        separators=(",", ":"),
    )

    proof_digest = "0x" + hashlib.sha256(
        proof_data.encode("utf-8")
    ).hexdigest()

    return {
        "verified": True,
        "report_id": public_report_id,
        "commitment": commitment,
        "proof_digest": proof_digest,
        "public_signals": public_signals,
        "message": "Preuve Groth16 valide",
    }
