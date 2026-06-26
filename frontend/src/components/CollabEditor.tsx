import { useEffect, useRef } from "react";
import Editor from "@monaco-editor/react";
import type { OnMount } from "@monaco-editor/react";
import * as Y from "yjs";
import { MonacoBinding } from "y-monaco";
import { WebsocketProvider } from "y-websocket";
import "./CollabEditor.css";

interface CollabEditorProps {
  ydoc: Y.Doc;
  provider: WebsocketProvider;
}

export function CollabEditor({ ydoc, provider }: CollabEditorProps) {
  const bindingRef = useRef<MonacoBinding | null>(null);

  const handleEditorMount: OnMount = (editor, _monaco) => {
    // Get (or create) the shared Yjs text type for this document
    const yText = ydoc.getText("content");

    // Bind Monaco editor to the Yjs text — this is where CRDT magic happens.
    // MonacoBinding syncs Monaco's model with yText bidirectionally:
    // - Local edits → applied to yText → broadcast via provider
    // - Remote yText updates → applied to Monaco model
    const binding = new MonacoBinding(
      yText,
      editor.getModel()!,
      new Set([editor]),
      provider.awareness
    );

    bindingRef.current = binding;

    // Set Python starter template if doc is empty
    if (yText.length === 0) {
      yText.insert(0, PYTHON_STARTER);
    }

    // Monaco editor options
    editor.updateOptions({
      fontSize: 14,
      fontFamily: "'JetBrains Mono', 'Fira Code', 'Cascadia Code', monospace",
      fontLigatures: true,
      lineHeight: 22,
      minimap: { enabled: false },
      scrollBeyondLastLine: false,
      smoothScrolling: true,
      cursorBlinking: "smooth",
      cursorSmoothCaretAnimation: "on",
      formatOnPaste: true,
      tabSize: 4,
      wordWrap: "on",
      padding: { top: 16, bottom: 16 },
      overviewRulerLanes: 0,
      hideCursorInOverviewRuler: true,
      scrollbar: {
        verticalScrollbarSize: 6,
        horizontalScrollbarSize: 6,
      },
      renderLineHighlight: "gutter",
    });
  };

  // Cleanup binding on unmount
  useEffect(() => {
    return () => {
      bindingRef.current?.destroy();
    };
  }, []);

  return (
    <div className="editor-wrapper">
      <Editor
        height="100%"
        defaultLanguage="python"
        theme="vs-dark"
        onMount={handleEditorMount}
        options={{
          automaticLayout: true,
        }}
      />
    </div>
  );
}

const PYTHON_STARTER = `# CollabCRDT - Collaborative Python Editor
# Start typing — your changes sync instantly with everyone in this room.

def greet(name: str) -> str:
    """Return a greeting message."""
    return f"Hello, {name}!"


def main():
    names = ["Alice", "Bob", "Laxmi"]
    for name in names:
        print(greet(name))


if __name__ == "__main__":
    main()
`;
