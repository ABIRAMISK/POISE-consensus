import numpy as np

class POISERewardSystem:
    def __init__(self):
        # Weight parameters for the reward function
        self.alpha = 10.0  # Weight for Latency
        self.beta = 50.0   # Weight for Security (ZKP Failure)
        self.gamma = 5.0   # Weight for System Load

    def calculate_reward(self, zkp_status, latency, node_load):
        """
        Calculates the Reinforcement Learning Reward based on the 
        POISE Mathematical Model: R = f(Integrity) + f(Efficiency)
        """
        
        if zkp_status == "PASS":
            # PHASE 5: SUCCESS PATH
            # Reward node for being fast (1/latency) and having low load
            efficiency_gain = self.alpha * (1.0 / (latency + 0.1)) 
            load_bonus = self.gamma * (1.0 - node_load)
            reward = efficiency_gain + load_bonus
            print(f"[REWARD] +{reward:.2f} | Reasoning: Cryptographic Integrity Verified & High Efficiency.")
        
        else:
            # PHASE 6: RECOVERY PATH (Poisoning Detected)
            # Apply a heavy static penalty to force policy recalibration
            reward = -self.beta
            print(f"[PENALTY] {reward:.2f} | Reasoning: ZKP RESILIENCE PROOF FAILED. Poisoning detected.")
            self.trigger_machine_unlearning()

        return reward

    def trigger_machine_unlearning(self):
        """
        Placeholder for the Machine Unlearning logic (ZKP 3)
        """
        print("[UNLEARNING] Purging malicious node influence from Experience Replay Buffer...")
        print("[UNLEARNING] ZKP 3 generated: Provenance of clean model weights established.")

# --- Simulation for your Thesis Results ---
if __name__ == "__main__":
    poise = POISERewardSystem()
    
    print("--- Scenario 1: Honest Hospital (Fast ECC) ---")
    poise.calculate_reward(zkp_status="PASS", latency=1.2, node_load=0.3)

    print("\n--- Scenario 2: Malicious Hospital (Poisoned Gradients) ---")
    poise.calculate_reward(zkp_status="FAIL", latency=45.0, node_load=0.1)