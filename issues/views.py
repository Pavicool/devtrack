import json
import os
from django.http     import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods

from .models import Reporter, Issue, CriticalIssue, LowPriorityIssue

# ─────────────────────────────────────────────
# File paths  (JSON flat-file storage)
# ─────────────────────────────────────────────

BASE_DIR       = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPORTERS_FILE = os.path.join(BASE_DIR, "reporters.json")
ISSUES_FILE    = os.path.join(BASE_DIR, "issues.json")


# ─────────────────────────────────────────────
# Helpers
# ─────────────────────────────────────────────

def _read(filepath):
    """Read JSON list from file; return empty list if file missing."""
    if not os.path.exists(filepath):
        return []
    with open(filepath, "r") as f:
        return json.load(f)


def _write(filepath, data):
    """Write list to JSON file."""
    with open(filepath, "w") as f:
        json.dump(data, f, indent=2)


def _reporter_exists(reporter_id):
    """Return True if a reporter with the given ID exists."""
    reporters = _read(REPORTERS_FILE)
    return any(r["id"] == reporter_id for r in reporters)


# ─────────────────────────────────────────────
# Reporter views
# ─────────────────────────────────────────────

@csrf_exempt
@require_http_methods(["GET", "POST"])
def reporters(request):
    """
    POST /api/reporters/   — create a reporter
    GET  /api/reporters/   — list all reporters
    GET  /api/reporters/?id=1 — get single reporter
    """

    # ── GET ────────────────────────────────────
    if request.method == "GET":
        reporter_id = request.GET.get("id")
        all_reporters = _read(REPORTERS_FILE)

        # Single reporter by ID
        if reporter_id:
            try:
                reporter_id = int(reporter_id)
            except ValueError:
                return JsonResponse({"error": "ID must be an integer"}, status=400)

            for r in all_reporters:
                if r["id"] == reporter_id:
                    return JsonResponse(r, status=200)
            return JsonResponse({"error": "Reporter not found"}, status=404)

        # All reporters
        return JsonResponse(all_reporters, safe=False, status=200)

    # ── POST ───────────────────────────────────
    try:
        data = json.loads(request.body)
    except json.JSONDecodeError:
        return JsonResponse({"error": "Invalid JSON body"}, status=400)

    # Check required fields
    required = ["id", "name", "email", "team"]
    missing  = [f for f in required if f not in data]
    if missing:
        return JsonResponse(
            {"error": f"Missing required fields: {', '.join(missing)}"}, status=400
        )

    # Duplicate ID check
    all_reporters = _read(REPORTERS_FILE)
    if any(r["id"] == data["id"] for r in all_reporters):
        return JsonResponse({"error": f"Reporter with id {data['id']} already exists"}, status=400)

    # Instantiate + validate (OOP)
    try:
        reporter = Reporter(
            id    = data["id"],
            name  = data["name"],
            email = data["email"],
            team  = data["team"],
        )
        reporter.validate()
    except ValueError as e:
        return JsonResponse({"error": str(e)}, status=400)

    # Persist
    all_reporters.append(reporter.to_dict())
    _write(REPORTERS_FILE, all_reporters)

    return JsonResponse(reporter.to_dict(), status=201)


# ─────────────────────────────────────────────
# Issue views
# ─────────────────────────────────────────────

@csrf_exempt
@require_http_methods(["GET", "POST"])
def issues(request):
    """
    POST /api/issues/             — create an issue
    GET  /api/issues/             — list all issues
    GET  /api/issues/?id=1        — get single issue
    GET  /api/issues/?status=open — filter by status
    """

    # ── GET ────────────────────────────────────
    if request.method == "GET":
        issue_id  = request.GET.get("id")
        status_filter = request.GET.get("status")
        all_issues = _read(ISSUES_FILE)

        # Single issue by ID
        if issue_id:
            try:
                issue_id = int(issue_id)
            except ValueError:
                return JsonResponse({"error": "ID must be an integer"}, status=400)

            for issue in all_issues:
                if issue["id"] == issue_id:
                    return JsonResponse(issue, status=200)
            return JsonResponse({"error": "Issue not found"}, status=404)

        # Filter by status
        if status_filter:
            filtered = [i for i in all_issues if i["status"] == status_filter]
            return JsonResponse(filtered, safe=False, status=200)

        # All issues
        return JsonResponse(all_issues, safe=False, status=200)

    # ── POST ───────────────────────────────────
    try:
        data = json.loads(request.body)
    except json.JSONDecodeError:
        return JsonResponse({"error": "Invalid JSON body"}, status=400)

    # Check required fields
    required = ["id", "title", "description", "status", "priority", "reporter_id"]
    missing  = [f for f in required if f not in data]
    if missing:
        return JsonResponse(
            {"error": f"Missing required fields: {', '.join(missing)}"}, status=400
        )

    # Duplicate ID check
    all_issues = _read(ISSUES_FILE)
    if any(i["id"] == data["id"] for i in all_issues):
        return JsonResponse({"error": f"Issue with id {data['id']} already exists"}, status=400)

    # Reporter must exist (referential integrity)
    if not _reporter_exists(data["reporter_id"]):
        return JsonResponse(
            {"error": f"Reporter with id {data['reporter_id']} not found"}, status=404
        )

    # ── Instantiate correct subclass based on priority (Part B) ──
    priority = data.get("priority", "")

    issue_args = dict(
        id          = data["id"],
        title       = data["title"],
        description = data["description"],
        status      = data["status"],
        priority    = priority,
        reporter_id = data["reporter_id"],
    )

    if priority == "critical":
        issue = CriticalIssue(**issue_args)
    elif priority == "low":
        issue = LowPriorityIssue(**issue_args)
    else:
        issue = Issue(**issue_args)

    # Validate (OOP — from Part A)
    try:
        issue.validate()
    except ValueError as e:
        return JsonResponse({"error": str(e)}, status=400)

    # Build response with describe() message (Part B)
    response_data = issue.to_dict()
    response_data["message"] = issue.describe()

    # Persist
    all_issues.append(issue.to_dict())
    _write(ISSUES_FILE, all_issues)

    return JsonResponse(response_data, status=201)
