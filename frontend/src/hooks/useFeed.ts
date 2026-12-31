import { useInfiniteQuery } from "@tanstack/react-query";
import { useCallback, useRef } from "react";
import { api } from "../lib/api";

export function useFeed<T>(key: unknown[], path: string) {
  const query = useInfiniteQuery({
    queryKey: key,
    queryFn: ({ pageParam }) => api<{ items: T[]; next_cursor: string | null }>(pageParam ? `${path}?before=${pageParam}` : path),
    initialPageParam: "",
    getNextPageParam: (last) => last.next_cursor ?? undefined,
  });
  const latest = useRef(query);
  latest.current = query;
  const observer = useRef<IntersectionObserver>();
  const sentinel = useCallback((node: Element | null) => {
    observer.current?.disconnect();
    if (!node) return;
    observer.current = new IntersectionObserver(([entry]) => {
      const q = latest.current;
      if (entry.isIntersecting && q.hasNextPage && !q.isFetching && !q.isError) q.fetchNextPage();
    });
    observer.current.observe(node);
  }, []);
  return { query, sentinel, items: query.data?.pages.flatMap((p) => p.items) ?? [] };
}
