// Tiny WebSocket client with auto-reconnect.
// Pure transport: it does not know about game rules, only JSON in/out.

const DEFAULT_URL = 'ws://localhost:8000/ws';

export function createWsClient({
  url = DEFAULT_URL,
  onMessage,
  onStatus,
} = {}) {
  let socket = null;
  let manualClose = false;
  let retry = 0;
  let reconnectTimer = null;

  function status(s) {
    onStatus?.(s);
  }

  function connect() {
    // 已連線/連線中就不要重開,避免外洩舊 socket 與重複 game_state
    if (socket && (socket.readyState === WebSocket.OPEN || socket.readyState === WebSocket.CONNECTING)) {
      status(socket.readyState === WebSocket.OPEN ? 'open' : 'connecting');
      return;
    }
    manualClose = false;
    clearTimeout(reconnectTimer);
    status('connecting');

    try {
      socket = new WebSocket(url);
    } catch {
      scheduleReconnect();
      return;
    }

    socket.onopen = () => {
      retry = 0;
      status('open');
    };

    socket.onmessage = (ev) => {
      let data;
      try {
        data = JSON.parse(ev.data);
      } catch {
        return; // ignore non-JSON frames
      }
      if (data && typeof data.type === 'string') {
        onMessage?.(data);
      }
    };

    socket.onclose = () => {
      status('closed');
      if (!manualClose) scheduleReconnect();
    };

    socket.onerror = () => {
      // onclose will follow; nothing to do here.
    };
  }

  function scheduleReconnect() {
    retry += 1;
    const delay = Math.min(1000 * 2 ** (retry - 1), 8000); // 1s..8s backoff
    clearTimeout(reconnectTimer);
    reconnectTimer = setTimeout(connect, delay);
  }

  function send(obj) {
    if (socket && socket.readyState === WebSocket.OPEN) {
      socket.send(JSON.stringify(obj));
      return true;
    }
    return false;
  }

  function close() {
    manualClose = true;
    clearTimeout(reconnectTimer);
    socket?.close();
  }

  return { connect, send, close };
}
