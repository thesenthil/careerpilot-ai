"use client";

import Editor, { type OnMount } from "@monaco-editor/react";
import { Maximize2, Minimize2, Sparkles } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { useTheme } from "@/components/providers/theme-provider";
import { Button } from "@/components/ui/button";

interface MonacoIDEProps {
  language: string;
  value: string;
  onChange: (nextValue: string) => void;
  onRunShortcut?: () => void;
  onSaveShortcut?: () => void;
  fontSize?: number;
  readOnly?: boolean;
  heightClass?: string;
}

type EditorInstance = Parameters<OnMount>[0];

export function MonacoIDE({
  language,
  value,
  onChange,
  onRunShortcut,
  onSaveShortcut,
  fontSize = 14,
  readOnly = false,
  heightClass = "h-[380px]",
}: MonacoIDEProps) {
  const { theme } = useTheme();
  const [fullscreen, setFullscreen] = useState(false);
  const editorRef = useRef<EditorInstance | null>(null);
  const runRef = useRef(onRunShortcut);
  const saveRef = useRef(onSaveShortcut);

  useEffect(() => {
    runRef.current = onRunShortcut;
    saveRef.current = onSaveShortcut;
  }, [onRunShortcut, onSaveShortcut]);

  const handleMount: OnMount = (editor, monaco) => {
    editorRef.current = editor;
    editor.addCommand(monaco.KeyMod.CtrlCmd | monaco.KeyCode.Enter, () => {
      runRef.current?.();
    });
    editor.addCommand(monaco.KeyMod.CtrlCmd | monaco.KeyCode.KeyS, () => {
      saveRef.current?.();
    });
  };

  function handleFormat() {
    editorRef.current?.getAction("editor.action.formatDocument")?.run();
  }

  return (
    <div
      className={
        fullscreen
          ? "fixed inset-4 z-50 flex flex-col rounded-xl border border-violet-500/40 bg-[var(--bg-surface)] p-3 shadow-2xl"
          : "flex flex-col overflow-hidden rounded-xl border border-zinc-200 dark:border-[#2A2A35]"
      }
    >
      <div className="flex items-center justify-between border-b border-zinc-200 bg-zinc-50 px-3 py-1.5 text-[11px] dark:border-[#2A2A35] dark:bg-[#0D0D12]">
        <span className="font-mono text-zinc-500 dark:text-zinc-400">
          {language.toUpperCase()} · Shortcuts: Ctrl+Enter (Run) · Ctrl+S (Save)
        </span>
        <div className="flex items-center gap-1.5">
          <Button size="sm" variant="ghost" onClick={handleFormat} title="Format Code">
            <Sparkles className="h-3.5 w-3.5" /> Format
          </Button>
          <Button
            size="sm"
            variant="ghost"
            onClick={() => setFullscreen((v) => !v)}
            aria-label={fullscreen ? "Exit Fullscreen Editor" : "Fullscreen Editor"}
          >
            {fullscreen ? <Minimize2 className="h-3.5 w-3.5" /> : <Maximize2 className="h-3.5 w-3.5" />}
          </Button>
        </div>
      </div>

      <div className={fullscreen ? "flex-1 min-h-0" : heightClass}>
        <Editor
          height="100%"
          language={language}
          value={value}
          theme={theme === "light" ? "vs" : "vs-dark"}
          onChange={(v) => onChange(v ?? "")}
          onMount={handleMount}
          loading={
            <div className="p-3 text-xs text-zinc-500">
              Loading Monaco IDE...
            </div>
          }
          options={{
            fontSize,
            minimap: { enabled: false },
            automaticLayout: true,
            autoIndent: "full",
            scrollBeyondLastLine: false,
            wordWrap: "on",
            tabSize: 4,
            readOnly,
            padding: { top: 10 },
          }}
        />
      </div>
    </div>
  );
}
