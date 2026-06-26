import { Wifi, WifiOff, Loader2, AlertCircle, LogOut } from "lucide-react";
import type { ConnectionStatus, AwarenessState } from "../types";
import { getInitials } from "../lib/colors";
import "./StatusBar.css";

interface StatusBarProps {
  status: ConnectionStatus;
  roomId: string;
  username: string;
  peers: AwarenessState[];
  onLeave: () => void;
}

export function StatusBar({ status, roomId, username, peers, onLeave }: StatusBarProps) {
  return (
    <div className="status-bar">
      {/* Left: connection indicator */}
      <div className="status-left">
        <StatusIndicator status={status} />
        <span className="status-room">
          <span className="status-room-label">Room</span>
          <span className="status-room-id">{roomId}</span>
        </span>
      </div>

      {/* Center: active users */}
      <div className="status-center">
        <div className="peer-avatars">
          {/* Self */}
          <div
            className="peer-avatar self"
            title={`${username} (you)`}
            style={{ backgroundColor: "#6366f1" }}
          >
            {getInitials(username)}
          </div>
          {/* Peers */}
          {peers.map((p, i) => (
            <div
              key={p.clientId || i}
              className="peer-avatar"
              title={p.username}
              style={{ backgroundColor: p.color }}
            >
              {getInitials(p.username)}
            </div>
          ))}
        </div>
        <span className="peer-count">
          {peers.length + 1} {peers.length + 1 === 1 ? "user" : "users"} online
        </span>
      </div>

      {/* Right: language + leave */}
      <div className="status-right">
        <span className="status-lang">Python</span>
        <button className="leave-btn" onClick={onLeave} title="Leave room">
          <LogOut size={14} />
          Leave
        </button>
      </div>
    </div>
  );
}

function StatusIndicator({ status }: { status: ConnectionStatus }) {
  const config = {
    connecting: { icon: <Loader2 size={13} className="spin" />, label: "Connecting", cls: "connecting" },
    connected:  { icon: <Wifi size={13} />,                     label: "Live",        cls: "connected"  },
    disconnected:{ icon: <WifiOff size={13} />,                 label: "Offline",     cls: "disconnected"},
    error:      { icon: <AlertCircle size={13} />,              label: "Error",       cls: "error"      },
  }[status];

  return (
    <div className={`status-indicator ${config.cls}`}>
      {config.icon}
      <span>{config.label}</span>
    </div>
  );
}
