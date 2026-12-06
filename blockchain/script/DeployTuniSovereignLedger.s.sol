
pragma solidity ^0.8.20;

import "forge-std/Script.sol";
import "../src/TuniSovereignLedger.sol";

contract DeployTuniSovereignLedger is Script {
    function run() external returns (TuniSovereignLedger ledger) {
        vm.startBroadcast();

        ledger = new TuniSovereignLedger();

        vm.stopBroadcast();
    }
}
