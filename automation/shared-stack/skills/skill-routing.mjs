// Review-only router. This does not install or invoke upstream code.
const tasks = {
  "ab-testing": "Design a controlled experiment with a baseline and stopping rule",
  "ad-creative": "Draft unpaid creative concepts; do not buy ads",
  "ads": "Review hypothetical ad economics only; no campaigns",
  "ai-seo": "Review factual extractability and citation readiness",
  "analytics": "Define evidence-backed metric definitions",
  "aso": "Check applicability to an actual app listing",
  "attribution": "Reconcile tracked links with actual orders",
  "churn-prevention": "Analyze verified cancellations if available",
  "co-marketing": "Identify complementary partner criteria",
  "cold-email": "Review opt-in or personalized outreach drafts only",
  "community-marketing": "Identify relevant editorial community rules",
  "competitor-profiling": "Prepare dated comparison using public evidence",
  "competitors": "Compare actual alternatives without false superiority",
  "content-strategy": "Map existing pages to buyer intent",
  "conversion-tracking": "Specify consent-aware conversion events",
  "copy-editing": "Check factual copy and remove unsupported claims",
  "copywriting": "Draft a clear customer-facing value proposition",
  "cro": "Review conversion path with evidence",
  "customer-research": "Summarize consented customer feedback",
  "directory-submissions": "Verify directory requirements; no submissions",
  "emails": "Review existing message drafts; no sending",
  "events": "Assess relevant events and free eligibility",
  "free-tools": "Evaluate existing free tool usefulness",
  "image": "Prepare visual brief; no unapproved assets",
  "influencer-marketing": "Assess fit; no outreach or payments",
  "launch": "Define release prerequisites and gates",
  "lead-magnets": "Review existing free resources",
  "link-building": "Identify editorial opportunities; no artificial links",
  "marketing-council": "Compare marketing recommendations with evidence",
  "marketing-ideas": "Rank ideas by evidence and cost",
  "marketing-loops": "Design bounded recurring review without new schedules",
  "marketing-plan": "Prioritize existing channels and actions",
  "marketing-psychology": "Review truthful persuasive copy",
  "offers": "Evaluate existing offer and authorization limits",
  "onboarding": "Review permitted synthetic trial steps",
  "paywalls": "Review existing pricing access without changes",
  "popups": "Review user experience; no deployment",
  "pricing": "Model existing offers and cost assumptions",
  "product-marketing": "Summarize verified positioning",
  "programmatic-seo": "Reject duplicate or thin pages; assess genuine demand",
  "prospecting": "Qualify existing leads without contacting them",
  "public-relations": "Draft factual editorial pitch",
  "referrals": "Evaluate consent-based referral concept",
  "reverse-engineer-marketing": "Analyze public competitor messaging",
  "revops": "Reconcile pipeline stages with evidence",
  "sales-enablement": "Prepare truthful sales collateral",
  "schema": "Check static markup and record rendering limits",
  "seo-audit": "Review indexation and ranking evidence",
  "signup": "Evaluate signup only in authorized sandbox",
  "site-architecture": "Review existing internal navigation",
  "sms": "Review opt-in messaging policy; no sends",
  "social": "Draft original posts; no publishing",
  "video": "Draft educational script; no publishing",
  "academy-guide": "Check source applicability and licensing",
  "brand-guidelines": "Review consistency with project-owned brand",
  "canvas-design": "Prepare a design specification",
  "claude-api": "Review integration prerequisites; no API calls",
  "discernment-nudge": "Evaluate decision quality and uncertainty",
  "doc-coauthoring": "Prepare reviewable document outline",
  "docx": "Prepare local editable document when requested",
  "frontend-design": "Review existing interface design",
  "internal-comms": "Prepare internal handoff",
  "mcp-builder": "Review mock integration contracts",
  "pdf": "Review authorized PDF workflow",
  "pptx": "Review existing presentation structure",
  "skill-creator": "Draft isolated skill specification",
  "webapp-testing": "Define authorized synthetic browser tests",
  "xlsx": "Review workbook formulas and data provenance",
  "supabase": "Review schema and RLS in approved environment",
  "supabase-postgres-best-practices": "Review query and locking practices",
  "brainstorming": "Generate bounded alternatives",
  "writing-plans": "Produce acceptance criteria",
  "executing-plans": "Run approved local plan only",
  "dispatching-parallel-agents": "Route work without granting additional authority",
  "requesting-code-review": "Prepare review checklist",
  "receiving-code-review": "Evaluate reviewer feedback",
  "using-git-worktrees": "Plan isolated working tree",
  "finishing-a-development-branch": "Check review requirements; no merge",
  "subagent-driven-development": "Define scoped delegation",
  "test-driven-development": "Design failing and passing regression tests",
  "systematic-debugging": "Trace reproducible failure",
  "verification-before-completion": "Require fresh evidence for completion",
  "writing-skills": "Design reviewable skill instructions",
  "audit-context-building": "Map code context and assumptions",
  "agentic-actions-auditor": "Review workflow trust boundaries",
  "differential-review": "Review changed code and regression risk",
  "sharp-edges": "Identify risky interfaces and defaults",
  "supply-chain-risk-auditor": "Review dependency origin and license",
  "property-based-testing": "Design local invariant tests",
  "mutation-testing": "Plan mutation test in sandbox",
  "post-patch-validation": "Check regression evidence",
  "spec-to-code-compliance": "Compare implementation to specification",
  "regression-hunt": "Review reproducible regressions",
  "patching-bugs": "Prepare bounded local fix",
  "modern-python": "Review Python maintainability",
  "open-sourcing": "Review public release hygiene without publishing",
  "goal-prompt": "Define verifiable objective",
  "review-walkthrough": "Summarize reviewed diff",
  "cvss-scoring": "Score only substantiated vulnerabilities",
  "dimensional-analysis": "Check units and financial formula consistency"
};
const expected = {
  "ab-testing": {
    "id": "coreyhaines31/marketingskills/ab-testing",
    "repository": "coreyhaines31/marketingskills",
    "path": "skills/ab-testing/SKILL.md",
    "category": "marketing"
  },
  "ad-creative": {
    "id": "coreyhaines31/marketingskills/ad-creative",
    "repository": "coreyhaines31/marketingskills",
    "path": "skills/ad-creative/SKILL.md",
    "category": "marketing"
  },
  "ads": {
    "id": "coreyhaines31/marketingskills/ads",
    "repository": "coreyhaines31/marketingskills",
    "path": "skills/ads/SKILL.md",
    "category": "marketing"
  },
  "ai-seo": {
    "id": "coreyhaines31/marketingskills/ai-seo",
    "repository": "coreyhaines31/marketingskills",
    "path": "skills/ai-seo/SKILL.md",
    "category": "marketing"
  },
  "analytics": {
    "id": "coreyhaines31/marketingskills/analytics",
    "repository": "coreyhaines31/marketingskills",
    "path": "skills/analytics/SKILL.md",
    "category": "marketing"
  },
  "aso": {
    "id": "coreyhaines31/marketingskills/aso",
    "repository": "coreyhaines31/marketingskills",
    "path": "skills/aso/SKILL.md",
    "category": "marketing"
  },
  "attribution": {
    "id": "coreyhaines31/marketingskills/attribution",
    "repository": "coreyhaines31/marketingskills",
    "path": "skills/attribution/SKILL.md",
    "category": "marketing"
  },
  "churn-prevention": {
    "id": "coreyhaines31/marketingskills/churn-prevention",
    "repository": "coreyhaines31/marketingskills",
    "path": "skills/churn-prevention/SKILL.md",
    "category": "marketing"
  },
  "co-marketing": {
    "id": "coreyhaines31/marketingskills/co-marketing",
    "repository": "coreyhaines31/marketingskills",
    "path": "skills/co-marketing/SKILL.md",
    "category": "marketing"
  },
  "cold-email": {
    "id": "coreyhaines31/marketingskills/cold-email",
    "repository": "coreyhaines31/marketingskills",
    "path": "skills/cold-email/SKILL.md",
    "category": "marketing"
  },
  "community-marketing": {
    "id": "coreyhaines31/marketingskills/community-marketing",
    "repository": "coreyhaines31/marketingskills",
    "path": "skills/community-marketing/SKILL.md",
    "category": "marketing"
  },
  "competitor-profiling": {
    "id": "coreyhaines31/marketingskills/competitor-profiling",
    "repository": "coreyhaines31/marketingskills",
    "path": "skills/competitor-profiling/SKILL.md",
    "category": "marketing"
  },
  "competitors": {
    "id": "coreyhaines31/marketingskills/competitors",
    "repository": "coreyhaines31/marketingskills",
    "path": "skills/competitors/SKILL.md",
    "category": "marketing"
  },
  "content-strategy": {
    "id": "coreyhaines31/marketingskills/content-strategy",
    "repository": "coreyhaines31/marketingskills",
    "path": "skills/content-strategy/SKILL.md",
    "category": "marketing"
  },
  "conversion-tracking": {
    "id": "coreyhaines31/marketingskills/conversion-tracking",
    "repository": "coreyhaines31/marketingskills",
    "path": "skills/conversion-tracking/SKILL.md",
    "category": "marketing"
  },
  "copy-editing": {
    "id": "coreyhaines31/marketingskills/copy-editing",
    "repository": "coreyhaines31/marketingskills",
    "path": "skills/copy-editing/SKILL.md",
    "category": "marketing"
  },
  "copywriting": {
    "id": "coreyhaines31/marketingskills/copywriting",
    "repository": "coreyhaines31/marketingskills",
    "path": "skills/copywriting/SKILL.md",
    "category": "marketing"
  },
  "cro": {
    "id": "coreyhaines31/marketingskills/cro",
    "repository": "coreyhaines31/marketingskills",
    "path": "skills/cro/SKILL.md",
    "category": "marketing"
  },
  "customer-research": {
    "id": "coreyhaines31/marketingskills/customer-research",
    "repository": "coreyhaines31/marketingskills",
    "path": "skills/customer-research/SKILL.md",
    "category": "marketing"
  },
  "directory-submissions": {
    "id": "coreyhaines31/marketingskills/directory-submissions",
    "repository": "coreyhaines31/marketingskills",
    "path": "skills/directory-submissions/SKILL.md",
    "category": "marketing"
  },
  "emails": {
    "id": "coreyhaines31/marketingskills/emails",
    "repository": "coreyhaines31/marketingskills",
    "path": "skills/emails/SKILL.md",
    "category": "marketing"
  },
  "events": {
    "id": "coreyhaines31/marketingskills/events",
    "repository": "coreyhaines31/marketingskills",
    "path": "skills/events/SKILL.md",
    "category": "marketing"
  },
  "free-tools": {
    "id": "coreyhaines31/marketingskills/free-tools",
    "repository": "coreyhaines31/marketingskills",
    "path": "skills/free-tools/SKILL.md",
    "category": "marketing"
  },
  "image": {
    "id": "coreyhaines31/marketingskills/image",
    "repository": "coreyhaines31/marketingskills",
    "path": "skills/image/SKILL.md",
    "category": "marketing"
  },
  "influencer-marketing": {
    "id": "coreyhaines31/marketingskills/influencer-marketing",
    "repository": "coreyhaines31/marketingskills",
    "path": "skills/influencer-marketing/SKILL.md",
    "category": "marketing"
  },
  "launch": {
    "id": "coreyhaines31/marketingskills/launch",
    "repository": "coreyhaines31/marketingskills",
    "path": "skills/launch/SKILL.md",
    "category": "marketing"
  },
  "lead-magnets": {
    "id": "coreyhaines31/marketingskills/lead-magnets",
    "repository": "coreyhaines31/marketingskills",
    "path": "skills/lead-magnets/SKILL.md",
    "category": "marketing"
  },
  "link-building": {
    "id": "coreyhaines31/marketingskills/link-building",
    "repository": "coreyhaines31/marketingskills",
    "path": "skills/link-building/SKILL.md",
    "category": "marketing"
  },
  "marketing-council": {
    "id": "coreyhaines31/marketingskills/marketing-council",
    "repository": "coreyhaines31/marketingskills",
    "path": "skills/marketing-council/SKILL.md",
    "category": "marketing"
  },
  "marketing-ideas": {
    "id": "coreyhaines31/marketingskills/marketing-ideas",
    "repository": "coreyhaines31/marketingskills",
    "path": "skills/marketing-ideas/SKILL.md",
    "category": "marketing"
  },
  "marketing-loops": {
    "id": "coreyhaines31/marketingskills/marketing-loops",
    "repository": "coreyhaines31/marketingskills",
    "path": "skills/marketing-loops/SKILL.md",
    "category": "marketing"
  },
  "marketing-plan": {
    "id": "coreyhaines31/marketingskills/marketing-plan",
    "repository": "coreyhaines31/marketingskills",
    "path": "skills/marketing-plan/SKILL.md",
    "category": "marketing"
  },
  "marketing-psychology": {
    "id": "coreyhaines31/marketingskills/marketing-psychology",
    "repository": "coreyhaines31/marketingskills",
    "path": "skills/marketing-psychology/SKILL.md",
    "category": "marketing"
  },
  "offers": {
    "id": "coreyhaines31/marketingskills/offers",
    "repository": "coreyhaines31/marketingskills",
    "path": "skills/offers/SKILL.md",
    "category": "marketing"
  },
  "onboarding": {
    "id": "coreyhaines31/marketingskills/onboarding",
    "repository": "coreyhaines31/marketingskills",
    "path": "skills/onboarding/SKILL.md",
    "category": "marketing"
  },
  "paywalls": {
    "id": "coreyhaines31/marketingskills/paywalls",
    "repository": "coreyhaines31/marketingskills",
    "path": "skills/paywalls/SKILL.md",
    "category": "marketing"
  },
  "popups": {
    "id": "coreyhaines31/marketingskills/popups",
    "repository": "coreyhaines31/marketingskills",
    "path": "skills/popups/SKILL.md",
    "category": "marketing"
  },
  "pricing": {
    "id": "coreyhaines31/marketingskills/pricing",
    "repository": "coreyhaines31/marketingskills",
    "path": "skills/pricing/SKILL.md",
    "category": "marketing"
  },
  "product-marketing": {
    "id": "coreyhaines31/marketingskills/product-marketing",
    "repository": "coreyhaines31/marketingskills",
    "path": "skills/product-marketing/SKILL.md",
    "category": "marketing"
  },
  "programmatic-seo": {
    "id": "coreyhaines31/marketingskills/programmatic-seo",
    "repository": "coreyhaines31/marketingskills",
    "path": "skills/programmatic-seo/SKILL.md",
    "category": "marketing"
  },
  "prospecting": {
    "id": "coreyhaines31/marketingskills/prospecting",
    "repository": "coreyhaines31/marketingskills",
    "path": "skills/prospecting/SKILL.md",
    "category": "marketing"
  },
  "public-relations": {
    "id": "coreyhaines31/marketingskills/public-relations",
    "repository": "coreyhaines31/marketingskills",
    "path": "skills/public-relations/SKILL.md",
    "category": "marketing"
  },
  "referrals": {
    "id": "coreyhaines31/marketingskills/referrals",
    "repository": "coreyhaines31/marketingskills",
    "path": "skills/referrals/SKILL.md",
    "category": "marketing"
  },
  "reverse-engineer-marketing": {
    "id": "coreyhaines31/marketingskills/reverse-engineer-marketing",
    "repository": "coreyhaines31/marketingskills",
    "path": "skills/reverse-engineer-marketing/SKILL.md",
    "category": "marketing"
  },
  "revops": {
    "id": "coreyhaines31/marketingskills/revops",
    "repository": "coreyhaines31/marketingskills",
    "path": "skills/revops/SKILL.md",
    "category": "marketing"
  },
  "sales-enablement": {
    "id": "coreyhaines31/marketingskills/sales-enablement",
    "repository": "coreyhaines31/marketingskills",
    "path": "skills/sales-enablement/SKILL.md",
    "category": "marketing"
  },
  "schema": {
    "id": "coreyhaines31/marketingskills/schema",
    "repository": "coreyhaines31/marketingskills",
    "path": "skills/schema/SKILL.md",
    "category": "marketing"
  },
  "seo-audit": {
    "id": "coreyhaines31/marketingskills/seo-audit",
    "repository": "coreyhaines31/marketingskills",
    "path": "skills/seo-audit/SKILL.md",
    "category": "marketing"
  },
  "signup": {
    "id": "coreyhaines31/marketingskills/signup",
    "repository": "coreyhaines31/marketingskills",
    "path": "skills/signup/SKILL.md",
    "category": "marketing"
  },
  "site-architecture": {
    "id": "coreyhaines31/marketingskills/site-architecture",
    "repository": "coreyhaines31/marketingskills",
    "path": "skills/site-architecture/SKILL.md",
    "category": "marketing"
  },
  "sms": {
    "id": "coreyhaines31/marketingskills/sms",
    "repository": "coreyhaines31/marketingskills",
    "path": "skills/sms/SKILL.md",
    "category": "marketing"
  },
  "social": {
    "id": "coreyhaines31/marketingskills/social",
    "repository": "coreyhaines31/marketingskills",
    "path": "skills/social/SKILL.md",
    "category": "marketing"
  },
  "video": {
    "id": "coreyhaines31/marketingskills/video",
    "repository": "coreyhaines31/marketingskills",
    "path": "skills/video/SKILL.md",
    "category": "marketing"
  },
  "academy-guide": {
    "id": "anthropics/skills/academy-guide",
    "repository": "anthropics/skills",
    "path": "skills/academy-guide/SKILL.md",
    "category": "documents-design-integration"
  },
  "brand-guidelines": {
    "id": "anthropics/skills/brand-guidelines",
    "repository": "anthropics/skills",
    "path": "skills/brand-guidelines/SKILL.md",
    "category": "documents-design-integration"
  },
  "canvas-design": {
    "id": "anthropics/skills/canvas-design",
    "repository": "anthropics/skills",
    "path": "skills/canvas-design/SKILL.md",
    "category": "documents-design-integration"
  },
  "claude-api": {
    "id": "anthropics/skills/claude-api",
    "repository": "anthropics/skills",
    "path": "skills/claude-api/SKILL.md",
    "category": "documents-design-integration"
  },
  "discernment-nudge": {
    "id": "anthropics/skills/discernment-nudge",
    "repository": "anthropics/skills",
    "path": "skills/discernment-nudge/SKILL.md",
    "category": "documents-design-integration"
  },
  "doc-coauthoring": {
    "id": "anthropics/skills/doc-coauthoring",
    "repository": "anthropics/skills",
    "path": "skills/doc-coauthoring/SKILL.md",
    "category": "documents-design-integration"
  },
  "docx": {
    "id": "anthropics/skills/docx",
    "repository": "anthropics/skills",
    "path": "skills/docx/SKILL.md",
    "category": "documents-design-integration"
  },
  "frontend-design": {
    "id": "anthropics/skills/frontend-design",
    "repository": "anthropics/skills",
    "path": "skills/frontend-design/SKILL.md",
    "category": "documents-design-integration"
  },
  "internal-comms": {
    "id": "anthropics/skills/internal-comms",
    "repository": "anthropics/skills",
    "path": "skills/internal-comms/SKILL.md",
    "category": "documents-design-integration"
  },
  "mcp-builder": {
    "id": "anthropics/skills/mcp-builder",
    "repository": "anthropics/skills",
    "path": "skills/mcp-builder/SKILL.md",
    "category": "documents-design-integration"
  },
  "pdf": {
    "id": "anthropics/skills/pdf",
    "repository": "anthropics/skills",
    "path": "skills/pdf/SKILL.md",
    "category": "documents-design-integration"
  },
  "pptx": {
    "id": "anthropics/skills/pptx",
    "repository": "anthropics/skills",
    "path": "skills/pptx/SKILL.md",
    "category": "documents-design-integration"
  },
  "skill-creator": {
    "id": "anthropics/skills/skill-creator",
    "repository": "anthropics/skills",
    "path": "skills/skill-creator/SKILL.md",
    "category": "documents-design-integration"
  },
  "webapp-testing": {
    "id": "anthropics/skills/webapp-testing",
    "repository": "anthropics/skills",
    "path": "skills/webapp-testing/SKILL.md",
    "category": "documents-design-integration"
  },
  "xlsx": {
    "id": "anthropics/skills/xlsx",
    "repository": "anthropics/skills",
    "path": "skills/xlsx/SKILL.md",
    "category": "documents-design-integration"
  },
  "supabase": {
    "id": "supabase/agent-skills/supabase",
    "repository": "supabase/agent-skills",
    "path": "skills/supabase/SKILL.md",
    "category": "database"
  },
  "supabase-postgres-best-practices": {
    "id": "supabase/agent-skills/supabase-postgres-best-practices",
    "repository": "supabase/agent-skills",
    "path": "skills/supabase-postgres-best-practices/SKILL.md",
    "category": "database"
  },
  "brainstorming": {
    "id": "obra/superpowers/brainstorming",
    "repository": "obra/superpowers",
    "path": "skills/brainstorming/SKILL.md",
    "category": "engineering-coordination"
  },
  "writing-plans": {
    "id": "obra/superpowers/writing-plans",
    "repository": "obra/superpowers",
    "path": "skills/writing-plans/SKILL.md",
    "category": "engineering-coordination"
  },
  "executing-plans": {
    "id": "obra/superpowers/executing-plans",
    "repository": "obra/superpowers",
    "path": "skills/executing-plans/SKILL.md",
    "category": "engineering-coordination"
  },
  "dispatching-parallel-agents": {
    "id": "obra/superpowers/dispatching-parallel-agents",
    "repository": "obra/superpowers",
    "path": "skills/dispatching-parallel-agents/SKILL.md",
    "category": "engineering-coordination"
  },
  "requesting-code-review": {
    "id": "obra/superpowers/requesting-code-review",
    "repository": "obra/superpowers",
    "path": "skills/requesting-code-review/SKILL.md",
    "category": "engineering-coordination"
  },
  "receiving-code-review": {
    "id": "obra/superpowers/receiving-code-review",
    "repository": "obra/superpowers",
    "path": "skills/receiving-code-review/SKILL.md",
    "category": "engineering-coordination"
  },
  "using-git-worktrees": {
    "id": "obra/superpowers/using-git-worktrees",
    "repository": "obra/superpowers",
    "path": "skills/using-git-worktrees/SKILL.md",
    "category": "engineering-coordination"
  },
  "finishing-a-development-branch": {
    "id": "obra/superpowers/finishing-a-development-branch",
    "repository": "obra/superpowers",
    "path": "skills/finishing-a-development-branch/SKILL.md",
    "category": "engineering-coordination"
  },
  "subagent-driven-development": {
    "id": "obra/superpowers/subagent-driven-development",
    "repository": "obra/superpowers",
    "path": "skills/subagent-driven-development/SKILL.md",
    "category": "engineering-coordination"
  },
  "test-driven-development": {
    "id": "obra/superpowers/test-driven-development",
    "repository": "obra/superpowers",
    "path": "skills/test-driven-development/SKILL.md",
    "category": "engineering-coordination"
  },
  "systematic-debugging": {
    "id": "obra/superpowers/systematic-debugging",
    "repository": "obra/superpowers",
    "path": "skills/systematic-debugging/SKILL.md",
    "category": "engineering-coordination"
  },
  "verification-before-completion": {
    "id": "obra/superpowers/verification-before-completion",
    "repository": "obra/superpowers",
    "path": "skills/verification-before-completion/SKILL.md",
    "category": "engineering-coordination"
  },
  "writing-skills": {
    "id": "obra/superpowers/writing-skills",
    "repository": "obra/superpowers",
    "path": "skills/writing-skills/SKILL.md",
    "category": "engineering-coordination"
  },
  "audit-context-building": {
    "id": "trailofbits/skills/audit-context-building",
    "repository": "trailofbits/skills",
    "path": "plugins/audit-context-building/skills/audit-context-building/SKILL.md",
    "category": "security-verification"
  },
  "agentic-actions-auditor": {
    "id": "trailofbits/skills/agentic-actions-auditor",
    "repository": "trailofbits/skills",
    "path": "plugins/agentic-actions-auditor/skills/agentic-actions-auditor/SKILL.md",
    "category": "security-verification"
  },
  "differential-review": {
    "id": "trailofbits/skills/differential-review",
    "repository": "trailofbits/skills",
    "path": "plugins/differential-review/skills/differential-review/SKILL.md",
    "category": "security-verification"
  },
  "sharp-edges": {
    "id": "trailofbits/skills/sharp-edges",
    "repository": "trailofbits/skills",
    "path": "plugins/sharp-edges/skills/sharp-edges/SKILL.md",
    "category": "security-verification"
  },
  "supply-chain-risk-auditor": {
    "id": "trailofbits/skills/supply-chain-risk-auditor",
    "repository": "trailofbits/skills",
    "path": "plugins/supply-chain-risk-auditor/skills/supply-chain-risk-auditor/SKILL.md",
    "category": "security-verification"
  },
  "property-based-testing": {
    "id": "trailofbits/skills/property-based-testing",
    "repository": "trailofbits/skills",
    "path": "plugins/property-based-testing/skills/property-based-testing/SKILL.md",
    "category": "security-verification"
  },
  "mutation-testing": {
    "id": "trailofbits/skills/mutation-testing",
    "repository": "trailofbits/skills",
    "path": "plugins/mutation-testing/skills/mutation-testing/SKILL.md",
    "category": "security-verification"
  },
  "post-patch-validation": {
    "id": "trailofbits/skills/post-patch-validation",
    "repository": "trailofbits/skills",
    "path": "plugins/post-patch-validation/skills/post-patch-validation/SKILL.md",
    "category": "security-verification"
  },
  "spec-to-code-compliance": {
    "id": "trailofbits/skills/spec-to-code-compliance",
    "repository": "trailofbits/skills",
    "path": "plugins/spec-to-code-compliance/skills/spec-to-code-compliance/SKILL.md",
    "category": "security-verification"
  },
  "regression-hunt": {
    "id": "trailofbits/skills/regression-hunt",
    "repository": "trailofbits/skills",
    "path": "plugins/regression-hunt/skills/regression-hunt/SKILL.md",
    "category": "security-verification"
  },
  "patching-bugs": {
    "id": "trailofbits/skills/patching-bugs",
    "repository": "trailofbits/skills",
    "path": "plugins/patching-bugs/skills/patching-bugs/SKILL.md",
    "category": "security-verification"
  },
  "modern-python": {
    "id": "trailofbits/skills/modern-python",
    "repository": "trailofbits/skills",
    "path": "plugins/modern-python/skills/modern-python/SKILL.md",
    "category": "security-verification"
  },
  "open-sourcing": {
    "id": "trailofbits/skills/open-sourcing",
    "repository": "trailofbits/skills",
    "path": "plugins/open-sourcing/skills/open-sourcing/SKILL.md",
    "category": "security-verification"
  },
  "goal-prompt": {
    "id": "trailofbits/skills/goal-prompt",
    "repository": "trailofbits/skills",
    "path": "plugins/goal-prompt/skills/goal-prompt/SKILL.md",
    "category": "security-verification"
  },
  "review-walkthrough": {
    "id": "trailofbits/skills/review-walkthrough",
    "repository": "trailofbits/skills",
    "path": "plugins/review-walkthrough/skills/review-walkthrough/SKILL.md",
    "category": "security-verification"
  },
  "cvss-scoring": {
    "id": "trailofbits/skills/cvss-scoring",
    "repository": "trailofbits/skills",
    "path": "plugins/cvss-scoring/skills/cvss-scoring/SKILL.md",
    "category": "security-verification"
  },
  "dimensional-analysis": {
    "id": "trailofbits/skills/dimensional-analysis",
    "repository": "trailofbits/skills",
    "path": "plugins/dimensional-analysis/skills/dimensional-analysis/SKILL.md",
    "category": "security-verification"
  }
};
function route(catalog,tasks){
 if(!catalog||catalog.schema!=="aseri-skills-engine/1"||catalog.status!=="catalog_only_not_installed")throw Error("invalid catalog schema/status");
 const businesses=["AEONOMY","Aseri Systems"];
 if(!Array.isArray(catalog.businesses)||catalog.businesses.length!==2||!businesses.every((b,i)=>catalog.businesses[i]===b))throw Error("invalid business scope");
 if(!catalog.constraints||["spend","production_writes","automatic_install","external_outreach"].some(k=>catalog.constraints[k]!==false)||catalog.constraints.unknown_cost!=="stop")throw Error("unsafe constraints");
 if(!Array.isArray(catalog.skills)||catalog.skills.length!==100||new Set(catalog.skills.map(s=>s?.id)).size!==100||new Set(catalog.skills.map(s=>s?.name)).size!==100)throw Error("invalid catalog");
 return catalog.skills.map(s=>{
  if(!s||!Object.hasOwn(expected,s.name)||!Object.hasOwn(tasks,s.name)||typeof tasks[s.name]!=="string"||!tasks[s.name].trim())throw Error("unknown skill or task");
  const e=expected[s.name];
  if(["id","repository","path","category"].some(k=>s[k]!==e[k]))throw Error("identity mismatch");
  if(s.enabled!==false||s.revision!==null||s.status!=="candidate"||!["first-review","later-review"].includes(s.priority))throw Error("unexpected activation state");
  return {id:s.id,projects:[...businesses],task:tasks[s.name],priority:s.priority,mode:"review_only",status:"routed_not_executed",externalExecution:false,spend:false,productionWrite:false,requires:["immutable_source_pin","license_and_dependency_review","isolated_test","approved_runtime"]};
 });
}
export {route,tasks};
