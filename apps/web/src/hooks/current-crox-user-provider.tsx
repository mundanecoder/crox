"use client";

import { useAuth } from "@clerk/nextjs";
import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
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
  const { getToken, isLoaded, isSignedIn } = useAuth();
  const [user, setUser] = useState<CroxUser | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const fetchCurrentUser = useCallback(async () => {
    if (!isLoaded) return;

    if (!isSignedIn) {
      setUser(null);
      setError(null);
      setIsLoading(false);
      return;
    }

    setIsLoading(true);
    setError(null);

    try {
      const response = await croxApiFetch("/api/v1/users/me", { getToken });
      if (!response.ok) {
        throw new Error("Could not load current Crox user.");
      }
      setUser((await response.json()) as CroxUser);
    } catch {
      setUser(null);
      setError("Could not load current Crox user.");
    } finally {
      setIsLoading(false);
    }
  }, [getToken, isLoaded, isSignedIn]);

  useEffect(() => {
    let isCancelled = false;

    async function loadCurrentUser() {
      if (!isLoaded) return;

      if (!isSignedIn) {
        await Promise.resolve();
        if (isCancelled) return;
        setUser(null);
        setError(null);
        setIsLoading(false);
        return;
      }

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
  }, [getToken, isLoaded, isSignedIn]);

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
