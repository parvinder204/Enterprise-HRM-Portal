import { useMutation, useQueryClient } from "@tanstack/react-query";
import { useToast } from "../context/toast";
import { api } from "../lib/api";

export function useAction(invalidate: string[], onDone?: () => void) {
  const client = useQueryClient();
  const toast = useToast();
  return useMutation({
    mutationFn: ({ path, body }: { path: string; body?: unknown; done: string }) => api(path, "POST", body),
    onSuccess: (_, { done }) => {
      toast(done);
      invalidate.forEach((key) => client.invalidateQueries({ queryKey: [key] }));
      onDone?.();
    },
    onError: (e) => toast(e.message, true),
  });
}
