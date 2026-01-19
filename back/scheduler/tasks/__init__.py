"""Tasks package for scheduler.

Available tasks:
- example_task: Template task demonstrating the scheduler pattern

Add your domain-specific tasks here and export them.
"""

from tasks.example_task import run_example_task

__all__ = [
    "run_example_task",
]
