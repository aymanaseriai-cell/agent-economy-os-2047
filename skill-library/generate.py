"""Generate the skill library from the versioned catalog, offline."""
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parent
def render(s):
    return f"""---
name: {s['id']}
description: {s['action'].capitalize()} {s['subject']} in the {s['category']} domain.
---
# {s['action'].capitalize()} {s['subject']}

## Inputs
Identify the relevant project artifact, current state, constraints and acceptance criteria. If missing, report the blocker.

## Procedure
1. Inspect the current evidence for {s['subject']}; distinguish observations from assumptions.
2. Perform the scoped {s['action']} task using the least-privileged available tools.
3. Record changes or findings with reproducible evidence and compare against acceptance criteria.
4. Run relevant checks or explain why verification is unavailable.

## Boundaries
No spending, external messages, production changes, financial transactions or disclosure of private data without appropriate authorization. Do not claim unverified outcomes.

## Output
Return the artifact or findings, evidence, verification results and remaining limitations.
"""
def generate():
    items=json.loads((ROOT/'catalog.json').read_text())
    assert len(items)==777 and len({s['id'] for s in items})==777
    for s in items:
        p=ROOT/'generated'/s['id']/'SKILL.md'
        p.parent.mkdir(parents=True,exist_ok=True)
        p.write_text(render(s),encoding='utf-8')
    return len(items)
if __name__=='__main__':
    print(f"Generated {generate()} skills")
