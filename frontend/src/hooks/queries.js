import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { apiRequest } from "../lib/api";

export const ACTIVE_JOB_STATUSES = new Set(["pending", "queued", "running", "parsing"]);

export function useHealthQuery() {
  return useQuery({
    queryKey: ["health"],
    queryFn: () => apiRequest("/health"),
  });
}

export function useDashboardQuery() {
  return useQuery({
    queryKey: ["dashboard"],
    queryFn: () => apiRequest("/dashboard"),
  });
}

export function useDatabasesQuery() {
  return useQuery({
    queryKey: ["databases"],
    queryFn: () => apiRequest("/databases"),
  });
}

export function useRuntimeOptionsQuery() {
  return useQuery({
    queryKey: ["runtime-options"],
    queryFn: () => apiRequest("/runtime-options"),
  });
}

export function useJobsQuery(options = {}) {
  return useQuery({
    queryKey: ["jobs"],
    queryFn: () => apiRequest("/jobs"),
    refetchInterval: options.refetchInterval ?? false,
  });
}

export function useJobDetailQuery(jobId, options = {}) {
  return useQuery({
    queryKey: ["job", jobId],
    queryFn: () => apiRequest(`/jobs/${jobId}`),
    enabled: Boolean(jobId),
    refetchInterval: options.refetchInterval ?? false,
  });
}

export function useResultsSummaryQuery(jobId, options = {}) {
  return useQuery({
    queryKey: ["results-summary", jobId],
    queryFn: () => apiRequest(`/results/${jobId}`),
    enabled: Boolean(jobId) && (options.enabled ?? true),
    refetchInterval: options.refetchInterval ?? false,
  });
}

export function useResultsTableQuery({ jobId, search, rank, page, pageSize, tool }, options = {}) {
  return useQuery({
    queryKey: ["results-table", jobId, search || "", rank || "", page, pageSize, tool || "kraken2"],
    queryFn: () =>
      apiRequest(`/results/${jobId}/table`, {
        params: {
          search,
          rank,
          page,
          page_size: pageSize,
          tool: tool || "kraken2",
        },
    }),
    enabled: Boolean(jobId) && (options.enabled ?? true),
    placeholderData: (previousData) => previousData,
  });
}

export function useCreateJobMutation() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (formData) =>
      apiRequest("/jobs", {
        method: "POST",
        body: formData,
      }),
    onSuccess: (job) => {
      queryClient.invalidateQueries({ queryKey: ["dashboard"] });
      queryClient.invalidateQueries({ queryKey: ["jobs"] });
      queryClient.setQueryData(["job", job.id], job);
    },
  });
}

export function useCancelJobMutation() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (jobId) =>
      apiRequest(`/jobs/${jobId}/cancel`, {
        method: "POST",
      }),
    onSuccess: (_, jobId) => {
      queryClient.invalidateQueries({ queryKey: ["dashboard"] });
      queryClient.invalidateQueries({ queryKey: ["jobs"] });
      queryClient.invalidateQueries({ queryKey: ["job", jobId] });
      queryClient.invalidateQueries({ queryKey: ["results-summary", jobId] });
    },
  });
}

export function useBatchCreateMutation() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (formData) =>
      apiRequest("/jobs/batch", {
        method: "POST",
        body: formData,
      }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["dashboard"] });
      queryClient.invalidateQueries({ queryKey: ["jobs"] });
    },
  });
}

export function useCompareQuery(jobIds, { rank, minPercent, limit, ...options } = {}) {
  return useQuery({
    queryKey: ["compare", ...jobIds, rank || "species", minPercent || 0, limit || 20],
    queryFn: () =>
      apiRequest("/compare", {
        params: {
          job_ids: jobIds.join(","),
          rank: rank || "species",
          min_percent: minPercent || 0,
          limit: limit || 20,
        },
      }),
    enabled: jobIds.length >= 2 && (options.enabled ?? true),
  });
}

export function useRetryJobMutation() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (jobId) =>
      apiRequest(`/jobs/${jobId}/retry`, {
        method: "POST",
      }),
    onSuccess: (_, jobId) => {
      queryClient.invalidateQueries({ queryKey: ["dashboard"] });
      queryClient.invalidateQueries({ queryKey: ["jobs"] });
      queryClient.invalidateQueries({ queryKey: ["job", jobId] });
      queryClient.invalidateQueries({ queryKey: ["results-summary", jobId] });
      queryClient.invalidateQueries({ queryKey: ["results-table", jobId] });
    },
  });
}

export function useDeleteJobMutation() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (jobId) =>
      apiRequest(`/jobs/${jobId}`, {
        method: "DELETE",
      }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["dashboard"] });
      queryClient.invalidateQueries({ queryKey: ["jobs"] });
    },
  });
}

// ── Projects ──────────────────────────────────────

export function useProjectsQuery() {
  return useQuery({
    queryKey: ["projects"],
    queryFn: () => apiRequest("/projects"),
  });
}

export function useCreateProjectMutation() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (body) =>
      apiRequest("/projects", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(body),
      }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["projects"] });
    },
  });
}

export function useDeleteProjectMutation() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (projectId) =>
      apiRequest(`/projects/${projectId}`, {
        method: "DELETE",
      }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["projects"] });
      queryClient.invalidateQueries({ queryKey: ["jobs"] });
      queryClient.invalidateQueries({ queryKey: ["dashboard"] });
    },
  });
}
