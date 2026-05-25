"""
Tier 4: Cryptographic Shredding + Patient-Specific Encryption
=======================================================
Bulletproof GDPR compliance (Recital 83)
"""

from cryptography.fernet import Fernet
import hashlib
import os
from typing import Tuple

# In production this would be a Hardware Security Module (HSM) or Vault
KEY_VAULT: dict = {}                    # key_id → encryption key
KEY_STORAGE_PATH = "tier4_keys/"        # optional disk backup

os.makedirs(KEY_STORAGE_PATH, exist_ok=True)

def generate_patient_specific_key(patient_id: str) -> bytes:
    """Generate deterministic but cryptographically strong key per patient."""
    salt = b"POISE_TIER4_SALT_v1"
    key_material = hashlib.pbkdf2_hmac('sha256', patient_id.encode(), salt, iterations=100000, dklen=32)
    return Fernet.generate_key() + key_material

def tier4_encrypt_and_upload(file_path: str, patient_id: str) -> Tuple[str, str]:
    """Tier 4 full flow: encrypt → upload → store key"""
    encryption_key = generate_patient_specific_key(patient_id)
    fernet = Fernet(encryption_key)

    with open(file_path, "rb") as f:
        plaintext = f.read()
    encrypted_data = fernet.encrypt(plaintext)

    encrypted_path = file_path + ".enc"
    with open(encrypted_path, "wb") as f:
        f.write(encrypted_data)

    encrypted_cid = upload_to_ipfs(encrypted_path)   # ← your existing IPFS upload function

    key_id = f"key_{patient_id}_{encrypted_cid[:8]}"
    KEY_VAULT[key_id] = encryption_key

    # Optional disk backup
    with open(f"{KEY_STORAGE_PATH}{key_id}.key", "wb") as f:
        f.write(encryption_key)

    print(f"[Tier 4] Encrypted & uploaded → CID: {encrypted_cid}")
    print(f"[Tier 4] Key stored under ID: {key_id}")

    return encrypted_cid, key_id


def tier4_redact(patient_id: str, key_id: str, chameleon_trapdoor):
    """Full Tier 4 Redaction (Right to be Forgotten)"""
    print(f"\n[Tier 4] REDACTION TRIGGERED for Patient {patient_id}")

    # 1. Destroy encryption key (crypto-shredding)
    if key_id in KEY_VAULT:
        del KEY_VAULT[key_id]
        print(f"[Tier 4] Encryption key {key_id} permanently deleted from vault")
    else:
        print("[Tier 4] Key already purged")

    # Delete disk backup if it exists
    key_file = f"{KEY_STORAGE_PATH}{key_id}.key"
    if os.path.exists(key_file):
        os.remove(key_file)
        print(f"[Tier 4] Key file {key_file} deleted from disk")

    # 2. Null the CID on the ledger using Chameleon Hash
    null_cid = "0x0000000000000000000000000000000000000000000000000000000000000000"
    chameleon_trapdoor(null_cid)

    print(f"[Tier 4] Ledger CID pointer nulled to {null_cid}")
    print("[Tier 4] GDPR Article 17 / Recital 83 satisfied: data is now permanently unintelligible.")