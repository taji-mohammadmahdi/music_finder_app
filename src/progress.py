import os
from rich.progress import (
    BarColumn, DownloadColumn, Progress, SpinnerColumn,
    TextColumn, TimeRemainingColumn, TransferSpeedColumn,
)


def create_progress(console):
    return Progress(
        SpinnerColumn(),
        TextColumn("[bold cyan]{task.description}"),
        BarColumn(bar_width=None),
        TextColumn("[progress.percentage]{task.percentage:>5.1f}%"),
        DownloadColumn(),
        TransferSpeedColumn(),
        TimeRemainingColumn(),
        console=console,
        transient=False,
    )


def create_progress_hook(progress):
    tasks = {}

    def hook(data):
        status = data.get("status")
        filename = data.get("filename") or "download"
        if status == "downloading":
            downloaded = data.get("downloaded_bytes", 0)
            total = data.get("total_bytes") or data.get("total_bytes_estimate")
            if filename not in tasks:
                tasks[filename] = progress.add_task(
                    os.path.basename(filename), total=total or None
                )
            progress.update(
                tasks[filename], completed=downloaded,
                total=total if total else None,
            )
        elif status == "finished" and filename in tasks:
            task_id = tasks[filename]
            total = progress.tasks[task_id].total
            if total:
                progress.update(task_id, completed=total)
            progress.update(
                task_id,
                description=f"[green]Downloaded: {os.path.basename(filename)}",
            )
    return hook
