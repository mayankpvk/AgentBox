import pytest

from agentbox.workspace import Workspace


def test_create_and_read_file(tmp_path):
    workspace = Workspace(str(tmp_path))

    workspace.create_file("hello.txt", "Hello AgentBox")

    assert workspace.read_file("hello.txt") == "Hello AgentBox"


def test_nested_file(tmp_path):
    workspace = Workspace(str(tmp_path))

    workspace.create_file("documents/notes.txt", "Important notes")

    assert workspace.read_file("documents/notes.txt") == "Important notes"


def test_block_absolute_path(tmp_path):
    workspace = Workspace(str(tmp_path))

    with pytest.raises(ValueError):
        workspace.read_file("C:/Windows/win.ini")


def test_block_path_traversal(tmp_path):
    workspace = Workspace(str(tmp_path))

    with pytest.raises(ValueError):
        workspace.read_file("../../secret.txt")


def test_block_symlink_escape(tmp_path):
    workspace = Workspace(str(tmp_path))

    outside = tmp_path.parent / "outside_secret.txt"
    outside.write_text("Secret data")

    link = tmp_path / "secret_link"

    try:
        link.symlink_to(outside)
    except OSError:
        pytest.skip("Symlink creation requires additional Windows privileges")

    with pytest.raises(ValueError):
        workspace.read_file("secret_link")
