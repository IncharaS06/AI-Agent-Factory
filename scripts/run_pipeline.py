import argparse
import sys
import time
from pathlib import Path
from typing import Any

import httpx

DEFAULT_EMAIL = "demo@example.com"
DEFAULT_PASSWORD = "super-secret-password"


class PipelineError(RuntimeError):
    pass


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Run the AI Agent Factory demo pipeline.")
    parser.add_argument("--base-url", default="http://127.0.0.1:8000")
    parser.add_argument("--email", default=DEFAULT_EMAIL)
    parser.add_argument("--password", default=DEFAULT_PASSWORD)
    parser.add_argument("--project-name", default="Demo Agent Factory Project")
    parser.add_argument("--sample", default="tests/samples/sample_brd.md")
    parser.add_argument("--bundle-out", default="demo_bundle.zip")
    parser.add_argument("--timeout-seconds", type=int, default=60)
    parser.add_argument("--auto-approve", action="store_true", default=True)
    return parser


def request_json(
    client: httpx.Client,
    method: str,
    url: str,
    *,
    expected_status: int | set[int] = 200,
    **kwargs,
) -> dict[str, Any]:
    response = client.request(method, url, **kwargs)
    expected = {expected_status} if isinstance(expected_status, int) else expected_status
    if response.status_code not in expected:
        raise PipelineError(
            f"{method} {url} failed with {response.status_code}: {response.text}",
        )
    if not response.content:
        return {}
    return response.json()


def register_or_ignore(client: httpx.Client, base_url: str, email: str, password: str) -> None:
    response = client.post(
        f"{base_url}/auth/register",
        json={"email": email, "password": password},
    )
    if response.status_code in {201, 409}:
        return
    raise PipelineError(f"register failed with {response.status_code}: {response.text}")


def login(client: httpx.Client, base_url: str, email: str, password: str) -> dict[str, str]:
    payload = request_json(
        client,
        "POST",
        f"{base_url}/auth/login",
        json={"email": email, "password": password},
    )
    return {"Authorization": f"Bearer {payload['access_token']}"}


def create_project(
    client: httpx.Client,
    base_url: str,
    headers: dict[str, str],
    name: str,
) -> dict[str, Any]:
    return request_json(
        client,
        "POST",
        f"{base_url}/projects",
        expected_status=201,
        headers=headers,
        json={"name": name, "description": "Created by scripts/run_pipeline.py"},
    )


def upload_document(
    client: httpx.Client,
    base_url: str,
    headers: dict[str, str],
    project_id: str,
    sample_path: Path,
) -> dict[str, Any]:
    with sample_path.open("rb") as file_obj:
        return request_json(
            client,
            "POST",
            f"{base_url}/projects/{project_id}/documents",
            expected_status={200, 202},
            headers=headers,
            data={"kind": "BRD"},
            files={"file": (sample_path.name, file_obj, "text/markdown")},
        )


def trigger_workflow(
    client: httpx.Client,
    base_url: str,
    headers: dict[str, str],
    project_id: str,
    workflow: str,
    input_payload: dict[str, Any],
) -> dict[str, Any]:
    return request_json(
        client,
        "POST",
        f"{base_url}/projects/{project_id}/workflows/{workflow}",
        expected_status=202,
        headers=headers,
        json={"input": input_payload},
    )


def get_run(
    client: httpx.Client,
    base_url: str,
    headers: dict[str, str],
    project_id: str,
    run_id: str,
) -> dict[str, Any]:
    return request_json(
        client,
        "GET",
        f"{base_url}/projects/{project_id}/runs/{run_id}",
        headers=headers,
    )


def wait_for_run_status(
    client: httpx.Client,
    base_url: str,
    headers: dict[str, str],
    project_id: str,
    run_id: str,
    desired: set[str],
    timeout_seconds: int,
) -> dict[str, Any]:
    deadline = time.monotonic() + timeout_seconds
    while time.monotonic() < deadline:
        run = get_run(client, base_url, headers, project_id, run_id)
        if run["status"] in desired:
            return run
        if run["status"] == "failed":
            raise PipelineError(f"run {run_id} failed: {run.get('last_error')}")
        time.sleep(0.5)
    raise PipelineError(f"timed out waiting for run {run_id} to reach {desired}")


def approve_run(
    client: httpx.Client,
    base_url: str,
    headers: dict[str, str],
    project_id: str,
    run_id: str,
) -> None:
    request_json(
        client,
        "POST",
        f"{base_url}/projects/{project_id}/runs/{run_id}/approve",
        headers=headers,
    )


def download_bundle(
    client: httpx.Client,
    base_url: str,
    headers: dict[str, str],
    project_id: str,
    run_id: str,
    output_path: Path,
) -> None:
    response = client.get(
        f"{base_url}/projects/{project_id}/runs/{run_id}/artifacts",
        headers=headers,
    )
    if response.status_code != 200:
        raise PipelineError(f"bundle download failed with {response.status_code}: {response.text}")
    output_path.write_bytes(response.content)


def run_pipeline(args: argparse.Namespace) -> None:
    sample_path = Path(args.sample)
    if not sample_path.exists():
        raise PipelineError(f"sample file does not exist: {sample_path}")

    with httpx.Client(timeout=30.0) as client:
        print("[1/9] Register/login")
        register_or_ignore(client, args.base_url, args.email, args.password)
        headers = login(client, args.base_url, args.email, args.password)

        print("[2/9] Create project")
        project = create_project(client, args.base_url, headers, args.project_name)
        project_id = project["id"]
        print(f"      project_id={project_id}")

        print("[3/9] Upload sample BRD")
        document = upload_document(client, args.base_url, headers, project_id, sample_path)
        document_id = document["id"]
        print(f"      document_id={document_id}")

        print("[4/9] Requirements workflow")
        requirements_run = trigger_workflow(
            client,
            args.base_url,
            headers,
            project_id,
            "requirements",
            {"document_ids": [document_id]},
        )
        wait_for_run_status(
            client,
            args.base_url,
            headers,
            project_id,
            requirements_run["run_id"],
            {"awaiting_approval", "paused"},
            args.timeout_seconds,
        )
        approve_run(client, args.base_url, headers, project_id, requirements_run["run_id"])

        print("[5/9] Planning workflow")
        planning_run = trigger_workflow(client, args.base_url, headers, project_id, "planning", {})
        wait_for_run_status(
            client,
            args.base_url,
            headers,
            project_id,
            planning_run["run_id"],
            {"awaiting_approval"},
            args.timeout_seconds,
        )
        approve_run(client, args.base_url, headers, project_id, planning_run["run_id"])

        print("[6/9] Code generation workflow")
        codegen_run = trigger_workflow(client, args.base_url, headers, project_id, "codegen", {})
        wait_for_run_status(
            client,
            args.base_url,
            headers,
            project_id,
            codegen_run["run_id"],
            {"awaiting_approval"},
            args.timeout_seconds,
        )

        print("[7/9] Download bundle")
        bundle_out = Path(args.bundle_out)
        download_bundle(
            client,
            args.base_url,
            headers,
            project_id,
            codegen_run["run_id"],
            bundle_out,
        )
        print(f"      bundle={bundle_out.resolve()}")

        print("[8/9] Fetch traceability")
        traceability = request_json(
            client,
            "GET",
            f"{args.base_url}/projects/{project_id}/traceability",
            headers=headers,
        )
        print(
            "      trace links:",
            len(traceability["document_sections_to_requirements"]),
            len(traceability["requirements_to_tasks"]),
            len(traceability["tasks_to_files"]),
        )

        print("[9/9] Final approval")
        approve_run(client, args.base_url, headers, project_id, codegen_run["run_id"])
        print("Pipeline completed successfully.")


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    try:
        run_pipeline(args)
    except Exception as exc:  # noqa: BLE001
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
