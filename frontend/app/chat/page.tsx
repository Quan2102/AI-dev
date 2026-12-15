"use client";

import { useSearchParams } from "next/navigation";
import { Suspense } from "react";
import { ChatView } from "@/components/chat/chat-view";
import { AppShell } from "@/components/shell/app-shell";
import { WorkspaceFrame } from "@/components/workspaces/workspace-frame";

function Chat() {
  const workspaceId = useSearchParams().get("workspace") ?? "";
  return (
    <WorkspaceFrame workspaceId={workspaceId} tab="chat">
      <ChatView workspaceId={workspaceId} />
    </WorkspaceFrame>
  );
}

export default function ChatPage() {
  return (
    <AppShell>
      <Suspense>
        <Chat />
      </Suspense>
    </AppShell>
  );
}
