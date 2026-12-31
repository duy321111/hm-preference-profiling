import json
import uuid
import time
from pathlib import Path
from datetime import datetime, timezone


class PipelineMetadata:

    def __init__(
        self,
        pipeline_name,
        pipeline_version="1.0",
        metadata_dir="/output/metadata"
    ):
        self.start_time = time.perf_counter()

        self.metadata_dir = Path(metadata_dir)
        self.metadata_dir.mkdir(
            parents=True,
            exist_ok=True
        )

        self.data = {
            "pipeline_run": {
                "run_id": str(uuid.uuid4()),
                "pipeline_name": pipeline_name,
                "pipeline_version": pipeline_version,
                "started_at": datetime.now(
                    timezone.utc
                ).isoformat(),
                "finished_at": None,
                "duration_seconds": None,
                "status": "RUNNING",
                "error_message": None
            },
            "table_run_metrics": [],
            "data_quality_results": []
        }

        self.save()

    def add_table_metrics(
        self,
        table_name,
        source_path,
        target_path,
        input_rows,
        output_rows
    ):
        self.data["table_run_metrics"].append({
            "table_name": table_name,
            "source_path": source_path,
            "target_path": target_path,
            "input_rows": input_rows,
            "output_rows": output_rows,
            "row_delta": output_rows - input_rows
        })

        self.save()

    def add_quality_check(
        self,
        table_name,
        check_name,
        expected,
        observed,
        status
    ):
        self.data["data_quality_results"].append({
            "table_name": table_name,
            "check_name": check_name,
            "expected": expected,
            "observed": observed,
            "status": status
        })

        self.save()

    def finish(self, status, error_message=None):
        run = self.data["pipeline_run"]

        run["finished_at"] = datetime.now(
            timezone.utc
        ).isoformat()

        run["duration_seconds"] = round(
            time.perf_counter() - self.start_time, 2
        )

        run["status"] = status
        run["error_message"] = error_message

        self.save()

    def save(self):
        run_id = self.data["pipeline_run"]["run_id"]

        path = self.metadata_dir / f"{run_id}.json"
        temp_path = path.with_suffix(".tmp")

        temp_path.write_text(
            json.dumps(
                self.data,
                indent=4,
                ensure_ascii=False,
                default=str
            ),
            encoding="utf-8"
        )

        temp_path.replace(path)