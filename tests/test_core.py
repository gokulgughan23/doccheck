from pathlib import Path

from doccheck.core import check_file, extract_blocks


def write(tmp_path: Path, text: str) -> Path:
    path = tmp_path / "page.md"
    path.write_text(text)
    return path


def test_finds_python_blocks_and_line_numbers(tmp_path):
    path = write(tmp_path, "# Title\n\n```py\nx = 1\n```\n\n```bash\nls\n```\n")
    blocks = extract_blocks(path)
    assert len(blocks) == 1
    assert blocks[0].start_line == 4
    assert blocks[0].code == "x = 1"


def test_catches_pipe_pipeline_typo(tmp_path):
    path = write(
        tmp_path,
        "```py\n"
        "from diffusers import DiffusionPipeline\n"
        "pipeline = DiffusionPipeline.from_pretrained('x')\n"
        "pipe.to('cuda')\n"
        "```\n",
    )
    problems, checked, _ = check_file(path)
    assert checked == 1
    assert len(problems) == 1
    assert problems[0].line == 4
    assert "undefined name 'pipe'" in problems[0].message
    assert "did you mean 'pipeline'" in problems[0].message


def test_names_from_earlier_blocks_count(tmp_path):
    path = write(
        tmp_path,
        "```py\nimport torch\nmodel = torch.nn.Linear(2, 2)\n```\n\n"
        "```py\nimport torch\nmodel.eval()\n```\n",
    )
    problems, _, _ = check_file(path)
    assert problems == []


def test_excerpts_without_imports_are_skipped(tmp_path):
    path = write(tmp_path, "```py\nmodel.train(args.epochs)\n```\n")
    problems, checked, skipped = check_file(path)
    assert problems == [] and checked == 0 and skipped == 1


def test_invalid_python_is_skipped(tmp_path):
    path = write(tmp_path, "```py\nimport os\n>>> this is not python\n```\n")
    problems, checked, skipped = check_file(path)
    assert problems == [] and checked == 0 and skipped == 1


def test_ignored_names_are_not_reported(tmp_path):
    path = write(
        tmp_path,
        "```py\nfrom diffusers import DiffusionPipeline\n"
        "pipeline = DiffusionPipeline.from_pretrained(output_dir)\n```\n",
    )
    problems, _, _ = check_file(path)
    assert len(problems) == 1  # output_dir is reported by default

    problems, _, _ = check_file(path, ignore={"output_dir"})
    assert problems == []


def test_used_before_defined(tmp_path):
    path = write(
        tmp_path,
        "```py\nimport torch\nprint(mask)\nmask = torch.ones(2)\n```\n",
    )
    problems, _, _ = check_file(path)
    assert len(problems) == 1
    assert problems[0].message == "'mask' is used before it is defined"