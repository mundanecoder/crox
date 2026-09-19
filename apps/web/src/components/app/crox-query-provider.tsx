"use client";

import { useUser } from "@clerk/nextjs";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { useEffect, useRef, useState, type ReactNode } from "react";

export function CroxQueryProvider({ children }: { children: ReactNode }) {
  const { isLoaded, user } = useUser();
  const lastUserIdRef = useRef<string | null | undefined>(undefined);
  const [queryClient] = useState(
    () =>
      new QueryClient({
        defaultOptions: {
          queries: {
            staleTime: 45_000,
            gcTime: 5 * 60_000,
            refetchOnWindowFocus: false,
            refetchOnReconnect: true,
            retry: 1,
          },
          mutations: {
            retry: 0,
          },
        },
      }),
  );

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

  return (
    <QueryClientProvider client={queryClient}>{children}</QueryClientProvider>
  );
}
