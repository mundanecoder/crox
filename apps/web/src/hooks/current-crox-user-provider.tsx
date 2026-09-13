"use client";

import { useAuth } from "@clerk/nextjs";
import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useRef,
  useState,
} from "react";
import type { ReactNode } from "react";

import { croxApiFetch } from "@/lib/crox-api";
import type { CroxUser } from "@/lib/crox-permissions";

type CurrentCroxUserState = {
  user: CroxUser | null;
  isLoading: boolean;
  error: string | null;
  refresh: () => Promise<void>;
};

const CurrentCroxUserContext = createContext<CurrentCroxUserState | null>(null);

export function CroxUserProvider({ children }: { children: ReactNode }) {
  const { getToken, isLoaded, isSignedIn, userId } = useAuth();
  const [user, setUser] = useState<CroxUser | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const authStateRef = useRef({ isLoaded, isSignedIn, userId });

  useEffect(() => {
    authStateRef.current = { isLoaded, isSignedIn, userId };
  }, [isLoaded, isSignedIn, userId]);

  const fetchCurrentUser = useCallback(async () => {
    if (!isLoaded) {
      setUser(null);
      setError(null);
      setIsLoading(true);
      return;
    }

    if (!isSignedIn || !userId) {
      setUser(null);
      setError(null);
      setIsLoading(false);
      return;
    }

    setIsLoading(true);
    setError(null);
    setUser(null);

    try {
      const response = await croxApiFetch("/api/v1/users/me", { getToken });
      if (!response.ok) {
        throw new Error("Could not load current Crox user.");
      }
      const currentUser = (await response.json()) as CroxUser;
      const latestAuth = authStateRef.current;
      if (!latestAuth.isSignedIn || latestAuth.userId !== userId) {
        return;
      }
      setUser(currentUser);
    } catch {
      setUser(null);
      setError("Could not load current Crox user.");
    } finally {
      setIsLoading(false);
    }
  }, [getToken, isLoaded, isSignedIn, userId]);

  useEffect(() => {
    let isCancelled = false;

    async function loadCurrentUser() {
      if (!isLoaded) {
        setUser(null);
        setError(null);
        setIsLoading(true);
        return;
      }

      if (!isSignedIn || !userId) {
        await Promise.resolve();
        if (isCancelled) return;
        setUser(null);
        setError(null);
        setIsLoading(false);
        return;
      }

      setUser(null);
      setError(null);
      setIsLoading(true);

      try {
        const response = await croxApiFetch("/api/v1/users/me", { getToken });
        if (!response.ok) {
          throw new Error("Could not load current Crox user.");
        }
        const currentUser = (await response.json()) as CroxUser;
        if (isCancelled) return;
        setUser(currentUser);
        setError(null);
      } catch {
        if (isCancelled) return;
        setUser(null);
        setError("Could not load current Crox user.");
      } finally {
        if (!isCancelled) {
          setIsLoading(false);
        }
      }
    }

    void loadCurrentUser();
    return () => {
      isCancelled = true;
    };
  }, [getToken, isLoaded, isSignedIn, userId]);

  const value = useMemo(
    () => ({
      user,
      isLoading,
      error,
      refresh: fetchCurrentUser,
    }),
    [error, fetchCurrentUser, isLoading, user],
  );

  return (
    <CurrentCroxUserContext.Provider value={value}>
      {children}
    </CurrentCroxUserContext.Provider>
  );
}

export function useCurrentCroxUser(): CurrentCroxUserState {
  const context = useContext(CurrentCroxUserContext);
  if (!context) {
    throw new Error("useCurrentCroxUser must be used inside CroxUserProvider.");
  }
  return context;
}
