
import hashlib
import json
import secrets


def generate_commitment(data):
    if not isinstance(data, dict):
        raise TypeError("Data must be a dictionary")

    salt = secrets.token_hex(32)

    serialized_data = json.dumps(
        data,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False
    )

    hash_value = hashlib.sha256(
        (serialized_data + salt).encode("utf-8")
    ).hexdigest()

    return {
        "commitment": "0x" + hash_value,
        "salt": salt
    }


def verify_commitment(data, salt, expected_commitment):
    serialized_data = json.dumps(
        data,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False
    )

    hash_value = hashlib.sha256(
        (serialized_data + salt).encode("utf-8")
    ).hexdigest()

    actual_commitment = "0x" + hash_value

    return secrets.compare_digest(
        actual_commitment.lower(),
        expected_commitment.lower()
    )
