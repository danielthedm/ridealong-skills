# RideAlong skills

Open-source agent skills from [RideAlong](https://joinridealong.com) for figuring out what you're spending on AI and whether it's worth it. MIT licensed. Everything a skill does is in this repo, so read it before you install it.

## ai-plan-check

Should each person be on a seat (ChatGPT, Claude, Cursor, Copilot and so on) or pay per use through the API? Is anyone on the wrong plan, and is it worth switching? Give it your seat lists, admin usage exports and API invoices, rough is fine, and it comes back with what to do for each person, when you can make the change and what it saves per month.

It never uses prices from memory. You pull current prices from the vendor and it dates them.

Background and the reasoning behind the thresholds: [Should you pay for AI per seat or per token?](https://joinridealong.com/blog/seats-or-tokens/)

### Install

**Claude Code**

```
/plugin marketplace add danielthedm/ridealong-skills
/plugin install ai-plan-check@ridealong-skills
```

Or copy the skill folder in by hand:

```
git clone https://github.com/danielthedm/ridealong-skills
cp -R ridealong-skills/plugins/ai-plan-check/skills/ai-plan-check ~/.claude/skills/
```

**Claude app (claude.ai, desktop)**

Download `ai-plan-check.zip` from the [latest release](https://github.com/danielthedm/ridealong-skills/releases/latest) and upload it under Skills in Claude's settings. Code execution needs to be on.

Then ask Claude something like "are we on the right AI plans?"

### Run the script on its own

The calculator is plain Python with no dependencies:

```
cd plugins/ai-plan-check/skills/ai-plan-check
python3 scripts/plan_check.py templates/usage.csv --rates templates/rates.json
```

The example data in `templates/` is made up.

## Layout

```
.claude-plugin/marketplace.json      Claude Code marketplace
plugins/ai-plan-check/
  .claude-plugin/plugin.json
  skills/ai-plan-check/
    SKILL.md                         what Claude follows
    scripts/plan_check.py            the calculator
    references/method.md             formulas and thresholds
    templates/                       usage sheet and rates file
```
