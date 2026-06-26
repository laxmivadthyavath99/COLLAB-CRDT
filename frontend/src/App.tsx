import { useState } from "react";
import { JoinScreen } from "./components/JoinScreen";
import { StatusBar } from "./components/StatusBar";
import { CollabEditor } from "./components/CollabEditor";
import { useCollabEditor } from "./hooks/useCollabEditor";
import type { RoomConfig } from "./types";
import "./App.css";

export default function App() {
  const [session, setSession] = useState<RoomConfig | null>(null);

  const { ydoc, provider, status, peers, disconnect } = useCollabEditor({
    roomId: session?.roomId ?? "",
    username: session?.username ?? "",
    color: session?.color ?? "#6366f1",
  });

  const handleJoin = (config: RoomConfig) => {
    setSession(config);
  };

  const handleLeave = () => {
    disconnect();
    setSession(null);
  };

  if (!session) {
    return <JoinScreen onJoin={handleJoin} />;
  }

  return (
    <div className="app">
      <StatusBar
        status={status}
        roomId={session.roomId}
        username={session.username}
        peers={peers}
        onLeave={handleLeave}
      />
      {ydoc && provider ? (
        <CollabEditor ydoc={ydoc} provider={provider} />
      ) : (
        <div className="app-loading">
          <div className="loading-spinner" />
          <p>Connecting to room…</p>
        </div>
      )}
    </div>
  );
}
