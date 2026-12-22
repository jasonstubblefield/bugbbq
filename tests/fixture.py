"""Create a throwaway, offline project for the same exercise on either agent."""

import os
from pathlib import Path
import subprocess
import tempfile


def git_env():
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    return dict(env, GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1",
                GIT_ALLOW_PROTOCOL="file", GIT_AUTHOR_NAME="Fixture", GIT_COMMITTER_NAME="Fixture",
                GIT_AUTHOR_EMAIL="fixture@example.invalid", GIT_COMMITTER_EMAIL="fixture@example.invalid")


def create(path):
    path.mkdir()
    (path / "shipping.py").write_text(
        'def postage(subtotal):\n    """Free for orders of 50 dollars or more, otherwise 5."""\n'
        '    return 0 if subtotal > 50 else 5\n')
    (path / "test_shipping.py").write_text(
        'import unittest\nfrom shipping import postage\n\n'
        'class Shipping(unittest.TestCase):\n'
        '    def test_normal(self):\n        self.assertEqual(postage(25), 5)\n')
    for args in (("init", "-q", "-b", "main"), ("add", "shipping.py", "test_shipping.py"),
                 ("commit", "-qm", "Initial postage calculator")):
        subprocess.run(["git", *args], cwd=path, env=git_env(), check=True)
    return path.resolve()


if __name__ == "__main__":
    print(create(Path(tempfile.mkdtemp(prefix="bbq-check-")) / "shop"))
