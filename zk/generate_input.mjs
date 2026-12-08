import { buildPoseidon } from "circomlibjs";
import fs from "fs";
import crypto from "crypto";

const FIELD = 21888242871839275222246405745257275088548364400416034343698204186575808495617n;

const reportIdHex = process.argv[2];

if (!reportIdHex || !/^0x[0-9a-fA-F]{64}$/.test(reportIdHex)) {
    throw new Error("Un report_id valide de 32 octets est obligatoire.");
}

const secret = process.env.ZK_SECRET || "123456789";

const reportIdBytes = Buffer.from(reportIdHex.slice(2), "hex");
const digest = crypto.createHash("sha256").update(reportIdBytes).digest();
const reportId = (BigInt("0x" + digest.toString("hex")) % FIELD).toString();

const poseidon = await buildPoseidon();

const commitment = poseidon.F.toString(
    poseidon([secret, reportId])
);

const input = {
    secret,
    reportId,
    commitment
};

fs.writeFileSync(
    "input.json",
    JSON.stringify(input, null, 2)
);

console.log("Input generated successfully");
console.log("Report ID field:", reportId);
console.log("Commitment:", commitment);
