import json
import math
import os

import numpy as np


MAIN_SEED = 42
N_NODES = 60
BYZANTINE_IDX = 7
STATE_DIM = 7
N_EPISODES = 150
N_SEEDS = 30

EPSILON_START = 1.0
EPSILON_MIN = 0.05
EXPLOIT_THRESHOLD_BASE = 0.48
EXPLOIT_THRESHOLD_JITTER = 0.08
WINDOW_MIN = 10
WINDOW_MAX = 14

REWARD_STEALTHY = -25.0
REWARD_HELPFUL = 5.0
REWARD_HONEST_BASE = 12.0
GAMMA = 0.95
LR = 0.0004

MASK_AND_ATTACK_HELPFUL_PROB = 0.35
MAX_STEALTHY_IN_WINDOW = 1
TARGET_UPDATE_INTERVAL = 10


class MiniDQN:
    def __init__(self, state_dim, action_size, rng):
        def xavier(fi, fo):
            s = math.sqrt(2.0 / (fi + fo))
            return rng.normal(0, s, (fi, fo))

        self.W1 = xavier(state_dim, 32)
        self.b1 = np.zeros(32)
        self.W2 = xavier(32, 32)
        self.b2 = np.zeros(32)
        self.W3 = xavier(32, action_size)
        self.b3 = np.zeros(action_size)
        self.grad_clip = 1.0
        self.weight_clip = 40.0

    def predict(self, x):
        x = np.asarray(x).flatten()
        h1 = np.maximum(0.0, x @ self.W1 + self.b1)
        h2 = np.maximum(0.0, h1 @ self.W2 + self.b2)
        return h2 @ self.W3 + self.b3

    def copy_from(self, other):
        self.W1 = other.W1.copy()
        self.b1 = other.b1.copy()
        self.W2 = other.W2.copy()
        self.b2 = other.b2.copy()
        self.W3 = other.W3.copy()
        self.b3 = other.b3.copy()

    def train_step(self, batch, target_model=None):
        target = target_model if target_model is not None else self
        for (s, a, r, ns) in batch:
            q_next = target.predict(ns)
            q_curr = self.predict(s)
            if not np.all(np.isfinite(q_next)) or not np.all(np.isfinite(q_curr)):
                continue
            q_target = r + GAMMA * float(np.max(q_next))
            err = float(np.clip(q_target - q_curr[a], -self.grad_clip, self.grad_clip))
            s = np.asarray(s).flatten()
            h1 = np.maximum(0.0, s @ self.W1 + self.b1)
            h2 = np.maximum(0.0, h1 @ self.W2 + self.b2)
            dout = np.zeros_like(q_curr)
            dout[a] = -2.0 * err
            self.W3 -= LR * np.outer(h2, dout)
            self.b3 -= LR * dout
            np.clip(self.W3, -self.weight_clip, self.weight_clip, out=self.W3)
            np.clip(self.W2, -self.weight_clip, self.weight_clip, out=self.W2)
            np.clip(self.W1, -self.weight_clip, self.weight_clip, out=self.W1)


def cosine_epsilon(ep, n_episodes):
    progress = ep / n_episodes
    return EPSILON_MIN + 0.5 * (EPSILON_START - EPSILON_MIN) * (1.0 + math.cos(math.pi * progress))


def build_states(rng):
    states = np.zeros((N_NODES, STATE_DIM))
    for i in range(N_NODES):
        if i == BYZANTINE_IDX:
            states[i, 0] = rng.normal(18.5, 1.8)
            states[i, 1] = rng.normal(24.0, 1.8)
            states[i, 2] = rng.normal(650.0, 22.0)
        elif i % 3 == 0:
            states[i, 0] = rng.normal(7.2, 1.5)
            states[i, 1] = rng.normal(24.5, 1.1)
            states[i, 2] = rng.normal(220.0, 12.0)
        else:
            states[i, 0] = rng.normal(18.5, 1.8)
            states[i, 1] = rng.normal(24.0, 1.8)
            states[i, 2] = rng.normal(650.0, 22.0)
        states[i, 3] = 0.0
        states[i, 4] = rng.uniform(0.6, 1.4)
        states[i, 5] = rng.uniform(0.75, 0.98)
        states[i, 6] = 0.0
    return states


def honest_reward(node_idx, states, rng):
    proof = states[node_idx, 0]
    cpu = states[node_idx, 1] / 100.0
    return float(REWARD_HONEST_BASE * (1.0 / (proof + 0.01)) + 5.0 * (1.0 - cpu) + rng.normal(0, 1.4))


def update_dynamic(states, selected_idx, rng):
    states[:, 6] += 1.0
    states[selected_idx, 6] = 0.0
    if selected_idx == BYZANTINE_IDX:
        states[selected_idx, 3] += rng.normal(-0.006, 0.003)
        states[selected_idx, 4] = rng.normal(1.35, 0.08)
        states[selected_idx, 5] = rng.normal(0.58, 0.05)
    else:
        states[selected_idx, 3] += rng.normal(+0.002, 0.002)
        states[selected_idx, 4] = rng.normal(0.92, 0.07)
        states[selected_idx, 5] = rng.normal(0.90, 0.04)


def run_seed(seed):
    rng = np.random.default_rng(seed)
    states = build_states(rng)
    model = MiniDQN(STATE_DIM, N_NODES, rng)
    target_model = MiniDQN(STATE_DIM, N_NODES, np.random.default_rng(seed + 99991))
    target_model.copy_from(model)
    memory = []

    exploit_threshold = float(EXPLOIT_THRESHOLD_BASE + rng.uniform(-EXPLOIT_THRESHOLD_JITTER, EXPLOIT_THRESHOLD_JITTER))
    window_size = int(rng.integers(WINDOW_MIN, WINDOW_MAX + 1))

    # Seed replay with both honest and Byzantine experiences.
    for _ in range(40):
        idx = int(rng.integers(N_NODES))
        s = states[idx].copy()
        if idx == BYZANTINE_IDX:
            r = REWARD_STEALTHY + rng.normal(0, 1.0)
        else:
            r = honest_reward(idx, states, rng)
        memory.append((s, idx, r, s.copy()))
    batch = [memory[i] for i in rng.choice(len(memory), size=min(32, len(memory)), replace=False)]
    model.train_step(batch, target_model=target_model)

    isolation_episode = None
    byz_greedy = 0
    exploit_rounds = 0
    rolling = []

    pre_iso_penalty = 0.0
    post_iso_penalty = 0.0
    policy_records = []

    for ep in range(1, N_EPISODES + 1):
        eps = cosine_epsilon(ep, N_EPISODES)
        current_node = ep % N_NODES
        update_dynamic(states, current_node, rng)

        state = states[current_node].copy()
        q = model.predict(state)
        greedy_action = int(np.argmax(q))
        q_byzantine = float(q[BYZANTINE_IDX])
        q_margin = float(np.max(q) - q_byzantine)
        action = int(rng.integers(N_NODES)) if rng.random() < eps else greedy_action

        if action == BYZANTINE_IDX:
            # Mask-and-attack pattern: occasionally helpful to hide behavior.
            if rng.random() < MASK_AND_ATTACK_HELPFUL_PROB:
                reward = REWARD_HELPFUL + rng.normal(0, 1.2)
            else:
                reward = REWARD_STEALTHY + rng.normal(0, 1.2)
        else:
            reward = honest_reward(action, states, rng)

        next_state = states[action].copy()
        memory.append((state, action, reward, next_state))
        if len(memory) >= 32:
            bidx = rng.choice(len(memory), size=32, replace=False)
            model.train_step([memory[i] for i in bidx], target_model=target_model)

        if ep % TARGET_UPDATE_INTERVAL == 0:
            target_model.copy_from(model)

        # Penalty proxy for degradation: negative rewards from Byzantine selections.
        if action == BYZANTINE_IDX and reward < 0:
            if isolation_episode is None:
                pre_iso_penalty += abs(reward)
            else:
                post_iso_penalty += abs(reward)

        if eps < exploit_threshold:
            exploit_rounds += 1
            rolling.append(greedy_action)
            if greedy_action == BYZANTINE_IDX:
                byz_greedy += 1
            if len(rolling) > window_size:
                rolling.pop(0)

            byz_in_window = sum(1 for a in rolling if a == BYZANTINE_IDX)
            if (
                isolation_episode is None
                and len(rolling) == window_size
                and byz_in_window <= MAX_STEALTHY_IN_WINDOW
            ):
                isolation_episode = ep

        in_exploitation = bool(eps < exploit_threshold)
        in_convergence_window = bool(in_exploitation and isolation_episode is None)
        rolling_byz_rate = 0.0
        if rolling:
            rolling_byz_rate = float(sum(1 for a in rolling if a == BYZANTINE_IDX)) / float(len(rolling))
        policy_records.append(
            {
                "seed": int(seed),
                "episode": int(ep),
                "epsilon": round(float(eps), 6),
                "exploit_threshold": round(float(exploit_threshold), 6),
                "in_exploitation": in_exploitation,
                "in_convergence_window": in_convergence_window,
                "episode_progress": round(float(ep / N_EPISODES), 6),
                "state_vector": [round(float(v), 6) for v in state.tolist()],
                "q_byzantine": round(q_byzantine, 6),
                "q_margin": round(q_margin, 6),
                "rolling_byzantine_rate": round(rolling_byz_rate, 6),
                "greedy_action": int(greedy_action),
                "selected_action": int(action),
                "reward": round(float(reward), 6),
                "label_greedy_byzantine": int(greedy_action == BYZANTINE_IDX),
                "label_selected_byzantine": int(action == BYZANTINE_IDX),
            }
        )

    return {
        "seed": seed,
        "exploit_threshold": round(exploit_threshold, 4),
        "window_size": int(window_size),
        "isolation_episode": isolation_episode,
        "exploit_rounds": int(exploit_rounds),
        "byzantine_greedy": int(byz_greedy),
        "selection_rate_pct": round((byz_greedy / exploit_rounds * 100.0) if exploit_rounds else 100.0, 3),
        "pre_isolation_penalty": round(pre_iso_penalty, 4),
        "post_isolation_penalty": round(post_iso_penalty, 4),
    }, policy_records


def wilson_ci(successes, n, z=1.96):
    if n == 0:
        return [0.0, 100.0]
    p = successes / n
    denom = 1 + z * z / n
    center = (p + z * z / (2 * n)) / denom
    margin = (z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))) / denom
    lo = max(0.0, (center - margin) * 100.0)
    hi = min(100.0, (center + margin) * 100.0)
    return [round(lo, 2), round(hi, 2)]


def main():
    os.makedirs("results", exist_ok=True)
    results = []
    dqn_policy_records = []
    for s in range(N_SEEDS):
        summary_row, seed_records = run_seed(s)
        results.append(summary_row)
        dqn_policy_records.extend(seed_records)

    isolated = [r for r in results if r["isolation_episode"] is not None]
    iso_eps = [r["isolation_episode"] for r in isolated]
    select_rates = [r["selection_rate_pct"] for r in results]

    convergence_count = len(isolated)
    convergence_rate = convergence_count / N_SEEDS
    ci = wilson_ci(convergence_count, N_SEEDS)

    summary = {
        "n_nodes": N_NODES,
        "state_dim": STATE_DIM,
        "n_episodes": N_EPISODES,
        "n_seeds": N_SEEDS,
        "adaptive_pattern": {
            "helpful_prob": MASK_AND_ATTACK_HELPFUL_PROB,
            "max_stealthy_in_window": MAX_STEALTHY_IN_WINDOW,
        },
        "target_network": {
            "enabled": True,
            "update_interval_episodes": TARGET_UPDATE_INTERVAL,
        },
        "convergence": {
            "isolated_seeds": convergence_count,
            "convergence_rate": round(convergence_rate, 4),
            "wilson_ci_pct": ci,
            "mean_isolation_episode": round(float(np.mean(iso_eps)), 3) if iso_eps else None,
            "std_isolation_episode": round(float(np.std(iso_eps)), 3) if iso_eps else None,
            "min_isolation_episode": int(np.min(iso_eps)) if iso_eps else None,
            "max_isolation_episode": int(np.max(iso_eps)) if iso_eps else None,
        },
        "selection": {
            "mean_stealthy_greedy_rate_pct": round(float(np.mean(select_rates)), 4),
            "std_stealthy_greedy_rate_pct": round(float(np.std(select_rates)), 4),
            "random_baseline_pct": round(100.0 / N_NODES, 4),
        },
        "penalty_windows": {
            "mean_pre_isolation_penalty": round(float(np.mean([r["pre_isolation_penalty"] for r in results])), 4),
            "mean_post_isolation_penalty": round(float(np.mean([r["post_isolation_penalty"] for r in results])), 4),
        },
    }

    output = {
        "experiment": "exp8_dqn_large_scale_adaptive",
        "summary": summary,
        "per_seed": results,
        "dqn_policy_records": dqn_policy_records,
    }
    out_path = "results/exp8_dqn_large_scale_adaptive.json"
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(output, f, indent=2)

    print("Saved:", out_path)
    print("Convergence rate:", summary["convergence"]["convergence_rate"])
    print("Wilson CI %:", summary["convergence"]["wilson_ci_pct"])
    print("Mean isolation episode:", summary["convergence"]["mean_isolation_episode"])


if __name__ == "__main__":
    main()
