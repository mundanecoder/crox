"use client";

import { useUser } from "@clerk/nextjs";
import {
  QueryClient,
  QueryClientProvider,
  focusManager,
  onlineManager,
} from "@tanstack/react-query";
import { useEffect, useRef, useState, type ReactNode } from "react";

export function CroxQueryProvider({ children }: { children: ReactNode }) {
  const { isLoaded, user } = useUser();
  const lastUserIdRef = useRef<string | null | undefined>(undefined);
  const [queryClient] = useState(
    () =>
      new QueryClient({
        defaultOptions: {
          queries: {
            refetchOnWindowFocus: true,
            refetchOnReconnect: true,
            retry: 1,
            staleTime: 15_000,
          },
          mutations: {
            retry: false,
          },
        },
      }),
  );

  useEffect(() => {
    const handleVisibilityChange = () => {
      focusManager.setFocused(document.visibilityState === "visible");
    };
    const handleOnline = () => onlineManager.setOnline(true);
    const handleOffline = () => onlineManager.setOnline(false);

    handleVisibilityChange();
    onlineManager.setOnline(window.navigator.onLine);
    document.addEventListener("visibilitychange", handleVisibilityChange);
    window.addEventListener("online", handleOnline);
    window.addEventListener("offline", handleOffline);

    return () => {
      document.removeEventListener("visibilitychange", handleVisibilityChange);
      window.removeEventListener("online", handleOnline);
      window.removeEventListener("offline", handleOffline);
    };
  }, []);

  useEffect(() => {
    if (!isLoaded) return;

    const nextUserId = user?.id ?? null;
    if (
      lastUserIdRef.current !== undefined &&
      lastUserIdRef.current !== nextUserId
    ) {
      queryClient.clear();
    }
    lastUserIdRef.current = nextUserId;
  }, [isLoaded, queryClient, user?.id]);

  return <QueryClientProvider client={queryClient}>{children}</QueryClientProvider>;
}
