
const ws = new WebSocket("ws://localhost:3000");

ws.onopen = () => {
  console.log("Connected to server");
  console.log("Sending reset message...");
  ws.send(JSON.stringify({ type: "reset" }));
};

ws.onmessage = (event) => {
  console.log("Received from server:", event.data);
  try {
    const data = JSON.parse(event.data);
    if (data.type === "reset") {
      console.log("SUCCESS: Server responded to reset!");
      process.exit(0);
    }
  } catch (e) {
    console.log("Received non-JSON message:", event.data);
  }
};

ws.onerror = (error) => {
  console.error("WebSocket Error:", error);
  process.exit(1);
};

setTimeout(() => {
  console.error("Timeout: Server did not respond within 10 seconds");
  process.exit(1);
}, 10000);
