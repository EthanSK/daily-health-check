# Daily Health Check

“Did last night’s backup finish? Did my export run? How much room is left on the drive?”

Give your agent a short list of things to check. It looks for the last result of each job and tells you what needs attention. If the backup drive is offline, the report says it couldn’t check the backup. If the export failed, it shows when.

[Skill instructions](SKILL.md) · [Set up local checks](references/local-checks.md) · [Agentic System](https://ethansk.github.io/agentic-system/#daily-health-check)

## Try it

Ask your agent to use the example, or run this from the downloaded folder with Python 3.10 or later.

```sh
python3 scripts/check.py --demo
```

The demo uses invented results. It opens no personal files and needs no account or network connection. You’ll see a failed export, an old backup file, a disk with enough room and a sync the agent couldn’t verify.

## Install the skill

Read the [instructions](SKILL.md) first. For Codex with its default home and Git installed, run the following in a Mac or Linux terminal. Keep any existing installation and its private settings.

```sh
git clone https://github.com/EthanSK/daily-health-check.git "$HOME/.codex/skills/daily-health-check"
```

Start a fresh chat and try this.

> Use $daily-health-check to check my nightly export. Look at its last completed run. If anything failed, show me the time and suggest what to check next. Leave the job alone.

## Make it yours

- Start with one job you already use. Tell the agent where to look for its last result, when you expect it to finish and how late is unusual. Add checks as you go.
- You can use an existing job history or the [optional local helper](references/local-checks.md). The helper uses only the Python standard library. Its reports go to the terminal.
- Keep your real checklist and reports outside this folder. Use short labels. A hosted agent can see what you share with it.
- To get a daily report automatically, ask your scheduler to run the same review at a time you choose. Check the first report arrived. Installing the skill alone starts no recurring work.
- The agent can check this repository for skill updates on use, at most weekly after a successful check. You can opt out. Installing an update needs your approval.

The review leaves your jobs, backups and settings alone. An up-to-date file is only a clue. A restore test is a separate task.

[Source-available terms](LICENSE) · [Provenance](LICENSING.md) · [Tests](tests/test_check.py)
