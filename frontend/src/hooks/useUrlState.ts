import { useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";

export function useUrlState() {
  const [params, setParams] = useSearchParams();
  const update = (key: string, value: string, replace = false) =>
    setParams((prev) => {
      const next = new URLSearchParams(prev);
      value ? next.set(key, value) : next.delete(key);
      if (key !== "page" && key !== "c") next.delete("page");
      return next;
    }, { replace });
  const page = Math.max(1, Math.floor(Number(params.get("page"))) || 1);
  return { params, page, update };
}

export function useUrlSearch() {
  const { params, update } = useUrlState();
  const current = params.get("search") ?? "";
  const [text, setText] = useState(current);
  useEffect(() => setText(current), [current]);
  useEffect(() => {
    if (text === current) return;
    const timer = setTimeout(() => update("search", text, true), 300);
    return () => clearTimeout(timer);
  }, [text]);
  return [text, setText] as const;
}
