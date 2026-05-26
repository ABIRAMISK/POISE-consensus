import os
import csv
import subprocess
import numpy as np
import hashlib
from PIL import Image

class CheXmaskProcessor:
    def __init__(self, dataset_dir=None):
        self.BJJ_PRIME = 21888242871839275222246405745257275088548364400416034343698204186575808495617
        self.CONTAINER_NAME = "zokrates-poise"
        self.CIRCUIT_PATH = "/home/zokrates/code/reliability_proof.zok"
        self.WORKDIR = "/home/zokrates/code"
        default_dir = os.environ.get("CHEXMASK_DATASET_DIR", "")
        self.dataset_dir = dataset_dir or default_dir

    def _normalize_mask(self, mask_array):
        """Convert loaded arrays into a binary uint8 mask."""
        arr = np.asarray(mask_array)
        if arr.ndim == 3:
            arr = arr[..., 0]
        arr = np.nan_to_num(arr.astype(np.float32), nan=0.0)
        # Handle datasets using either {0,1} or {0,255} mask conventions.
        if arr.max(initial=0.0) > 1.0:
            arr = arr / 255.0
        return (arr > 0.5).astype(np.uint8)

    def _candidate_mask_files(self):
        if not self.dataset_dir:
            return []
        if not os.path.isdir(self.dataset_dir):
            return []

        candidates = []
        allowed_exts = {".npy", ".npz", ".png", ".jpg", ".jpeg"}
        preferred = []
        others = []
        for root, _, files in os.walk(self.dataset_dir):
            for name in files:
                ext = os.path.splitext(name)[1].lower()
                if ext in allowed_exts:
                    full = os.path.join(root, name)
                    lowered = name.lower()
                    if "mask" in lowered:
                        preferred.append(full)
                    else:
                        others.append(full)
        preferred.sort()
        others.sort()
        return preferred + others

    def _candidate_csv_files(self):
        if not self.dataset_dir or not os.path.isdir(self.dataset_dir):
            return []
        csv_files = []
        for root, _, files in os.walk(self.dataset_dir):
            for name in files:
                if os.path.splitext(name)[1].lower() == ".csv":
                    csv_files.append(os.path.join(root, name))
        csv_files.sort()
        return csv_files

    def _decode_rle_mask(self, rle, height, width):
        """Decode run-length encoding into a binary mask."""
        mask = np.zeros(int(height) * int(width), dtype=np.uint8)
        tokens = str(rle).strip().split()
        if not tokens:
            return mask.reshape((int(height), int(width)))

        # RLE convention is 1-based start index followed by run length.
        for i in range(0, len(tokens) - 1, 2):
            start = int(tokens[i]) - 1
            length = int(tokens[i + 1])
            end = max(start, 0) + max(length, 0)
            start = max(start, 0)
            end = min(end, mask.size)
            mask[start:end] = 1
        return mask.reshape((int(height), int(width)))

    def _load_mask_from_csv_row(self, row):
        height = int(float(row.get("Height", 0) or 0))
        width = int(float(row.get("Width", 0) or 0))
        if height <= 0 or width <= 0:
            raise ValueError("CSV row missing valid Height/Width columns.")

        for key in ["Left Lung", "Right Lung", "Heart"]:
            value = row.get(key, "")
            if value and str(value).strip().lower() not in {"nan", "none"}:
                return self._decode_rle_mask(value, height=height, width=width)
        raise ValueError("CSV row did not contain any supported mask RLE columns.")

    def _load_chexmask_entry_from_csv(self, sample_index=0):
        csv_files = self._candidate_csv_files()
        if not csv_files:
            raise FileNotFoundError("No CSV files discovered for CheXmask RLE loading.")

        # Choose the first dataset file for deterministic behavior.
        selected_csv = csv_files[0]
        wanted = int(sample_index)
        if wanted < 0:
            wanted = 0

        row = None
        with open(selected_csv, "r", encoding="utf-8", newline="") as f:
            reader = csv.DictReader(f)
            for i, candidate in enumerate(reader):
                if i == wanted:
                    row = candidate
                    break
        if row is None:
            raise IndexError(
                f"sample_index {wanted} out of range for CSV {selected_csv}. "
                "Use a smaller --sample-index or inspect row count."
            )

        mask = self._load_mask_from_csv_row(row)
        source = f"{selected_csv}::Path={row.get('Path', 'unknown')}"
        return self._normalize_mask(mask), source

    def load_chexmask_entry(self, sample_index=0):
        """
        Load one real mask from a local CheXmask dataset directory.
        Supported inputs:
        - .npy/.npz/.png/.jpg/.jpeg mask files
        - CheXmask annotation CSV files with RLE masks in columns such as
          Left Lung/Right Lung/Heart plus Height/Width.
        """
        files = self._candidate_mask_files()
        if not files:
            return self._load_chexmask_entry_from_csv(sample_index=sample_index)

        idx = int(sample_index) % len(files)
        selected = files[idx]
        ext = os.path.splitext(selected)[1].lower()

        if ext == ".npy":
            raw = np.load(selected)
        elif ext == ".npz":
            archive = np.load(selected)
            if not archive.files:
                raise ValueError(f"NPZ file has no arrays: {selected}")
            raw = archive[archive.files[0]]
        else:
            raw = np.array(Image.open(selected).convert("L"))

        mask = self._normalize_mask(raw)
        return mask, selected

    def process_segmentation(self, mask_array):
        """
        Takes a CheXmask segmentation (e.g., Lung Mask),
        hashes it, and prepares it for the ZKP circuit.
        """
        mask_bytes = mask_array.tobytes()
        cid = hashlib.sha256(mask_bytes).hexdigest()
        witness_value = int(cid, 16) % self.BJJ_PRIME
        return witness_value, cid

    def _simulate_anatomical_mask(self, size=224):
        """Create a deterministic lung-like binary mask for synthetic fallback."""
        h = int(size)
        w = int(size)
        y, x = np.ogrid[:h, :w]

        # Lung lobes as two offset ellipses plus a small mediastinum bridge.
        left_lung = (((x - w * 0.34) / (w * 0.18)) ** 2 + ((y - h * 0.52) / (h * 0.30)) ** 2) <= 1.0
        right_lung = (((x - w * 0.66) / (w * 0.18)) ** 2 + ((y - h * 0.52) / (h * 0.30)) ** 2) <= 1.0
        bridge = (((x - w * 0.50) / (w * 0.09)) ** 2 + ((y - h * 0.60) / (h * 0.10)) ** 2) <= 1.0

        mask = (left_lung | right_lung | bridge).astype(np.uint8)
        return mask

    def simulate_chexmask_entry(self):
        """Generates an anatomy-like 224x224 fallback mask when real data is unavailable."""
        return self._simulate_anatomical_mask(size=224)

    def extract_resilience_vector(self, mask_array, cid_hex=None, vector_dim=5):
        """
        Build a bounded vector from real mask statistics for resilience checks.
        Output values are integers in [1, 20] to remain compatible with the
        existing resilience thresholding logic.
        """
        mask = self._normalize_mask(mask_array)
        h, w = mask.shape
        total = float(max(h * w, 1))

        # 1) Occupancy ratio (how much anatomy is segmented)
        occupancy = float(mask.sum()) / total

        # 2) Row/column spread mismatch as a coarse shape anisotropy proxy
        row_profile = mask.mean(axis=1)
        col_profile = mask.mean(axis=0)
        anisotropy = abs(float(row_profile.std()) - float(col_profile.std()))

        # 3) Edge transition density as a contour complexity proxy
        vert_edges = float(np.abs(np.diff(mask, axis=0)).sum())
        hor_edges = float(np.abs(np.diff(mask, axis=1)).sum())
        edge_density = (vert_edges + hor_edges) / total

        # 4) Left-right asymmetry proxy
        half = w // 2
        if half > 0:
            left = float(mask[:, :half].mean())
            right = float(mask[:, w - half:].mean())
            asymmetry = abs(left - right)
        else:
            asymmetry = 0.0

        # 5) Hash-derived micro-jitter preserves uniqueness per case without
        # relying on synthetic random numbers.
        if cid_hex is None:
            cid_hex = hashlib.sha256(mask.tobytes()).hexdigest()
        hash_tail = int(cid_hex[-4:], 16) / 65535.0

        raw_values = [occupancy, anisotropy, edge_density, asymmetry, hash_tail]

        # Fixed scales keep values in a meaningful 1..20 range for the current
        # resilience circuit limit checks.
        scales = [20.0, 80.0, 15.0, 80.0, 20.0]
        bounded = [int(np.clip(round(v * s), 1, 20)) for v, s in zip(raw_values, scales)]

        if vector_dim <= len(bounded):
            return bounded[:vector_dim]
        return bounded + [1] * (vector_dim - len(bounded))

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