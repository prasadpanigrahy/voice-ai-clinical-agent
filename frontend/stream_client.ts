// frontend/stream_client.ts

export class RealTimeVoiceAgentClient {
    private socketUrl: string;
    private ws: WebSocket | null = null;
    private audioContext: AudioContext | null = null;
    private scriptProcessor: ScriptProcessorNode | null = null;
    private mediaStream: MediaStream | null = null;
    private connectionOptions: any;

    /**
     * @param sessionId Explicit session tracking token
     * @param patientId ID string or number mapped straight to relational records
     * @param connectionOptions Optional parameter to inject underlying socket layer protocols/headers (e.g., custom headers for headless Node testing frameworks)
     */
    constructor(sessionId: string, patientId: number, connectionOptions: any = null) {
        // Prefixing with /api/v1 to match standard backend routing conventions
        this.socketUrl = `ws://localhost:8000/api/v1/ws/stream/${sessionId}/${patientId}`;
        this.connectionOptions = connectionOptions;
    }

    /**
     * Establishes the real-time WebSocket communication pipeline
     */
    public async connectPipeline(): Promise<void> {
        // Check if we are running in a headless Node terminal or a real Web Browser environment
        if (typeof window === 'undefined' && this.connectionOptions) {
            // Headless Node environment execution channel (injects specialized test headers)
            this.ws = new (globalThis as any).WebSocket(this.socketUrl, this.connectionOptions);
        } else {
            // Native Web Browser execution path (Chrome, Edge, Safari, etc.)
            // Browsers automatically handle standard Origin/User-Agent parameters safely
            this.ws = new WebSocket(this.socketUrl);
        }

        this.ws!.binaryType = 'arraybuffer';

        this.ws!.onopen = () => {
            console.log("[WS CONNECTED] Audio capture channel active.");
            this.initializeMediaCapture();
        };

        this.ws!.onmessage = async (event: MessageEvent) => {
            if (event.data instanceof ArrayBuffer) {
                this.playReceivedAudioBuffer(event.data);
            }
        };

        this.ws!.onerror = (error) => {
            console.error("[WS ERROR] Pipeline failure context:", error);
        };

        this.ws!.onclose = () => {
            console.log("[WS CLOSED] Audio channel closed cleanly.");
            this.cleanupAudioNodes();
        };
    }

    /**
     * Initializes hardware microphone capture and sets up downsampling
     */
    private async initializeMediaCapture(): Promise<void> {
        try {
            // Environmental guard block to gracefully handle server-side execution testing
            if (typeof navigator === 'undefined' || !navigator.mediaDevices) {
                console.log("[ENV NOTE] Running in terminal/headless mode. Skipping physical microphone capture track setup.");
                return;
            }

            this.mediaStream = await navigator.mediaDevices.getUserMedia({ audio: true });
            // Using 16000Hz sample rate as standard for most LLM Voice API engines
            this.audioContext = new AudioContext({ sampleRate: 16000 });
            
            const source = this.audioContext.createMediaStreamSource(this.mediaStream);
            // 4096 buffer size, 1 input channel, 1 output channel
            this.scriptProcessor = this.audioContext.createScriptProcessor(4096, 1, 1);

            source.connect(this.scriptProcessor);
            this.scriptProcessor.connect(this.audioContext.destination);

            this.scriptProcessor.onaudioprocess = (e: AudioProcessingEvent) => {
                const inputData = e.inputBuffer.getChannelData(0);
                // Convert down to standard Signed 16-bit PCM ArrayBuffer
                const pcmBuffer = this.downsampleToPCM16(inputData);
                
                // Verify the socket is explicitly open before transmitting (1 === WebSocket.OPEN)
                if (this.ws && this.ws.readyState === 1) { 
                    this.ws.send(pcmBuffer);
                }
            };
        } catch (err) {
            console.error("Microphone hardware access rejected:", err);
        }
    }

    /**
     * Converts Float32 browser audio values into standard 16-bit Signed integers (PCM)
     */
    private downsampleToPCM16(buffer: Float32Array): ArrayBuffer {
        const l = buffer.length;
        const buf = new Int16Array(l);
        for (let i = 0; i < l; i++) {
            // Avoid logical overflow anomalies by applying hard clipping constraints
            buf[i] = Math.min(1, Math.max(-1, buffer[i])) * 0x7FFF;
        }
        return buf.buffer;
    }

    /**
     * Decodes and plays raw incoming binary PCM audio streams over the user's speakers
     */
    private playReceivedAudioBuffer(buffer: ArrayBuffer): void {
        if (!this.audioContext) return;

        try {
            // Converts raw incoming 16-bit integer bytes back to Float32 array formats
            const int16Samples = new Int16Array(buffer);
            const totalSamples = int16Samples.length;
            
            // Generate a native 16kHz audio buffer sample slot frame
            const audioBuffer = this.audioContext.createBuffer(1, totalSamples, 16000);
            const channelData = audioBuffer.getChannelData(0);

            // Normalize the raw data back to normal float audio scales [-1.0, 1.0]
            for (let i = 0; i < totalSamples; i++) {
                channelData[i] = int16Samples[i] / 32768.0;
            }

            // Create a temporary Audio node to emit sound waves instantly
            const bufferSource = this.audioContext.createBufferSource();
            bufferSource.buffer = audioBuffer;
            bufferSource.connect(this.audioContext.destination);
            bufferSource.start(0);
        } catch (e) {
            console.error("Failed to parse and play binary sound sample frame:", e);
        }
    }

    /**
     * Fully tears down running audio hardware tracks to free memory scopes
     */
    private cleanupAudioNodes(): void {
        if (this.scriptProcessor) {
            this.scriptProcessor.disconnect();
            this.scriptProcessor = null;
        }
        if (this.mediaStream) {
            this.mediaStream.getTracks().forEach(track => track.stop());
            this.mediaStream = null;
        }
    }

    /**
     * Disconnects the call pipeline cleanly from active network ports
     */
    public disconnectPipeline(): void {
        if (this.ws) {
            this.ws.close();
            this.ws = null;
        }
        if (this.audioContext) {
            this.cleanupAudioNodes();
            this.audioContext.close();
            this.audioContext = null;
        }
        console.log("[WS DISCONNECTED] Pipeline explicitly closed.");
    }
}