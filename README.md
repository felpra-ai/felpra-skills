# FELPRA Trading Intelligence — agent skill and MCP connector

FELPRA gives AI agents market context for crypto, Korean stocks, US stocks and eight macro
categories: regime, position map readings and a prediction ledger anyone can check. It gives context, not
conclusions: no absolute prices, no buy or sell advice, no order placement. FELPRA is a public beta
service run by an individual.

This repository holds:

- the **`felpra` plugin** in [`plugins/felpra/`](plugins/felpra/): the
  `felpra-trading-intelligence` skill, written in the open
  [Agent Skills](https://agentskills.io/specification) format, and an entry for the read-only
  **FELPRA MCP connector** at `https://api.felpra.ai/mcp`;
- maintainer scripts in `tools/` and directory submission materials in `docs/`.

**What it does, what data is sent and troubleshooting are in the
[plugin README](plugins/felpra/README.md).** Installing it is below.

## Install

Guides for each AI client, in Korean and English: <https://felpra.ai/guide/>.

### Claude Code

In Claude Code 2.1.292 or later, type this line in the prompt box:

```text
/plugin install felpra --marketplace felpra-ai/felpra-skills
```

Or from a terminal:

```bash
claude plugin marketplace add felpra-ai/felpra-skills
claude plugin install felpra@felpra
```

The connector and the skill are added together.

### Claude (web, desktop, mobile)

As a plugin: in **Customize > Plugins**, choose **Add > Add marketplace**, enter
`https://github.com/felpra-ai/felpra-skills` and pick **felpra** from that marketplace.

Or the two parts separately:

1. **Connect the connector.** In **Customize > Connectors**, click **+ Add** → **Add custom
   connector**. Enter a name (for example `FELPRA`) and the URL `https://api.felpra.ai/mcp`. The free
   tier needs no sign-in.
2. **Add the skill.** Get the skill ZIP file from <https://felpra.ai/skill>. In
   **Customize > Skills**, click **+** → **Create skill** → **Upload a skill**, and choose that file.
3. **Turn the skill on** and ask "오늘 장 어때?" ("How's the market today?").

Menu names change with product updates. For the current steps, and for which plans and settings
(such as code execution) skills need, see Anthropic's help:
[Use skills in Claude](https://support.claude.com/en/articles/12512180-use-skills-in-claude) ·
[Custom connectors using remote MCP](https://support.claude.com/en/articles/11175166-get-started-with-custom-connectors-using-remote-mcp).

### Any other agent that supports skills

1. **Connect the server.** Add `https://api.felpra.ai/mcp` to your agent as a remote MCP server
   (Streamable HTTP). The free tier needs no key. If your agent only starts local MCP commands,
   bridge the URL with the configuration in the Connect section of <https://felpra.ai/#connect>.
2. **Add the skill.** Copy the
   [`felpra-trading-intelligence`](plugins/felpra/skills/felpra-trading-intelligence/) folder (the one
   that holds `SKILL.md`) to the place your agent loads skills from. The same folder is offered as a
   ZIP file at <https://felpra.ai/skill>.

Where your agent keeps skills is in its own documentation.

Privacy policy: <https://felpra.ai/privacy> · Terms: <https://felpra.ai/terms> ·
Contact: contact@felpra.ai

## Repository layout

```text
.claude-plugin/marketplace.json   marketplace catalog (this repository is its own marketplace)
plugins/felpra/                   the plugin: manifest, listing icon, connector entry and skill
    skills/felpra-trading-intelligence/
        SKILL.md, references/     the skill
        evals/                    test cases for `claude plugin eval` (left out of the ZIP)
docs/                             directory submission materials
tools/                            build, drift-check and site scripts (see below)
```

The plugin is in its own folder so that the folder submitted to Anthropic's directory holds only
what the plugin needs. The scripts in `tools/` are for maintainers, and the plugin never runs them.

## For maintainers

Build the skill ZIP that people get from felpra.ai/skill for claude.ai or another agent (Python 3.8
or later, standard library only):

```bash
sh tools/build_zip.sh
```

It writes `dist/felpra-trading-intelligence-<version>.zip`, `dist/felpra-trading-intelligence.zip`
and `dist/SHA256SUMS`, and fails if the ZIP layout is wrong or if the version in `plugin.json`
differs from `metadata.version` in `SKILL.md`. The build is reproducible: the same commit gives the
same SHA-256 on any machine, whatever its Git line-ending settings.

Check the skill against the live server before releasing the skill or deploying the MCP server:

```bash
python3 tools/check_drift.py
```

It calls `tools/list` on `https://api.felpra.ai/mcp` (`initialize` and `tools/list` are protocol
calls and do not count against the daily quota) and makes two comparisons:

- against `tools/tools_list_baseline.json`, the tools/list snapshot this version of the skill was
  written against: tool names, parameter names and types, required parameters, enum values and the
  read-only annotations must match exactly;
- against `plugins/felpra/skills/felpra-trading-intelligence/references/tools-catalog.md`: every tool
  needs a section, and its required parameters and enum values must be written there.

It exits 0 when both match, 1 with a list of differences, and 2 if it could not run. It never edits
the skill, and it does not compare description text. In a server deployment pipeline, run it
against the new build before it goes live, with `--url https://staging.example/mcp` or with a saved
reply via `--tools-json tools-list.json`. After the skill has been updated for a server change,
`--update-baseline` rewrites the snapshot (and nothing else).

Release steps:

1. Change the skill, then raise `version` in `plugins/felpra/.claude-plugin/plugin.json` and
   `metadata.version` in `SKILL.md` together. Without a version bump, `claude plugin update` reports
   the plugin as current and users keep the old copy.
2. Run `claude plugin validate --strict plugins/felpra`, `claude plugin validate --strict .` (the
   marketplace catalog), `sh tools/build_zip.sh` and `python3 tools/check_drift.py`. Keep commands and
   setup steps out of `plugins/felpra/`: the directory's automatic check refuses them (the word list is
   in [docs/directory-submission.md](docs/directory-submission.md), "After submitting").
3. Push, tag the release with `claude plugin tag --push plugins/felpra`, then publish on
   felpra.ai/skill: `python3 tools/stage_site.py /path/to/site` (a checkout of the felpra.ai site)
   copies the ZIPs into its `skill/` folder (earlier pinned ZIPs stay), rewrites `SHA256SUMS`, writes
   the source of `/skill/SKILL.md` and updates the version, date, SHA-256 and tag shown on
   `skill/index.html`. Review the site's diff, then commit and push the site.
4. Never rename the plugin (`felpra`) or move it out of `plugins/felpra/`: the directory listing
   reads that path.

## License

MIT — see [LICENSE](LICENSE).
