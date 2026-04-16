import subprocess
import numpy as np
import hashlib
from zokrates_pycrypto.field import FQ

class CheXmaskProcessor:
    def __init__(self):
        self.BJJ_PRIME = 21888242871839275222246405745257275088548364400416034343698204186575808495617
        self.CONTAINER_NAME = "zokrates-poise"
        self.CIRCUIT_PATH = "/home/zokrates/code/reliability_proof.zok"
        self.WORKDIR = "/home/zokrates/code"

    def process_segmentation(self, mask_array):
        """
        Takes a CheXmask segmentation (e.g., Lung Mask),
        hashes it, and prepares it for the ZKP circuit.
        """
        mask_bytes = mask_array.tobytes()
        cid = hashlib.sha256(mask_bytes).hexdigest()
        witness_value = int(cid, 16) % self.BJJ_PRIME
        return witness_value, cid

    def simulate_chexmask_entry(self):
        """Simulates a 224x224 anatomical mask from the database"""
        return np.random.randint(0, 2, (224, 224), dtype=np.uint8)

    def build_witness_inputs(self, mask_array):
        """
        Builds exactly 23 field inputs required by reliability_proof.zok
        from the CheXmask segmentation array.
        """
        mask_bytes = mask_array.tobytes()
        sha = hashlib.sha256(mask_bytes).digest()  # 32 bytes

        # Split SHA256 digest into 8 x u32 chunks (8 inputs)
        chunks = [
            int.from_bytes(sha[i:i+4], 'big') % self.BJJ_PRIME
            for i in range(0, 32, 4)
        ]  # 8 values

        # Derive 15 statistical features from the mask
        flat = mask_array.flatten().astype(np.float64)
        features = [
            int(flat.mean() * 1e6) % self.BJJ_PRIME,          # mean
            int(flat.std() * 1e6) % self.BJJ_PRIME,           # std
            int(flat.sum()) % self.BJJ_PRIME,                  # sum
            int(flat.max()) % self.BJJ_PRIME,                  # max
            int(flat.min()) % self.BJJ_PRIME,                  # min
            int(np.percentile(flat, 25) * 1e6) % self.BJJ_PRIME,  # Q1
            int(np.percentile(flat, 75) * 1e6) % self.BJJ_PRIME,  # Q3
            int(np.count_nonzero(flat)) % self.BJJ_PRIME,     # nonzero count
            int(flat.shape[0]) % self.BJJ_PRIME,              # size
            int(flat.var() * 1e6) % self.BJJ_PRIME,           # variance
            int(np.median(flat) * 1e6) % self.BJJ_PRIME,      # median
            int(np.ptp(flat)) % self.BJJ_PRIME,               # peak-to-peak
            int(np.sum(flat ** 2)) % self.BJJ_PRIME,          # energy
            int(np.sum(np.abs(flat))) % self.BJJ_PRIME,       # L1 norm
            1 if flat.mean() > 0.5 else 0,                    # binary flag
        ]  # 15 values

        # Total = 8 + 15 = 23 inputs
        inputs = chunks + features
        assert len(inputs) == 23, f"Expected 23 inputs, got {len(inputs)}"
        return inputs

    def run_zkp_proof(self, mask_array):
        """
        Runs the full ZKP pipeline inside Docker container.
        Returns True if proof is valid, False otherwise.
        """
        try:
            inputs = self.build_witness_inputs(mask_array)
            args_str = " ".join(str(x) for x in inputs)

            print(f"[ZKP] Using {len(inputs)} inputs: {inputs}")

            # Step 1: Compile
            compile_cmd = [
                "docker", "exec", self.CONTAINER_NAME,
                "zokrates", "compile",
                "-i", self.CIRCUIT_PATH
            ]
            r = subprocess.run(compile_cmd, capture_output=True, text=True)
            if r.returncode != 0:
                print(f"[ZKP][ERROR] Compile failed:\n{r.stderr}")
                return False
            print(f"[ZKP] Compile OK")

            # Step 2: Compute witness
            witness_cmd = [
                "docker", "exec", self.CONTAINER_NAME,
                "zokrates", "compute-witness",
                "-a"
            ] + [str(x) for x in inputs]
            r = subprocess.run(witness_cmd, capture_output=True, text=True)
            if r.returncode != 0:
                print(f"[ZKP][ERROR] Witness failed:\n{r.stderr}")
                return False
            print(f"[ZKP] Witness OK")

            # Step 3: Generate proof
            proof_cmd = [
                "docker", "exec", self.CONTAINER_NAME,
                "zokrates", "generate-proof"
            ]
            r = subprocess.run(proof_cmd, capture_output=True, text=True)
            if r.returncode != 0:
                print(f"[ZKP][ERROR] Proof failed:\n{r.stderr}")
                return False
            print(f"[ZKP] Proof generated OK")

            # Step 4: Verify proof
            verify_cmd = [
                "docker", "exec", self.CONTAINER_NAME,
                "zokrates", "verify"
            ]
            r = subprocess.run(verify_cmd, capture_output=True, text=True)
            if r.returncode != 0:
                print(f"[ZKP][ERROR] Verify failed:\n{r.stderr}")
                return False

            print(f"[ZKP] VERIFIED OK")
            return True

        except Exception as e:
            print(f"[ZKP][ERROR] Exception: {type(e).__name__}: {e}")
            return False