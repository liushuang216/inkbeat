"""Self-contained shot files and Python projects."""

from .project import Project
from .recipe import TEMPLATES, compile_project, load_project, template

__all__ = ["Project", "compile_project", "load_project", "template", "TEMPLATES"]
