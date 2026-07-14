import { useQuery } from "@tanstack/react-query";
import { setupApi } from "@/lib/api";

export function useSetupStatus() {
  return useQuery({
    queryKey: ["setup-status"],
    queryFn: setupApi.status,
    refetchOnWindowFocus: false,
  });
}
