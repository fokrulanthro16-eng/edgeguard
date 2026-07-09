import { WS_BASE_URL } from "@/lib/constants";
import type { WsEvent } from "@/lib/types";

type Listener = (event: WsEvent) => void;

const MAX_BACKOFF_MS = 10_000;
const BASE_BACKOFF_MS = 500;

/** Thin reconnecting WebSocket client for a single EdgeGuard channel
 * (`/ws/events` or `/ws/alerts`). Reconnects with capped exponential
 * backoff -- there is no server on the far end but our own loopback
 * backend, so short retry intervals are safe and cheap. */
export class EdgeGuardSocket {
  private socket: WebSocket | null = null;
  private listeners = new Set<Listener>();
  private statusListeners = new Set<(connected: boolean) => void>();
  private attempt = 0;
  private closedByUser = false;
  private reconnectTimer: ReturnType<typeof setTimeout> | null = null;

  constructor(private readonly path: "/ws/events" | "/ws/alerts") {}

  connect(): void {
    this.closedByUser = false;
    this.open();
  }

  private open(): void {
    if (typeof window === "undefined") return;
    const url = `${WS_BASE_URL}${this.path}`;
    const socket = new WebSocket(url);

    socket.onopen = () => {
      this.attempt = 0;
      this.statusListeners.forEach((cb) => cb(true));
    };

    socket.onmessage = (event) => {
      try {
        const parsed = JSON.parse(event.data) as WsEvent;
        this.listeners.forEach((cb) => cb(parsed));
      } catch {
        // Ignore malformed frames rather than crash the dashboard.
      }
    };

    socket.onclose = () => {
      this.statusListeners.forEach((cb) => cb(false));
      if (!this.closedByUser) this.scheduleReconnect();
    };

    socket.onerror = () => {
      socket.close();
    };

    this.socket = socket;
  }

  private scheduleReconnect(): void {
    if (this.reconnectTimer) return;
    const delay = Math.min(BASE_BACKOFF_MS * 2 ** this.attempt, MAX_BACKOFF_MS);
    this.attempt += 1;
    this.reconnectTimer = setTimeout(() => {
      this.reconnectTimer = null;
      this.open();
    }, delay);
  }

  onMessage(listener: Listener): () => void {
    this.listeners.add(listener);
    return () => this.listeners.delete(listener);
  }

  onStatusChange(listener: (connected: boolean) => void): () => void {
    this.statusListeners.add(listener);
    return () => this.statusListeners.delete(listener);
  }

  close(): void {
    this.closedByUser = true;
    if (this.reconnectTimer) clearTimeout(this.reconnectTimer);
    this.socket?.close();
    this.socket = null;
  }
}
