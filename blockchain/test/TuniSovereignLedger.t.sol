
pragma solidity ^0.8.20;

import "forge-std/Test.sol";
import "../src/TuniSovereignLedger.sol";

contract TuniSovereignLedgerTest is Test {
    TuniSovereignLedger ledger;

    address owner = address(this);
    address agent = address(0x1234);
    address unauthorized = address(0x5678);

    bytes32 reportId = keccak256("report-001");
    bytes32 commitment = keccak256("report-data");
    bytes32 proofDigest = keccak256("zk-proof");

    function setUp() public {
        ledger = new TuniSovereignLedger();
        ledger.authorizeAgent(agent);
    }

    function testOwnerIsAuthorized() public view {
        assertTrue(ledger.authorizedAgents(owner));
    }

    function testAuthorizedAgentCanAnchorReceipt() public {
        vm.prank(agent);

        ledger.anchorReceipt(reportId, commitment, proofDigest);

        TuniSovereignLedger.ZKReceipt memory receipt =
            ledger.getReceipt(reportId);

        assertEq(receipt.reportId, reportId);
        assertEq(receipt.commitment, commitment);
        assertEq(receipt.proofDigest, proofDigest);
        assertEq(receipt.submittedBy, agent);
        assertEq(receipt.timestamp, block.timestamp);
    }

    function testUnauthorizedAgentCannotAnchorReceipt() public {
        vm.prank(unauthorized);

        vm.expectRevert("Agent not authorized");
        ledger.anchorReceipt(reportId, commitment, proofDigest);
    }

    function testCannotAnchorDuplicateReport() public {
        vm.prank(agent);
        ledger.anchorReceipt(reportId, commitment, proofDigest);

        vm.prank(agent);
        vm.expectRevert("Receipt already exists");
        ledger.anchorReceipt(reportId, commitment, proofDigest);
    }

    function testCannotAnchorZeroReportId() public {
        vm.prank(agent);

        vm.expectRevert("Invalid report ID");
        ledger.anchorReceipt(bytes32(0), commitment, proofDigest);
    }

    function testCannotAnchorZeroCommitment() public {
        vm.prank(agent);

        vm.expectRevert("Invalid commitment");
        ledger.anchorReceipt(reportId, bytes32(0), proofDigest);
    }

    function testCannotAnchorZeroProofDigest() public {
        vm.prank(agent);

        vm.expectRevert("Invalid proof digest");
        ledger.anchorReceipt(reportId, commitment, bytes32(0));
    }

    function testOwnerCanRevokeAgent() public {
        ledger.revokeAgent(agent);

        assertFalse(ledger.authorizedAgents(agent));
    }

    function testRevokedAgentCannotAnchorReceipt() public {
        ledger.revokeAgent(agent);

        vm.prank(agent);
        vm.expectRevert("Agent not authorized");
        ledger.anchorReceipt(reportId, commitment, proofDigest);
    }
}
