"use strict";
var __importDefault = (this && this.__importDefault) || function (mod) {
    return (mod && mod.__esModule) ? mod : { "default": mod };
};
Object.defineProperty(exports, "__esModule", { value: true });
// frontend/index.ts
const ws_1 = __importDefault(require("ws"));
const stream_client_1 = require("./stream_client");
// Bind WebSocket to global scope for headless node use
global.WebSocket = ws_1.default;
async function testFrontendStream() {
    console.log("=== STARTING FRONTEND STREAM WORKSPACE TEST ===");
    // Define the custom connection parameters safely outside the class layout
    const connectionOptions = {
        headers: {
            "Origin": "http://localhost:3000",
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"
        }
    };
    // session_id: test_session_123, patient_id: 2
    // Pass options as the third parameter cleanly! No private hacking.
    const client = new stream_client_1.RealTimeVoiceAgentClient("test_session_123", 2, connectionOptions);
    console.log("[INITIALIZING] Attempting connection to backend WebSocket...");
    await client.connectPipeline();
    // Keep it alive for 10 seconds to process traffic, then close cleanly
    setTimeout(() => {
        console.log("\n[TEST TIMEOUT] Tearing down streaming client...");
        client.disconnectPipeline();
        process.exit(0);
    }, 10000);
}
testFrontendStream();
