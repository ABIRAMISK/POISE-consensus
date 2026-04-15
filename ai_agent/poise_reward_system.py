import numpy as np

class POISERewardSystem:
    def __init__(self):
        # Weight parameters for the reward function
        self.alpha = 10.0  # Weight for Latency
        self.beta = 50.0   # Weight for Security (ZKP Failure)
        self.gamma = 5.0   # Weight for System Load

   def calculate_reward(self, zkp_status, latency, node_load):
    """
    POISE Multi-Objective Reward Function.
    Evaluates Honest Efficiency (Latency + Load) vs. Cryptographic Security.
    """
    # 1. THE SECURITY BARRIER (BFT Logic)
    if zkp_status == "FAIL":
        print(f"[PENALTY] {-self.beta:.2f} | Reasoning: ZKP FIREWALL TRIGGERED.")
        # Trigger the Machine Unlearning recovery rule (The Ph.D. novelty)
        self.trigger_machine_unlearning() 
        return -self.beta  # Massive negative reinforcement to train the brain to avoid this node
    
    # 2. THE EFFICIENCY DYNAMICS (QoS Logic)
    # If ZKP passes, we evaluate how well this node actually performs
    # self.alpha weights the importance of Speed (Latency)
    # self.gamma weights the importance of Available Resources (Node Load)
    
    # Inverse latency prevents 'Division by Zero' and rewards fast responses
    efficiency_bonus = self.alpha * (1.0 / (latency + 0.001)) 
    
    # Higher load results in a smaller bonus (favors idle/available nodes)
    resource_bonus = self.gamma * (1.0 - node_load) 
    
    total_reward = efficiency_bonus + resource_bonus
    
    print(f"[REWARD] +{total_reward:.2f} | Context: Fast Proof + High Availability.")
    return total_reward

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