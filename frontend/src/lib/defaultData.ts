import { ToolCollection, TestCase, Candidate, Experiment } from "./types";

export const DEFAULT_TOOLS: ToolCollection = {
  id: "col_default",
  name: "Standard Agent Toolset",
  version: "1.0.0",
  description: "Baseline tool collection for assistant routing with known description ambiguities",
  tools: [
    {
      id: "search_web",
      name: "search_web",
      description: "Search the web for information and facts.",
      category: "web",
      tags: ["search", "internet", "public"],
      parameters: {
        type: "object",
        properties: { query: { type: "string", description: "Search query" } },
        required: ["query"]
      }
    },
    {
      id: "search_documents",
      name: "search_documents",
      description: "Search files and documents for information.",
      category: "documents",
      tags: ["files", "pdf", "internal"],
      parameters: {
        type: "object",
        properties: { query: { type: "string" }, file_type: { type: "string" } },
        required: ["query"]
      }
    },
    {
      id: "query_database",
      name: "query_database",
      description: "Retrieve structured database records and data.",
      category: "database",
      tags: ["sql", "records", "analytics"],
      parameters: {
        type: "object",
        properties: { sql_or_filter: { type: "string" } },
        required: ["sql_or_filter"]
      }
    },
    {
      id: "get_weather",
      name: "get_weather",
      description: "Get current weather or forecast for a location.",
      category: "weather",
      tags: ["forecast", "temperature"],
      parameters: {
        type: "object",
        properties: { location: { type: "string" } },
        required: ["location"]
      }
    },
    {
      id: "get_calendar_events",
      name: "get_calendar_events",
      description: "Manage and check calendar events.",
      category: "calendar",
      tags: ["calendar", "schedule", "read"],
      parameters: {
        type: "object",
        properties: { start_date: { type: "string" } }
      }
    },
    {
      id: "create_calendar_event",
      name: "create_calendar_event",
      description: "Add an event or meeting to the calendar.",
      category: "calendar",
      tags: ["calendar", "schedule", "write"],
      parameters: {
        type: "object",
        properties: { title: { type: "string" }, start_time: { type: "string" } },
        required: ["title", "start_time"]
      }
    },
    {
      id: "send_email",
      name: "send_email",
      description: "Send an email message to recipients.",
      category: "email",
      tags: ["email", "outbox", "send"],
      parameters: {
        type: "object",
        properties: { recipient: { type: "string" }, subject: { type: "string" }, body: { type: "string" } },
        required: ["recipient", "subject", "body"]
      }
    },
    {
      id: "search_email",
      name: "search_email",
      description: "Search email inbox and messages.",
      category: "email",
      tags: ["email", "inbox", "search"],
      parameters: {
        type: "object",
        properties: { query: { type: "string" } },
        required: ["query"]
      }
    },
    {
      id: "calculate",
      name: "calculate",
      description: "Compute math expressions and numeric operations.",
      category: "math",
      tags: ["math", "arithmetic"],
      parameters: {
        type: "object",
        properties: { expression: { type: "string" } },
        required: ["expression"]
      }
    },
    {
      id: "get_stock_price",
      name: "get_stock_price",
      description: "Get market stock prices and financial tickers.",
      category: "finance",
      tags: ["stocks", "finance", "quotes"],
      parameters: {
        type: "object",
        properties: { symbol: { type: "string" } },
        required: ["symbol"]
      }
    }
  ]
};

export const OPTIMIZED_DESCRIPTIONS: Record<string, string> = {
  search_web:
    "Search the public internet and world wide web for current news, facts, Wikipedia articles, and public information. Use for external world queries. Do not use for searching internal company documents, uploaded files, private emails, or database records.",
  search_documents:
    "Search user-uploaded files, corporate documents, PDFs, internal handbooks, and policies. Use for queries regarding company files and uploaded attachments. Do not use for live web searches or structured database tables.",
  query_database:
    "Execute structured SQL queries or relational data lookups against database tables (users, orders, analytics, billing). Use for tabular records and aggregated metrics. Do not use for freeform text document search or raw arithmetic.",
  get_weather:
    "Retrieve current weather conditions, temperatures, forecasts, precipitation, and meteorological data for any specified city or coordinates. Do not use for general climate research articles.",
  get_calendar_events:
    "Inspect, view, and read existing meetings and scheduled events on the user's calendar. Use to check availability, upcoming appointments, or agenda details. Do NOT use to create, schedule, or modify calendar events.",
  create_calendar_event:
    "Schedule and create a new calendar event, meeting, appointment, or focus block. Use when the user requests to book, schedule, or add an event. Do NOT use for checking or reading existing calendar events.",
  send_email:
    "Compose and send an outgoing email message to designated recipients. Use when sending updates, replies, or notices. Do NOT use for searching through past emails or inbox messages.",
  search_email:
    "Search through received email messages, inbox, sent folder, and mail archives. Use to locate past emails, sender messages, or receipts received via email. Do NOT use for sending emails or searching uploaded local files.",
  calculate:
    "Evaluate mathematical formulas, arithmetic computations (addition, multiplication, compound interest, tips, roots). Use purely for numeric math expressions. Do NOT use for querying database tables or counts.",
  get_stock_price:
    "Retrieve current real-time market stock quotes, equity ticker prices, and financial valuations for listed companies (e.g. AAPL, MSFT, NVDA). Do NOT use for general company news articles or historical encyclopedia lookups."
};

export const SAMPLE_CANDIDATES: Candidate[] = [
  {
    id: "cand_baseline",
    candidate_identifier: "cand_baseline",
    iteration: 0,
    descriptions: DEFAULT_TOOLS.tools.reduce((acc, t) => ({ ...acc, [t.id]: t.description }), {}),
    diff_summary: {},
    validation_accuracy: 75.0,
    validation_macro_accuracy: 73.5,
    validation_no_tool_accuracy: 100.0,
    validation_avg_latency_ms: 58.6,
    validation_avg_tokens: 554.6,
    status: "baseline",
    created_at: Date.now() - 3600000
  },
  {
    id: "cand_iter_1_var_1",
    candidate_identifier: "cand_iter_1_var_1",
    iteration: 1,
    parent_candidate_id: "cand_baseline",
    descriptions: OPTIMIZED_DESCRIPTIONS,
    diff_summary: {
      search_web: { before: "Search the web for information and facts.", after: OPTIMIZED_DESCRIPTIONS.search_web, is_modified: true },
      search_documents: { before: "Search files and documents for information.", after: OPTIMIZED_DESCRIPTIONS.search_documents, is_modified: true },
      get_calendar_events: { before: "Manage and check calendar events.", after: OPTIMIZED_DESCRIPTIONS.get_calendar_events, is_modified: true },
      create_calendar_event: { before: "Add an event or meeting to the calendar.", after: OPTIMIZED_DESCRIPTIONS.create_calendar_event, is_modified: true }
    },
    validation_accuracy: 95.0,
    validation_macro_accuracy: 94.7,
    validation_no_tool_accuracy: 100.0,
    validation_avg_latency_ms: 61.2,
    validation_avg_tokens: 612.0,
    test_accuracy: 82.5,
    status: "promoted",
    created_at: Date.now() - 1800000
  },
  {
    id: "cand_iter_1_var_2",
    candidate_identifier: "cand_iter_1_var_2",
    iteration: 1,
    parent_candidate_id: "cand_baseline",
    descriptions: DEFAULT_TOOLS.tools.reduce((acc, t) => ({ ...acc, [t.id]: `${t.description} Quick search.` }), {}),
    diff_summary: {},
    validation_accuracy: 70.0,
    validation_macro_accuracy: 68.2,
    validation_no_tool_accuracy: 90.0,
    validation_avg_latency_ms: 54.0,
    validation_avg_tokens: 490.0,
    status: "rejected",
    rejection_reason: "Overall accuracy regressed: 70.0% vs baseline 75.0% (delta -5.0pp)",
    created_at: Date.now() - 1500000
  }
];

export const INITIAL_EXPERIMENT: Experiment = {
  id: "exp_opt_001",
  project_id: "proj_default",
  name: "Production Agent Reliability Benchmark",
  tool_collection_version_id: "col_ver_default",
  dataset_version_id: "ds_ver_default",
  target_provider: "simulated",
  target_model: "simulated-agent-v1",
  status: "completed",
  stopping_reason: "Target accuracy reached (95.0% >= 95.0%)",
  best_candidate_id: "cand_iter_1_var_1",
  summary_metrics: {
    baseline_val_accuracy: 75.0,
    optimized_val_accuracy: 95.0,
    val_accuracy_lift: 20.0,
    baseline_test_accuracy: 80.0,
    final_test_accuracy: 82.5,
    test_accuracy_lift: 2.5,
    total_candidates: 3,
    total_iterations: 1,
    confusion_matrix: {
      search_web: { search_web: 5, search_documents: 0, NO_TOOL: 0 },
      search_documents: { search_documents: 6, search_email: 0, NO_TOOL: 0 },
      query_database: { query_database: 4, calculate: 0, NO_TOOL: 0 },
      get_calendar_events: { get_calendar_events: 4, create_calendar_event: 0, NO_TOOL: 0 },
      create_calendar_event: { create_calendar_event: 4, get_calendar_events: 0, NO_TOOL: 0 },
      send_email: { send_email: 3, search_email: 0, NO_TOOL: 0 },
      search_email: { search_email: 4, search_documents: 0, NO_TOOL: 0 },
      calculate: { calculate: 4, query_database: 0, NO_TOOL: 0 },
      get_stock_price: { get_stock_price: 3, search_web: 0, NO_TOOL: 0 },
      get_weather: { get_weather: 3, NO_TOOL: 0 },
      NO_TOOL: { NO_TOOL: 4, search_documents: 0 }
    }
  },
  created_at: Date.now() - 7200000,
  completed_at: Date.now() - 3600000
};
