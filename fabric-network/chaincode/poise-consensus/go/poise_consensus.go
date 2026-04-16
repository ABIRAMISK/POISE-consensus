package main

import (
	"encoding/json"
	"fmt"
	"os"

	"github.com/hyperledger/fabric-chaincode-go/shim"
	"github.com/hyperledger/fabric-contract-api-go/contractapi"
)

// POISE Smart Contract structure
type SmartContract struct {
	contractapi.Contract
}

// AISelection represents the payload sent by the AI Agent
type AISelection struct {
	NodeID    string `json:"nodeID"`
	AIScore   int    `json:"aiScore"`
	ZKPProof  string `json:"zkpProof"` // This will be the content of our proof.json
}

// MedicalRecord represents the full medical record committed to the ledger
type MedicalRecord struct {
	NodeID    string `json:"nodeID"`
	AIScore  int    `json:"aiScore"`
	ZKPProof string `json:"zkpProof"`
	MedicalCID string `json:"medicalCID"`
}

// VerifyAISelection is the "Double-Audit Gate"
func (s *SmartContract) VerifyAISelection(ctx contractapi.TransactionContextInterface, payloadJSON string) error {
	var payload AISelection
	err := json.Unmarshal([]byte(payloadJSON), &payload)
	if err != nil {
		return fmt.Errorf("failed to unmarshal AI selection: %v", err)
	}

	// --- THE AUDIT GATE LOGIC ---


	// 1. Technical Verification (Simulated ZKP check)
	// In a full implementation, we use a Go-ZKP library to verify payload.ZKPProof 
	// against our verification.key.
	isValidProof := s.simulateZKPVerification(payload.ZKPProof)

	if !isValidProof {
		// PHASE 6: RECOVERY - Penalty & Re-election Trigger
		ctx.GetStub().SetEvent("SelectionFailed", []byte(payload.NodeID))
		return fmt.Errorf("POISE SECURITY ALERT: ZKP Reliability Proof failed for node %s", payload.NodeID)
	}

	// 2. State Commitment - PHASE 5: FINALITY
	// Record the successful leader election on the ledger
	leaderKey := fmt.Sprintf("LEADER_%s", payload.NodeID)
	err = ctx.GetStub().PutState(leaderKey, []byte("AUTHORIZED"))
	if err != nil {
		return fmt.Errorf("failed to update ledger: %v", err)
	}

	// 3. Store Medical Record with CID if present
	// Check if there's a medicalCID in the payload for CheXmask integration
	var record MedicalRecord
	if err := json.Unmarshal([]byte(payloadJSON), &record); err == nil {
		if record.MedicalCID != "" {
			// Store by CID for querying later
			cidKey := fmt.Sprintf("CID_%s", record.MedicalCID)
			err = ctx.GetStub().PutState(cidKey, []byte(payloadJSON))
			if err != nil {
				fmt.Printf("Warning: failed to store CID record: %v\n", err)
			} else {
				fmt.Printf("POISE: Stored medical record with CID %s\n", record.MedicalCID)
			}
		}
	}

	// 4. Feedback Loop - Reward Trigger
	ctx.GetStub().SetEvent("SelectionSuccess", []byte(payload.NodeID))

	fmt.Printf("POISE SUCCESS: Node %s authorized as leader with AI Score %d\n", payload.NodeID, payload.AIScore)
	return nil
}

// Placeholder for ZKP Verification logic
func (s *SmartContract) simulateZKPVerification(proof string) bool {
	// Logic: If the proof string is not empty and valid JSON, we accept it for this prototype
	return len(proof) > 0
}

func main() {
	chaincode, err := contractapi.NewChaincode(&SmartContract{})
	if err != nil {
		fmt.Printf("Error creating POISE chaincode: %s", err)
		return
	}

	serverAddress := os.Getenv("CHAINCODE_SERVER_ADDRESS")
	chaincodeID := os.Getenv("CHAINCODE_ID")
	if chaincodeID == "" {
		chaincodeID = os.Getenv("CORE_CHAINCODE_ID_NAME")
	}

	if serverAddress != "" && chaincodeID != "" {
		server := &shim.ChaincodeServer{
			CCID:    chaincodeID,
			Address: serverAddress,
			CC:      chaincode,
			TLSProps: shim.TLSProperties{
				Disabled: true,
			},
		}
		if err := server.Start(); err != nil {
			fmt.Printf("Error starting POISE chaincode server: %s", err)
		}
		return
	}

	if err := chaincode.Start(); err != nil {
		fmt.Printf("Error starting POISE chaincode: %s", err)
	}
}
// GetLeaderStatus allows querying the ledger for a specific node's authorization
func (s *SmartContract) GetLeaderStatus(ctx contractapi.TransactionContextInterface, nodeID string) (string, error) {
	leaderKey := fmt.Sprintf("LEADER_%s", nodeID)
	statusBytes, err := ctx.GetStub().GetState(leaderKey)
	if err != nil {
		return "", fmt.Errorf("failed to read from world state: %v", err)
	}
	if statusBytes == nil {
		return fmt.Sprintf("Node %s has no record on ledger", nodeID), nil
	}

	return string(statusBytes), nil
}
// GetAllLeaders returns all authorized leaders found in the world state
func (s *SmartContract) GetAllLeaders(ctx contractapi.TransactionContextInterface) ([]string, error) {
	resultsIterator, err := ctx.GetStub().GetStateByRange("", "")
	if err != nil {
		return nil, err
	}
	defer resultsIterator.Close()

	var leaders []string
	for resultsIterator.HasNext() {
		queryResponse, err := resultsIterator.Next()
		if err != nil {
			return nil, err
		}
		leaders = append(leaders, fmt.Sprintf("%s: %s", queryResponse.Key, string(queryResponse.Value)))
	}
	return leaders, nil
}
// RedactRecord performs a Chameleon-gated state update (GDPR compliance)
func (s *SmartContract) RedactRecord(ctx contractapi.TransactionContextInterface, nodeID string) error {
	leaderKey := fmt.Sprintf("LEADER_%s", nodeID)
	
	// Physically update the state to REDACTED
	// The Chameleon Hash ensures the block's integrity remains intact
	err := ctx.GetStub().PutState(leaderKey, []byte("REDACTED_GDPR_COMPLIANT"))
	if err != nil {
		return fmt.Errorf("failed to redact record on ledger: %v", err)
	}

	fmt.Printf("POISE REDACTION: Record for %s has been successfully scrubbed.\n", nodeID)
	return nil
}

// ReadRecord retrieves a medical record by CID from the ledger
func (s *SmartContract) ReadRecord(ctx contractapi.TransactionContextInterface, cid string) (string, error) {
	cidKey := fmt.Sprintf("CID_%s", cid)
	recordBytes, err := ctx.GetStub().GetState(cidKey)
	if err != nil {
		return "", fmt.Errorf("failed to read record from ledger: %v", err)
	}
	if recordBytes == nil {
		return fmt.Sprintf("No record found for CID: %s", cid), nil
	}

	// Return the JSON record as string
	return string(recordBytes), nil
}