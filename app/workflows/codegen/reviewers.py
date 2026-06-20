from app.workflows.codegen.schemas import GeneratedFile, ReviewerReport


def review_generated_files(files: list[GeneratedFile]) -> list[ReviewerReport]:
    return [
        _workflow_review(files),
        _prompt_review(files),
        _security_review(files),
    ]


def _workflow_review(files: list[GeneratedFile]) -> ReviewerReport:
    passed = bool(files)
    return ReviewerReport(
        reviewer="workflow_reviewer",
        passed=passed,
        score=0.9 if passed else 0.0,
        findings=[] if passed else ["No generated files were produced."],
    )


def _prompt_review(files: list[GeneratedFile]) -> ReviewerReport:
    combined = "\n".join(file.content for file in files).lower()
    unsafe = "system prompt" in combined or "jwt_secret" in combined
    return ReviewerReport(
        reviewer="prompt_reviewer",
        passed=not unsafe,
        score=0.9 if not unsafe else 0.4,
        findings=[]
        if not unsafe
        else ["Generated content appears to expose sensitive prompt/secret text."],
    )


def _security_review(files: list[GeneratedFile]) -> ReviewerReport:
    combined = "\n".join(file.content for file in files).lower()
    unsafe = "password =" in combined or "secret =" in combined
    return ReviewerReport(
        reviewer="security_reviewer",
        passed=not unsafe,
        score=0.9 if not unsafe else 0.5,
        findings=[] if not unsafe else ["Generated content may hardcode a password or secret."],
    )
