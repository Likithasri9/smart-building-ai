import { useCallback, useEffect, useRef, useState } from "react";
import { REFRESH_MS } from "./api";
// Polls fn() every REFRESH_MS. Keeps the last good data but flags it as stale when a refresh fails.
export function usePoll(fn, deps = [], ms = REFRESH_MS) {
  const [s, setS] = useState({ data: null, error: null, loading: true, updated: null });
  const alive = useRef(true);
  const run = useCallback(async () => {
    try { const data = await fn(); if (alive.current) setS({ data, error: null, loading: false, updated: new Date() }); }
    catch (e) { if (alive.current) setS((p) => ({ ...p, error: e.message, loading: false })); }
  }, deps); // eslint-disable-line
  useEffect(() => { alive.current = true; run(); const t = ms ? setInterval(run, ms) : null; return () => { alive.current = false; clearInterval(t); }; }, [run, ms]);
  return { ...s, reload: run };
}
