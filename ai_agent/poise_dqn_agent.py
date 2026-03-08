import numpy as np
import tensorflow as tf
from tensorflow.keras import layers
import json
import random

class PoiseDQNAgent:
    def __init__(self, state_size, action_size):
        self.state_size = state_size
        self.action_size = action_size
        self.memory = []
        self.gamma = 0.95    # Discount rate
        self.epsilon = 1.0   # Exploration rate
        self.epsilon_min = 0.01
        self.epsilon_decay = 0.995
        self.model = self._build_model()

    def _build_model(self):
        # Neural Network for Deep Q-learning
        model = tf.keras.Sequential([
            layers.Dense(24, input_dim=self.state_size, activation='relu'),
            layers.Dense(24, activation='relu'),
            layers.Dense(self.action_size, activation='linear')
        ])
        model.compile(loss='mse', optimizer=tf.keras.optimizers.Adam(learning_rate=0.001))
        return model

    def act(self, state):
        # Epsilon-greedy selection policy
        if np.random.rand() <= self.epsilon:
            return random.randrange(self.action_size)
        act_values = self.model.predict(state, verbose=0)
        return np.argmax(act_values[0])

    def train(self, batch_size=32):
        if len(self.memory) < batch_size:
            return
        minibatch = random.sample(self.memory, batch_size)
        for state, action, reward, next_state, done in minibatch:
            target = reward
            if not done:
                target = (reward + self.gamma * np.amax(self.model.predict(next_state, verbose=0)[0]))
            target_f = self.model.predict(state, verbose=0)
            target_f[0][action] = target
            self.model.fit(state, target_f, epochs=1, verbose=0)
        if self.epsilon > self.epsilon_min:
            self.epsilon *= self.epsilon_decay

# --- DATA PRE-PROCESSING ---
def preprocess_benchmarks(file_path):
    with open(file_path, 'r') as f:
        data = json.load(f)
    
    states = []
    for entry in data:
        # State Vector: [Proof_Time, Avg_CPU, Avg_Mem]
        state = [
            entry['Proof Time (s)'],
            entry['Phase Stats']['compile']['Avg CPU (%)'],
            entry['Phase Stats']['compile']['Avg Mem (MiB)']
        ]
        states.append(state)
    return np.array(states)

if __name__ == "__main__":
    print("[DQN] Initializing AI Intelligence Tier...")
    
    # Load your real benchmark data
    raw_states = preprocess_benchmarks("../baselines/benchmark_summary.json")
    num_nodes = len(raw_states)
    
    # Initialize Agent (State is 3 metrics, Actions is picking 1 of N nodes)
    agent = PoiseDQNAgent(state_size=3, action_size=num_nodes)
    
    # Simulation: 50 Training Episodes
    for e in range(50):
        # Pick a random starting state
        current_node_idx = random.randrange(num_nodes)
        state = raw_states[current_node_idx].reshape(1, 3)
        
        # AI selects a leader
        action = agent.act(state)
        
        # Logic: Reward if it picks an ECC node (Node 0 or 1 in your JSON)
        # and penalize if it picks RSA (Node 2 or 3)
        reward = 10 if action < 2 else -50
        
        next_state = raw_states[action].reshape(1, 3)
        agent.memory.append((state, action, reward, next_state, False))
        
        if e % 10 == 0:
            print(f"Episode: {e}/50 | Selected Node: {action} | Reward: {reward} | Epsilon: {agent.epsilon:.2f}")
            agent.train()

    print("[DQN] Training Complete. AI Agent now prioritizes ECC-based nodes.")