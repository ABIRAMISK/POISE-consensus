import sys
import os
import hashlib

# Add the pycrypto folder to the path so Python can see it
sys.path.append(os.path.abspath("pycrypto"))

from zokrates_pycrypto.eddsa import PrivateKey, PublicKey
from zokrates_pycrypto.field import FQ

def generate_poise_proof_inputs(score, threshold):
    # 1. Key pair
    sk = PrivateKey.from_rand()
    pk = PublicKey.from_private(sk)

    # 2. Message (binds the score into what you're signing)
    raw_msg = f"score:{score}"
    msg = hashlib.sha512(raw_msg.encode("utf-8")).digest()  # 64 bytes

    # 3. Sign
    sig_R, sig_S = sk.sign(msg)

    # 4. Derive M0, M1 = two u32[8] chunks like write_signature_for_zokrates_cli
    msg_hex = msg.hex()  # 128 hex chars
    M0_hex = msg_hex[:64]
    M1_hex = msg_hex[64:]

    M0 = [str(int(M0_hex[i:i+8], 16)) for i in range(0, len(M0_hex), 8)]
    M1 = [str(int(M1_hex[i:i+8], 16)) for i in range(0, len(M1_hex), 8)]

    # 5. CLI inputs must match main() order:
    # threshold, ai_score, pk_x, pk_y, R_x, R_y, S, M0[0..7], M1[0..7]
    inputs = [
        str(threshold),
        str(score),
        str(pk.p.x),
        str(pk.p.y),
        str(sig_R.x),
        str(sig_R.y),
        str(sig_S),
        *M0,
        *M1,
    ]

    print("\n--- AI AGENT LOG ---")
    print(f"AI Selection Score: {score}")
    print(f"Status: Decision Signed Authentically via BabyJubJub")
    print("\n--- ZOKRATES INPUTS ---")
    print(" ".join(inputs))

    return " ".join(inputs)

if __name__ == "__main__":
    generate_poise_proof_inputs(score=95, threshold=80)