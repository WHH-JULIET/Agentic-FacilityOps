import { useCallback, useEffect, useState } from "react";
import { apiErrorMessage } from "../services/api";

export function useRemote<T>(loader: () => Promise<T>, dependencies: unknown[]) {
  const [data, setData] = useState<T | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [nonce, setNonce] = useState(0);

  const refresh = useCallback(() => setNonce((value) => value + 1), []);

  useEffect(() => {
    let active = true;
    setLoading(true);
    setError("");
    loader()
      .then((value) => active && setData(value))
      .catch((reason) => active && setError(apiErrorMessage(reason)))
      .finally(() => active && setLoading(false));
    return () => {
      active = false;
    };
    // Call sites provide the dependencies that control requests.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [...dependencies, nonce]);

  return { data, loading, error, refresh };
}
