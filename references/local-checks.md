# Local checks

The helper reads only the files and disk roots you name. Use Python 3.10 or later. Review the checklist before running it. Choose trusted local paths and keep your real file outside the skill, outside shared folders and out of version control. No external package, password, microphone or admin access is needed.

## Start with one check

Save this as `checks.local.json` in a private folder. Replace `export.zip` with an existing output you want to monitor. A relative path starts in the folder containing the checklist.

```json
[
  {"type": "file", "name": "Export file", "path": "export.zip", "max_hours": 30}
]
```

From the skill folder, pass the location of that checklist.

```sh
python3 scripts/check.py --config /path/to/checks.local.json
```

Add `--json` for a machine-readable report. The report includes each label, the observation and time or free space. It omits file paths and file contents. Keep labels generic. The script prints to standard output and saves nothing.

## Add checks to the same list

Here’s a complete example with three checks. All names, thresholds and paths are examples. Replace them or remove the entries you don’t need.

```json
[
  {"type": "file", "name": "Export file", "path": "export.zip", "max_hours": 30},
  {"type": "disk", "name": "Working disk", "path": "/", "min_gib": 20},
  {"type": "job", "name": "Daily export", "path": "last-run.json", "max_hours": 26}
]
```

- **File** checks the modification time of a non-empty regular file without reading its contents. An empty, missing or future-dated file gives an unknown result.
- **Disk** checks available gibibytes on a mounted disk root. Choose the exact mount point. The example uses the startup disk on macOS or Linux. Confirm the mounted volume is the intended one before relying on the figure. A missing mount or ordinary folder gives an unknown result.
- **Job** reads a small JSON record of the latest completed attempt, including failures. Only use it if the job already produces that evidence. Otherwise ask the agent to read the job’s native history. Never create a success record just to satisfy a check.

The record below is invented. Use the same job label, a result of `ok` or `failed` and the actual finish time with seconds and a UTC offset or `Z`.

```json
{"job": "Daily export", "result": "ok", "finished_at": "2026-01-09T02:10:00Z"}
```

Each label must be unique. Start it with a letter or digit and use up to 64 ASCII letters, digits, spaces, dots, underscores or hyphens. Limits must be positive. Each JSON file must be UTF-8, at most 256 KiB, with just the fields shown and no duplicate keys. Use real files and disk roots, not symbolic links. Paths are literal. Shell variables and wildcards are never expanded.

## Read the report

| Result | What to do |
| --- | --- |
| OK | The supplied observation met the limit. For a job, check that the finish time belongs to the expected run. |
| FAILED | The job reported a failure. Check the run history for its cause. |
| STALE | The last observation is older than allowed. Check for a missed run, a delay or an outdated record. |
| LOW | Free space fell below your limit. Check what grew before deciding what to do. |
| UNKNOWN | The evidence is missing, inconsistent or unreadable. Check the source or access. Keep this item open. |

A job can have a recent success and still miss its next deadline. The helper checks age. The agent checks deadlines in the scheduler’s time zone. Exit code 0 means all local checks passed or the demo ran, 1 means at least one check needs attention and 2 means the arguments or checklist are invalid.
