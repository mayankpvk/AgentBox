from pathlib import Path, PureWindowsPath


class Workspace:
    def __init__(self, root: str):
        self.root = Path(root).resolve()
        self.root.mkdir(parents=True, exist_ok=True)

    def resolve_path(self, path: str) -> Path:
        if not isinstance(path, str) or not path:
            raise ValueError("Invalid path")

        requested_path = Path(path)
        windows_path = PureWindowsPath(path)

        # Reject Unix and Windows absolute paths, including drive paths.
        if requested_path.is_absolute() or windows_path.is_absolute() or windows_path.drive:
            raise ValueError("Absolute paths are not allowed")

        resolved = (self.root / requested_path).resolve()

        try:
            resolved.relative_to(self.root)
        except ValueError:
            raise ValueError("Path escapes workspace")

        return resolved

    def create_file(self, path: str, content: str):
        file_path = self.resolve_path(path)
        file_path.parent.mkdir(parents=True, exist_ok=True)
        file_path.write_text(content, encoding="utf-8")

    def read_file(self, path: str) -> str:
        file_path = self.resolve_path(path)

        if not file_path.is_file():
            raise FileNotFoundError(f"File not found: {path}")

        return file_path.read_text(encoding="utf-8")
