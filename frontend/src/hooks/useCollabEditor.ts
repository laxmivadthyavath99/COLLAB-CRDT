import { useEffect, useRef, useState, useCallback } from "react";
import * as Y from "yjs";
import { WebsocketProvider } from "y-websocket";
import type { ConnectionStatus, AwarenessState } from "../types";

// Base URL with trailing slash so roomId concatenates correctly
const WS_BASE = import.meta.env.VITE_WS_URL || "ws://localhost:8000/ws/";

interface UseCollabEditorOptions {
  roomId: string;
  username: string;
  color: string;
}

interface UseCollabEditorReturn {
  ydoc: Y.Doc | null;
  provider: WebsocketProvider | null;
  status: ConnectionStatus;
  peers: AwarenessState[];
  disconnect: () => void;
}

export function useCollabEditor({
  roomId,
  username,
  color,
}: UseCollabEditorOptions): UseCollabEditorReturn {
  const [status, setStatus] = useState<ConnectionStatus>("connecting");
  const [peers, setPeers] = useState<AwarenessState[]>([]);
  const ydocRef = useRef<Y.Doc | null>(null);
  const providerRef = useRef<WebsocketProvider | null>(null);

  useEffect(() => {
    if (!roomId) return;

    // Create Yjs document
    const ydoc = new Y.Doc();
    ydocRef.current = ydoc;

    // Connect via y-websocket to our FastAPI backend
    const provider = new WebsocketProvider(WS_BASE, roomId, ydoc, {
      connect: true,
      params: { username, color },
    });
    providerRef.current = provider;

    // Set local awareness (our own cursor/user info)
    provider.awareness.setLocalStateField("user", {
      clientId: ydoc.clientID.toString(),
      username,
      color,
    });

    // Connection status listeners
    provider.on("status", ({ status: s }: { status: string }) => {
      if (s === "connected") setStatus("connected");
      else if (s === "disconnected") setStatus("disconnected");
    });
    provider.on("connection-error", () => setStatus("error"));

    // Track peers via awareness
    const updatePeers = () => {
      const states = Array.from(provider.awareness.getStates().entries())
        .filter(([clientId]) => clientId !== ydoc.clientID)
        .map(([, state]) => state?.user as AwarenessState)
        .filter(Boolean);
      setPeers(states);
    };

    provider.awareness.on("change", updatePeers);

    return () => {
      provider.awareness.off("change", updatePeers);
      provider.destroy();
      ydoc.destroy();
      ydocRef.current = null;
      providerRef.current = null;
    };
  }, [roomId, username, color]);

  const disconnect = useCallback(() => {
    providerRef.current?.destroy();
    ydocRef.current?.destroy();
    setStatus("disconnected");
  }, []);

  return {
    ydoc: ydocRef.current,
    provider: providerRef.current,
    status,
    peers,
    disconnect,
  };
}