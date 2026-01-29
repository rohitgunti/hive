import json
from typing import Dict, List, Any, Tuple, Optional

def load_jsonl(path: str) -> List[Dict[str, Any]]:
    out = []
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            out.append(json.loads(line))
    return out

def validate_output(output: Dict[str, Any], constraints: Dict[str, Any]) -> List[str]:
    errors: List[str] = []

    # Required fields
    for k in constraints.get("required_fields", []):
        if k not in output:
            errors.append(f"Missing required field: {k}")

    # Enums
    if "priority_values" in constraints:
        if output.get("priority") not in set(constraints["priority_values"]):
            errors.append(f"Invalid priority: {output.get('priority')}")
    if "category_values" in constraints:
        if output.get("category") not in set(constraints["category_values"]):
            errors.append(f"Invalid category: {output.get('category')}")
    if "subcategory_values" in constraints:
        allowed = set(constraints["subcategory_values"])
        subcat = output.get("subcategory")
        if isinstance(subcat, list):
            bad = [s for s in subcat if s not in allowed]
            if bad:
                errors.append(f"Invalid subcategory token(s): {bad}")
        else:
            if subcat not in allowed:
                errors.append(f"Invalid subcategory: {subcat}")
    if "routing_group_values" in constraints:
        if output.get("routing_group") not in set(constraints["routing_group_values"]):
            errors.append(f"Invalid routing_group: {output.get('routing_group')}")

    # Rule: if needs_clarification true => clarifying_questions non-empty
    if output.get("needs_clarification") is True:
        qs = output.get("clarifying_questions", [])
        if not isinstance(qs, list) or len(qs) < 1:
            errors.append("needs_clarification=true but clarifying_questions is empty or not a list")

    # Confidence sanity
    conf = output.get("confidence")
    if conf is not None:
        try:
            c = float(conf)
            if c < 0 or c > 1:
                errors.append("confidence must be between 0 and 1")
        except Exception:
            errors.append("confidence must be numeric")

    return errors

def score_prediction(pred: Dict[str, Any], gold: Dict[str, Any]) -> Dict[str, float]:
    def eq(a, b): return 1.0 if a == b else 0.0
    return {
        "category_acc": eq(pred.get("category"), gold.get("category")),
        "subcategory_acc": eq(pred.get("subcategory"), gold.get("subcategory")),
        "priority_acc": eq(pred.get("priority"), gold.get("priority")),
        "routing_acc": eq(pred.get("routing_group"), gold.get("routing_group")),
        "overall": (eq(pred.get("category"), gold.get("category")) +
                    eq(pred.get("subcategory"), gold.get("subcategory")) +
                    eq(pred.get("priority"), gold.get("priority")) +
                    eq(pred.get("routing_group"), gold.get("routing_group"))) / 4.0
    }
