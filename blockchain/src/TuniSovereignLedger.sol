
// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

contract TuniSovereignLedger {
    address public owner;

    mapping(address => bool) public authorizedAgents;

    struct ZKReceipt {
        bytes32 reportId;
        bytes32 commitment;
        bytes32 proofDigest;
        address submittedBy;
        uint256 timestamp;
    }

    mapping(bytes32 => ZKReceipt) public receipts;

    event AgentAuthorized(address indexed agent);
    event AgentRevoked(address indexed agent);

    event ReceiptAnchored(
        bytes32 indexed reportId,
        bytes32 commitment,
        bytes32 proofDigest,
        address indexed submittedBy,
        uint256 timestamp
    );

    modifier onlyOwner() {
        require(msg.sender == owner, "Not contract owner");
        _;
    }

    modifier onlyAuthorizedAgent() {
        require(authorizedAgents[msg.sender], "Agent not authorized");
        _;
    }

    constructor() {
        owner = msg.sender;
        authorizedAgents[msg.sender] = true;
        emit AgentAuthorized(msg.sender);
    }

    function authorizeAgent(address agent) external onlyOwner {
        require(agent != address(0), "Invalid agent address");
        require(!authorizedAgents[agent], "Already authorized");

        authorizedAgents[agent] = true;
        emit AgentAuthorized(agent);
    }

    function revokeAgent(address agent) external onlyOwner {
        require(agent != owner, "Cannot revoke owner");
        require(authorizedAgents[agent], "Agent not authorized");

        authorizedAgents[agent] = false;
        emit AgentRevoked(agent);
    }

    function anchorReceipt(
        bytes32 reportId,
        bytes32 commitment,
        bytes32 proofDigest
    ) external onlyAuthorizedAgent {
        require(reportId != bytes32(0), "Invalid report ID");
        require(commitment != bytes32(0), "Invalid commitment");
        require(proofDigest != bytes32(0), "Invalid proof digest");
        require(
            receipts[reportId].timestamp == 0,
            "Receipt already exists"
        );

        receipts[reportId] = ZKReceipt({
            reportId: reportId,
            commitment: commitment,
            proofDigest: proofDigest,
            submittedBy: msg.sender,
            timestamp: block.timestamp
        });

        emit ReceiptAnchored(
            reportId,
            commitment,
            proofDigest,
            msg.sender,
            block.timestamp
        );
    }

    function getReceipt(bytes32 reportId)
        external
        view
        returns (ZKReceipt memory)
    {
        require(
            receipts[reportId].timestamp != 0,
            "Receipt not found"
        );

        return receipts[reportId];
    }
}
