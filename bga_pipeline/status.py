"""Execution states shared by the CLI and reports (not biological outcomes)."""
LABELS = {
    "completed": "🟢 Completed",
    "failed": "🔴 Failed",
    "warning": "🟡 Warning",
    "skipped": "⚪ Skipped",
    "not_available": "⚫ Not available",
}

def status_label(value):
    return LABELS.get(value, LABELS["not_available"])

def announce(module, state, detail=""):
    print(f"[{module}] {status_label(state)}" + (f" — {detail}" if detail else ""))
