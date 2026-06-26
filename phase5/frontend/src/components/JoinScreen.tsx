import { useState } from "react";
import { Code2, Users } from "lucide-react";
import type { RoomConfig } from "../types";
import { getRandomColor, USER_COLORS, getInitials } from "../lib/colors";
import "./JoinScreen.css";

interface JoinScreenProps {
  onJoin: (config: RoomConfig) => void;
}

export function JoinScreen({ onJoin }: JoinScreenProps) {
  const [roomId, setRoomId] = useState("");
  const [username, setUsername] = useState("");
  const [color, setColor] = useState(getRandomColor());
  const [error, setError] = useState("");

  const handleJoin = () => {
    if (!roomId.trim()) return setError("Enter a room ID");
    if (!username.trim()) return setError("Enter your name");
    setError("");
    onJoin({ roomId: roomId.trim(), username: username.trim(), color });
  };

  const handleKey = (e: React.KeyboardEvent) => {
    if (e.key === "Enter") handleJoin();
  };

  return (
    <div className="join-screen">
      <div className="join-card">
        {/* Header */}
        <div className="join-header">
          <div className="join-logo">
            <Code2 size={28} />
          </div>
          <h1 className="join-title">CollabCRDT</h1>
          <p className="join-subtitle">Real-time collaborative code editing powered by CRDTs</p>
        </div>

        {/* Form */}
        <div className="join-form">
          <div className="field">
            <label className="field-label">Room ID</label>
            <input
              className="field-input"
              placeholder="e.g. team-standup or my-project"
              value={roomId}
              onChange={(e) => setRoomId(e.target.value)}
              onKeyDown={handleKey}
              autoFocus
            />
            <span className="field-hint">Share this ID with collaborators to join the same room</span>
          </div>

          <div className="field">
            <label className="field-label">Your Name</label>
            <input
              className="field-input"
              placeholder="e.g. Laxmi"
              value={username}
              onChange={(e) => setUsername(e.target.value)}
              onKeyDown={handleKey}
            />
          </div>

          <div className="field">
            <label className="field-label">Cursor Color</label>
            <div className="color-picker">
              {USER_COLORS.map((c) => (
                <button
                  key={c}
                  className={`color-swatch ${color === c ? "selected" : ""}`}
                  style={{ backgroundColor: c }}
                  onClick={() => setColor(c)}
                  title={c}
                />
              ))}
              {/* Preview */}
              <div className="color-preview" style={{ backgroundColor: color }}>
                {username ? getInitials(username) : "?"}
              </div>
            </div>
          </div>

          {error && <p className="join-error">{error}</p>}

          <button className="join-btn" onClick={handleJoin}>
            <Users size={16} />
            Join Room
          </button>
        </div>

        {/* Footer */}
        <p className="join-footer">
          New room? Just enter any ID — it's created automatically.
        </p>
      </div>
    </div>
  );
}
