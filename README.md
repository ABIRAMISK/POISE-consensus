# AI-powered-consensus
graph TD
    %% PHASE 0: DATA SETUP
    subgraph Phase_0_Data [Phase 0: Off-chain Data Setup]
        A[Patient Medical Data] -->|Encrypted Upload| B[IPFS Storage]
        B -->|CID Generated| C[Hyperledger Ledger: Pointer + CH Reference]
    end

    %% TRIGGER & INITIATION (The Strategic Fork)
    C --> D{CONSENSUS INITIATION}
    D -->|Path A: Routine EHR| E[Incremental Update Request]
    D -->|Path B: Regulatory EHR| F[Redaction/Revocation Request]
    D -->|Path C: Clinical Research| G[Federated Learning Round]

    %% PHASE 1: RELIABLE SELECTION
    E & F & G --> H[AI Agent: DQN Inference]
    H -->|Verify Selection Policy| I[ZKP 1: Reliability Proof]
    I -->|Verified Logic| J[Candidate Leader Node]

    %% PHASE 2: LEADERSHIP HANDSHAKE
    J --> K[Identity/Stake Challenge]
    K --> L[ZKP 1.5: Identity & Eligibility Proof]

    %% PHASE 3: EXECUTION (Three-Way Path)
    L -->|Authorized| M{Task Context?}
    
    %% Standard Path
    M -->|Path A| N[Standard Append: New CID Linked to History]
    
    %% Redaction Path
    M -->|Path B| O[Redaction: Node applies Chameleon Trapdoor]
    
    %% Training Path (Attack Zone)
    M -->|Path C| P{Node Behavior}
    P -->|Honest| Q[Compute Valid Gradients]
    P -->|Malicious| R[POISONING ATTACK: Distort Weights]

    %% THE RESILIENCE FIREWALL
    N & O & Q & R --> S[ZKP 2: RESILIENCE PROOF]

    %% PHASE 4: THE GATEKEEPER
    S --> T{DOUBLE AUDIT GATE: <br/> Verify ZKP 1, 1.5, 2}
    
    T -->|PASS| U[COMMITMENT PHASE]
    T -->|FAIL| V[REJECTION PHASE]

    %% PHASE 5: FINALITY & SUCCESS
    subgraph Phase_5_Success [Phase 5: Success & Finality]
        U --> U1[Update Ledger: Version CID / CH Collision]
        U1 --> U2[Finalize Global State]
        U2 --> U3[Positive Reward to AI Agent]
    end
    %% PHASE 6: RECOVERY & ACTIVE RESILIENCE
    subgraph Phase_6_Recovery [Phase 6: Active Resilience]
        V --> V1[Slash Stake & Blacklist Node]
        V1 --> V2[MACHINE UNLEARNING: Purge Poison]
        V2 --> V3[ZKP 3: Unlearning Proof]
        V3 --> V4[Negative Penalty to AI Agent]
        V4 --> V5[POLICY RECALIBRATION: Weight Shift]
        V5 --> V6[ADAPTIVE RE-ELECTION: Instant Pivot]
    end

    %% LOOPS
    U3 -->|Reinforce| H
    V6 -->|Pivot| H

    %% HISTORY TRACKING LOGIC
    U2 -.->|Audit Trail| C
<img width="4792" height="8191" alt="ZKP-Driven Patient Data-2026-02-24-082353" src="https://github.com/user-attachments/assets/995844e2-a136-49cb-8275-d50a287ff91c" />
    
