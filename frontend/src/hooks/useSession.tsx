import { createContext, useContext, useState, useCallback } from 'react';

interface SessionContextValue {
  sessionId: number;
  setSessionId: (id: number) => void;
}

const SessionContext = createContext<SessionContextValue>({
  sessionId: 1,
  setSessionId: () => {},
});

// eslint-disable-next-line react-refresh/only-export-components
export function useSession() {
  return useContext(SessionContext);
}

export function SessionProvider({ children }: { children: React.ReactNode }) {
  const [sessionId, setSessionId] = useState(1);

  const updateSession = useCallback((id: number) => {
    setSessionId(id);
  }, []);

  return (
    <SessionContext.Provider value={{ sessionId, setSessionId: updateSession }}>
      {children}
    </SessionContext.Provider>
  );
}
