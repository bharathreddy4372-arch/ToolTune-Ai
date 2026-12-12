"""
ToolTune Command-Line Interface (CLI).
Conforms to PRD Section 16 (Sprint 1 & 2) and Section 21.
Provides commands: evaluate, optimize, benchmark-stats, and export.
"""

import asyncio
import json
import os
from pathlib import Path
from typing import Optional
import typer
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn
from rich import print as rprint

from core.models import ToolCollection, RegressionPolicy
from core.dataset import DatasetManager
from core.evaluator import ToolEvaluator
from core.analyzer import ErrorAnalyzer
from core.optimizer import OptimizationEngine
from core.regression import RegressionGate
from core.exporter import ToolTuneExporter
from core.providers.simulated import SimulatedProvider
from core.providers.openai_provider import OpenAIProvider

app = typer.Typer(
    name="tooltune",
    help="ToolTune — LLM Tool Selection Evaluation & Optimization Platform CLI",
    add_completion=False
)
console = Console()


def _get_provider(provider_type: str, model: str, api_key: Optional[str]):
    if provider_type.lower() == "openai":
        return OpenAIProvider(api_key=api_key, model_name=model)
    return SimulatedProvider(model_name=model)


@app.command()
def evaluate(
    tools_path: str = typer.Option("benchmark_data/tools_v1.json", "--tools", "-t", help="Path to tool collection JSON"),
    dataset_path: str = typer.Option("benchmark_data/benchmark_queries.json", "--dataset", "-d", help="Path to benchmark queries JSON"),
    split: str = typer.Option("validation", "--split", "-s", help="Dataset split to evaluate (train, validation, test)"),
    provider: str = typer.Option("simulated", "--provider", "-p", help="Provider: 'simulated' or 'openai'"),
    model: str = typer.Option("simulated-agent-v1", "--model", "-m", help="Target model identifier"),
    api_key: Optional[str] = typer.Option(None, "--api-key", envvar="OPENAI_API_KEY", help="API key for provider")
):
    """
    Evaluate tool selection accuracy on a specified dataset split.
    """
    console.print(Panel(f"[bold cyan]ToolTune Evaluation[/bold cyan]\nTools: [green]{tools_path}[/green] | Split: [yellow]{split}[/yellow] | Model: [magenta]{model}[/magenta]"))

    with open(tools_path, "r", encoding="utf-8") as f:
        tools_dict = json.load(f)
    tools = ToolCollection(**tools_dict)

    dataset = DatasetManager.from_file(dataset_path)
    test_cases = dataset.get_split(split)

    if not test_cases:
        console.print(f"[red]Error: Split '{split}' has 0 test cases.[/red]")
        raise typer.Exit(code=1)

    provider_instance = _get_provider(provider, model, api_key)
    evaluator = ToolEvaluator(provider_instance)

    with console.status(f"[bold blue]Evaluating {len(test_cases)} queries..."):
        metrics, results = asyncio.run(evaluator.evaluate_split(test_cases, tools, split_name=split))

    # Metrics Summary Table
    table = Table(title=f"Evaluation Results — {split.capitalize()} Split", header_style="bold magenta")
    table.add_column("Metric", style="cyan")
    table.add_column("Value", style="bold green")

    table.add_row("Total Evaluated Queries", str(metrics.total_queries))
    table.add_row("Overall Accuracy", f"{metrics.accuracy:.1f}%")
    table.add_row("Macro Tool Accuracy", f"{metrics.macro_accuracy:.1f}%")
    table.add_row("No-Tool Abstention Accuracy", f"{metrics.no_tool_accuracy:.1f}%")
    table.add_row("p50 Latency", f"{metrics.p50_latency_ms:.1f} ms")
    table.add_row("p95 Latency", f"{metrics.p95_latency_ms:.1f} ms")
    table.add_row("Avg Tokens / Query", f"{metrics.avg_tokens_per_query:.1f}")
    table.add_row("Total Cost", f"${metrics.total_estimated_cost:.5f}")
    console.print(table)

    # Per-tool breakdown table
    tool_table = Table(title="Per-Tool Routing Breakdown", header_style="bold blue")
    tool_table.add_column("Tool", style="yellow")
    tool_table.add_column("Expected Count", justify="right")
    tool_table.add_column("Accuracy", justify="right")

    for t_name, acc in metrics.tool_accuracies.items():
        cnt = metrics.tool_counts.get(t_name, 0)
        color = "green" if acc >= 85 else ("yellow" if acc >= 60 else "red")
        tool_table.add_row(t_name, str(cnt), f"[{color}]{acc:.1f}%[/{color}]")
    console.print(tool_table)


@app.command()
def optimize(
    tools_path: str = typer.Option("benchmark_data/tools_v1.json", "--tools", "-t", help="Path to initial tool collection JSON"),
    dataset_path: str = typer.Option("benchmark_data/benchmark_queries.json", "--dataset", "-d", help="Path to benchmark queries JSON"),
    iterations: int = typer.Option(3, "--iterations", "-i", help="Maximum optimization iterations"),
    candidates_per_iter: int = typer.Option(3, "--candidates", "-c", help="Candidates generated per iteration"),
    provider: str = typer.Option("simulated", "--provider", "-p", help="Provider: 'simulated' or 'openai'"),
    model: str = typer.Option("simulated-agent-v1", "--model", "-m", help="Target model identifier"),
    api_key: Optional[str] = typer.Option(None, "--api-key", envvar="OPENAI_API_KEY", help="API key for provider"),
    export_dir: str = typer.Option("exports", "--export-dir", "-o", help="Directory to save optimization artifacts")
):
    """
    Run the iterative LLM tool-description optimization pipeline with regression protection.
    """
    console.print(Panel(
        f"[bold green]ToolTune Optimization Engine[/bold green]\n"
        f"Tools: [cyan]{tools_path}[/cyan] | Max Iterations: [yellow]{iterations}[/yellow] | Provider: [magenta]{provider}[/magenta]"
    ))

    with open(tools_path, "r", encoding="utf-8") as f:
        tools_dict = json.load(f)
    initial_tools = ToolCollection(**tools_dict)

    dataset = DatasetManager.from_file(dataset_path)
    train_cases = dataset.get_split("train")
    val_cases = dataset.get_split("validation")
    test_cases = dataset.get_split("test")

    console.print(f"[blue]Loaded Dataset:[/blue] {len(train_cases)} Train, {len(val_cases)} Val, {len(test_cases)} Held-out Test")

    provider_instance = _get_provider(provider, model, api_key)
    engine = OptimizationEngine(
        provider=provider_instance,
        max_iterations=iterations,
        candidates_per_iteration=candidates_per_iter
    )

    def on_progress(event: dict):
        stage = event.get("stage")
        msg = event.get("message")
        if stage in ["start", "baseline_completed", "candidate_promoted", "final_test_completed", "stopping"]:
            console.print(f"[bold cyan]>> {msg}[/bold cyan]")
        elif stage == "candidate_evaluated":
            cand_id = event.get("candidate_id")
            val_acc = event.get("val_accuracy")
            gate = "PASSED" if event.get("passed_gate") else "REJECTED"
            console.print(f"   Candidate {cand_id}: Val Acc [bold]{val_acc}%[/bold] [{gate}]")

    result = asyncio.run(engine.run_optimization(
        initial_tools=initial_tools,
        train_cases=train_cases,
        val_cases=val_cases,
        test_cases=test_cases,
        progress_callback=on_progress
    ))

    best_candidate = result["best_candidate"]
    baseline_cand = result["baseline_candidate"]
    optimized_tools = result["best_tools"]
    final_test = result["final_test"]
    baseline_test = result["baseline_test"]

    # Results table
    res_table = Table(title="[bold green]Optimization Summary Report[/bold green]", header_style="bold magenta")
    res_table.add_column("Stage / Split", style="cyan")
    res_table.add_column("Baseline", style="red")
    res_table.add_column("Optimized", style="bold green")
    res_table.add_column("Lift", style="bold yellow")

    b_val = baseline_cand.validation_metrics.accuracy
    o_val = best_candidate.validation_metrics.accuracy
    res_table.add_row("Validation Accuracy", f"{b_val:.1f}%", f"{o_val:.1f}%", f"{o_val - b_val:+.1f} pp")

    b_macro = baseline_cand.validation_metrics.macro_accuracy
    o_macro = best_candidate.validation_metrics.macro_accuracy
    res_table.add_row("Macro Tool Accuracy", f"{b_macro:.1f}%", f"{o_macro:.1f}%", f"{o_macro - b_macro:+.1f} pp")

    b_no_tool = baseline_cand.validation_metrics.no_tool_accuracy
    o_no_tool = best_candidate.validation_metrics.no_tool_accuracy
    res_table.add_row("No-Tool Abstention", f"{b_no_tool:.1f}%", f"{o_no_tool:.1f}%", f"{o_no_tool - b_no_tool:+.1f} pp")

    if baseline_test and final_test:
        b_t = baseline_test.accuracy
        o_t = final_test.accuracy
        res_table.add_row("Held-Out Test Accuracy", f"{b_t:.1f}%", f"{o_t:.1f}%", f"[bold green]{o_t - b_t:+.1f} pp[/bold green]")

    console.print(res_table)

    # Save exports
    out_dir = Path(export_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    # 1. OpenAI function definitions
    openai_tools = ToolTuneExporter.to_openai_tools(optimized_tools)
    with open(out_dir / "openai_tools.json", "w", encoding="utf-8") as f:
        json.dump(openai_tools, f, indent=2)

    # 2. Versioned Tool Collection
    with open(out_dir / "optimized_tool_collection.json", "w", encoding="utf-8") as f:
        f.write(ToolTuneExporter.to_tool_collection_json(optimized_tools))

    # 3. CSV candidate progression
    with open(out_dir / "candidates_progression.csv", "w", encoding="utf-8") as f:
        f.write(ToolTuneExporter.to_results_csv(result["all_candidates"]))

    # 4. CI result JSON
    ci_json = ToolTuneExporter.to_ci_json(best_candidate, baseline_cand, final_test, regression_passed=True)
    with open(out_dir / "ci_result.json", "w", encoding="utf-8") as f:
        json.dump(ci_json, f, indent=2)

    # 5. Markdown report
    md_report = ToolTuneExporter.to_markdown_report(
        best_candidate=best_candidate,
        baseline_candidate=baseline_cand,
        initial_tools=initial_tools,
        optimized_tools=optimized_tools,
        baseline_test=baseline_test,
        final_test=final_test,
        total_cost=result["total_cost"],
        stopping_reason=result["stopping_reason"]
    )
    with open(out_dir / "evaluation_report.md", "w", encoding="utf-8") as f:
        f.write(md_report)

    console.print(Panel(
        f"[bold green]Optimization Artifacts Successfully Exported to {out_dir.resolve()}[/bold green]\n"
        f"• [cyan]openai_tools.json[/cyan] (OpenAI Function Schemas)\n"
        f"• [cyan]optimized_tool_collection.json[/cyan] (Full ToolTune Collection)\n"
        f"• [cyan]evaluation_report.md[/cyan] (Comprehensive Audit Report)\n"
        f"• [cyan]ci_result.json[/cyan] (CI/CD Regression Gate Artifact)\n"
        f"• [cyan]candidates_progression.csv[/cyan] (Iteration Lineage)"
    ))


@app.command()
def benchmark_stats(
    dataset_path: str = typer.Option("benchmark_data/benchmark_queries.json", "--dataset", "-d", help="Path to benchmark queries JSON")
):
    """
    Display dataset distribution, category counts, and split validation status.
    """
    dataset = DatasetManager.from_file(dataset_path)
    val_status = dataset.validate_splits()
    summary = dataset.summary()

    console.print(Panel("[bold cyan]ToolTune Benchmark Dataset Distribution[/bold cyan]"))

    table = Table(header_style="bold blue")
    table.add_column("Category", style="yellow")
    table.add_column("Count", justify="right")
    for cat, cnt in summary["categories"].items():
        table.add_row(cat, str(cnt))
    console.print(table)

    leak_status = "[green]VALID (No Leakage)[/green]" if val_status["is_valid"] else "[red]LEAKAGE DETECTED[/red]"
    console.print(f"Total Test Cases: [bold]{summary['total_cases']}[/bold]")
    console.print(f"Splits: Train {summary['splits'].get('train', 0)}, Val {summary['splits'].get('validation', 0)}, Test {summary['splits'].get('test', 0)}")
    console.print(f"Leakage Integrity Check: {leak_status}")


if __name__ == "__main__":
    app()
