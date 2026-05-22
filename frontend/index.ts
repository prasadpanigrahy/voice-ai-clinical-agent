// frontend/index.ts
import WebSocket from 'ws';
import { RealTimeVoiceAgentClient } from "./stream_client";

// Bind WebSocket to global scope for headless node use
(global as any).WebSocket = WebSocket;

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
    const client = new RealTimeVoiceAgentClient("test_session_123", 2, connectionOptions);
    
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