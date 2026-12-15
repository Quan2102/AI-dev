"use client";

import { useEffect, useState } from "react";
import { authClient } from "./client";
import { SESSION_CHANGED } from "./session";

/** "checking" until the browser storage has been read. */
export function useSessionStatus() {
  const [status, setStatus] = useState<"checking" | "in" | "out">("checking");
  useEffect(() => {
    let current = true;
    const check = async () => {
      const token = await (await authClient()).accessToken();
      if (current) setStatus(token ? "in" : "out");
    };
    void check();
    window.addEventListener(SESSION_CHANGED, check);
    return () => {
      current = false;
      window.removeEventListener(SESSION_CHANGED, check);
    };
  }, []);
  return status;
}
