import numpy as np


class POISERewardSystem:
    def __init__(self):
        # Weight parameters for the reward function (Section 13.3, Equation 19)
        self.alpha = 10.0   # Weight for latency efficiency
        self.beta  = 50.0   # Weight for security penalty (ZKP failure)
        self.gamma = 5.0    # Weight for system load

    def calculate_reward(self, zkp_status, latency, node_load=0.3):
        """
        POISE Multi-Objective Reward Function (Equation 19 of the paper).

        Implements the three-branch reward structure:
            R_t = +10/latency + 5*(1-load)   if ZKP = PASS and ΔAcc > 0
            R_t = -25                          if ZKP = PASS and ΔAcc < 0
                                               (called externally by stealthy path)
            R_t = -50                          if ZKP = FAIL

        node_load defaults to 0.3 (moderate load) so that existing callers
        that pass only (zkp_status, latency) continue to work without change.
        """
        # Branch 1: ZKP firewall triggered — maximum penalty
        # This is the -50 path in Equation 19.
        if zkp_status == "FAIL":
            print(f"[PENALTY] {-self.beta:.2f} | "
                  f"Reasoning: ZKP FIREWALL TRIGGERED.")
            self.trigger_machine_unlearning()
            return -self.beta

        # Branch 2: ZKP passed — evaluate efficiency (latency + load)
        # Inverse latency rewards fast responses; avoids division by zero.
        efficiency_bonus = self.alpha * (1.0 / (latency + 0.001))

        # Higher load results in a smaller bonus (favours available nodes).
        resource_bonus = self.gamma * (1.0 - node_load)

        total_reward = efficiency_bonus + resource_bonus
        print(f"[REWARD] +{total_reward:.2f} | "
              f"Context: Fast Proof + High Availability.")
        return total_reward

    def trigger_machine_unlearning(self):
        """
        Placeholder for the Machine Unlearning logic (ZKP 3).
        In the full system this invokes the gradient-reversal rule:
            Θ_{t+1} ← Θ_t − η ∇L(D_malicious)
        """
        print("[UNLEARNING] Purging malicious node influence "
              "from Experience Replay Buffer...")
        print("[UNLEARNING] ZKP 3 generated: Provenance of "
              "clean model weights established.")


# --- Standalone test ---
if __name__ == "__main__":
    poise = POISERewardSystem()

    print("--- Scenario 1: Honest Hospital (Fast ECC) ---")
    poise.calculate_reward(zkp_status="PASS", latency=1.2, node_load=0.3)

    print("\n--- Scenario 2: Malicious Hospital (Poisoned Gradients) ---")
    poise.calculate_reward(zkp_status="FAIL", latency=45.0, node_load=0.1)

    print("\n--- Scenario 3: Stealthy node — called with 2-arg legacy signature ---")
    poise.calculate_reward("PASS", 0.85)   # node_load defaults to 0.3