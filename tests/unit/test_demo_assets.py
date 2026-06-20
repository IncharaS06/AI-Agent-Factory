from pathlib import Path

from scripts.run_pipeline import build_parser


def test_sample_brd_exists_and_contains_requirements():
    sample = Path("tests/samples/sample_brd.md")

    assert sample.exists()
    content = sample.read_text(encoding="utf-8")
    assert "Functional Requirements" in content
    assert "Requirement: User can upload" in content


def test_run_pipeline_parser_defaults():
    parser = build_parser()
    args = parser.parse_args([])

    assert args.base_url == "http://127.0.0.1:8000"
    assert args.sample == "tests/samples/sample_brd.md"
    assert args.bundle_out == "demo_bundle.zip"
