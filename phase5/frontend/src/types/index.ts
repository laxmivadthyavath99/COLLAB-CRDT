export interface User {
  clientId: string;
  username: string;
  color: string;
}

export interface RoomConfig {
  roomId: string;
  username: string;
  color: string;
}

export type ConnectionStatus = "connecting" | "connected" | "disconnected" | "error";

export interface AwarenessState {
  clientId: string;
  username: string;
  color: string;
  cursor?: { line: number; column: number };
}
