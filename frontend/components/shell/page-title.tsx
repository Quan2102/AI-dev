"use client";

import { useEffect } from "react";

const APP = "StudyFlow AI";

/** The main heading, which also names the browser tab and is announced after navigation. */
export function PageTitle({ children, className }: { children: string; className?: string }) {
  useEffect(() => {
    const title = `${children} | ${APP}`;
    const apply = () => {
      if (document.title !== title) document.title = title;
    };
    apply();
    // Next.js writes the exported default title again when it finishes hydrating.
    const observer = new MutationObserver(apply);
    observer.observe(document.head, { childList: true, characterData: true, subtree: true });
    return () => {
      observer.disconnect();
      document.title = APP;
    };
  }, [children]);
  return <h1 className={className}>{children}</h1>;
}
