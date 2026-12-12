import { ToolCollection, TestCase, Candidate, Experiment } from "./types";
import { DEFAULT_TOOLS, SAMPLE_CANDIDATES, INITIAL_EXPERIMENT } from "./defaultData";

const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api/v1";

export async function fetchHealth(): Promise<{ status: string; service: string }> {
  try {
    const res = await fetch(`${API_BASE}/health`, { cache: "no-store" });
    if (!res.ok) throw new Error("Backend offline");
    return await res.json();
  } catch (e) {
    return { status: "local-mode", service: "tooltune-frontend" };
  }
}

export async function fetchProjects(): Promise<any[]> {
  try {
    const res = await fetch(`${API_BASE}/projects`, { cache: "no-store" });
    if (!res.ok) throw new Error("Failed");
    return await res.json();
  } catch (e) {
    return [{ id: "proj_default", name: "Agent Reliability Project", description: "Default project" }];
  }
}

export async function fetchToolCollection(versionId: string = "col_ver_default"): Promise<ToolCollection> {
  try {
    const res = await fetch(`${API_BASE}/tool-versions/${versionId}`, { cache: "no-store" });
    if (!res.ok) throw new Error("Failed");
    const data = await res.json();
    return {
      id: data.id,
      name: `Collection ${data.version_number}`,
      version: data.version_number,
      tools: data.tools.map((t: any) => ({
        id: t.tool_identifier || t.id,
        name: t.name,
        description: t.description,
        category: t.category,
        tags: t.tags,
        parameters: t.parameters
      }))
    };
  } catch (e) {
    return DEFAULT_TOOLS;
  }
}

export async function fetchDatasetCases(versionId: string = "ds_ver_default", split?: string): Promise<TestCase[]> {
  try {
    const url = split ? `${API_BASE}/dataset-versions/${versionId}/cases?split=${split}&limit=200` : `${API_BASE}/dataset-versions/${versionId}/cases?limit=200`;
    const res = await fetch(url, { cache: "no-store" });
    if (!res.ok) throw new Error("Failed");
    return await res.json();
  } catch (e) {
    // If backend isn't reached, try local fetch
    return [];
  }
}

export async function fetchExperiments(): Promise<Experiment[]> {
  try {
    const res = await fetch(`${API_BASE}/experiments`, { cache: "no-store" });
    if (!res.ok) throw new Error("Failed");
    const data = await res.json();
    return data.length > 0 ? data : [INITIAL_EXPERIMENT];
  } catch (e) {
    return [INITIAL_EXPERIMENT];
  }
}

export async function fetchCandidates(experimentId: string): Promise<Candidate[]> {
  try {
    const res = await fetch(`${API_BASE}/experiments/${experimentId}/candidates`, { cache: "no-store" });
    if (!res.ok) throw new Error("Failed");
    const data = await res.json();
    return data.length > 0 ? data : SAMPLE_CANDIDATES;
  } catch (e) {
    return SAMPLE_CANDIDATES;
  }
}

export async function createOptimizationExperiment(payload: any): Promise<Experiment> {
  const res = await fetch(`${API_BASE}/experiments`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload)
  });
  if (!res.ok) {
    throw new Error("Failed to create experiment");
  }
  return await res.json();
}
