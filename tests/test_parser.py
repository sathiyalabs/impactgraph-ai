from analyzer.commit_labels import find_commit_labels
from analyzer.graph import build_dependency_graph
from analyzer.parser import extract_imports


def test_unparseable_files_are_skipped(tmp_path):
    (tmp_path / "latin1.py").write_bytes(b"name = '\xff\xfe'\n")
    (tmp_path / "broken.py").write_text("def (:\n", encoding="utf-8")
    (tmp_path / "ok.py").write_text("import broken\n", encoding="utf-8")

    assert extract_imports(tmp_path / "latin1.py") == []
    assert extract_imports(tmp_path / "broken.py") == []

    graph = build_dependency_graph(str(tmp_path))
    assert set(graph.nodes) == {"latin1.py", "broken.py", "ok.py"}


def test_find_commit_labels_runs(tmp_path):
    import subprocess

    def git(*args):
        subprocess.run(["git", *args], cwd=tmp_path, check=True, capture_output=True)

    git("init", "-b", "main")
    git("config", "user.name", "Regression Test")
    git("config", "user.email", "test@example.invalid")
    (tmp_path / "app.py").write_text("x = 1\n", encoding="utf-8")
    git("add", "app.py")
    git("commit", "-m", "Fix crash on empty input")

    labels = find_commit_labels(str(tmp_path), 5)
    assert [item["label"] for item in labels] == ["BUG_FIX"]
