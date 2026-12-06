
pragma circom 2.2.0;

include "circomlib/circuits/poseidon.circom";

template SecretCommitment() {
    signal input secret;
    signal input reportId;
    signal input commitment;

    component hash = Poseidon(2);

    hash.inputs[0] <== secret;
    hash.inputs[1] <== reportId;

    hash.out === commitment;
}

component main {public [reportId, commitment]} = SecretCommitment();
