# INSTALL — تركيب الحزمة

## Claude Code

```bash
# personal (all projects)
mkdir -p ~/.claude/skills && cp -r skills-and-tools/store-copy-ar ~/.claude/skills/ar-store-copy

# or per project
mkdir -p .claude/skills && cp -r skills-and-tools/store-copy-ar .claude/skills/ar-store-copy
```

Keep the folder name `ar-store-copy` so it matches `name:` in `SKILL.md`. Start a new session, then
ask for a product page without naming the skill. If it does not trigger, the `description` line is
the problem, not the body.

## claude.ai

1. Zip the folder: `cd .. && cp -r store-copy-ar ar-store-copy && zip -r ar-store-copy.zip ar-store-copy`
2. Settings → Features → Skills → upload the zip.
3. Needs a plan with code execution (Pro, Max, Team, Enterprise). Skills are per user, not shared
   across an organization.

## Claude API

Upload through the Skills API and reference the `skill_id` in the `container` parameter. **Read
this before you promise anything to a buyer:** the API runs the skill in a sandbox with no network
access and no runtime package installation. This pack is pure text plus one stdlib Python script,
so it works there. A pack that fetches a page or installs a package does not.

## What is different on each surface

| Surface | Where the skill lives | What breaks |
| --- | --- | --- |
| Claude Code | a folder on the filesystem | nothing; full filesystem and network |
| claude.ai | uploaded zip | scripts run only with code execution on |
| API | uploaded by `skill_id` | no network, no package install |

## Frontmatter rule (this is why the pack ships minimal)

`SKILL.md` uses only `name` and `description`. Fields such as `license`, `compatibility`,
`allowed-tools` and `metadata` are accepted by Claude Code but **cause a hard error on claude.ai and
the Skills API**. If you add them, test the upload on the surface your buyer uses first.

## Store profile

`references/store-profile.md` is a template. Copy it to `store-profile.md` at the pack root and fill
it in. The skill reads that file first. If your tool cannot read files, paste the filled profile at
the start of the conversation.

## Script

`scripts/build_product_page.py` needs Python 3.8+ and nothing else.

```bash
python3 scripts/build_product_page.py examples/perfume-product.json
```

Exit code 1 means: do not publish. Fix the listed errors and run again. Exit code 2 means the JSON
file itself is wrong (missing, not JSON, wrong field types) and the script says which field.

## Tests

The pack checks itself. From the pack root:

```bash
python3 tests/test_pack.py
```

Standard library only, no network. `N/N cases passed` and exit 0 means the claim bands, the offer
rules, the CSV export, the examples and the damaged-input handling still behave as documented. Run it
after any edit to a script.
