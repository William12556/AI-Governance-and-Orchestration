Created: 2026 December 26

```yaml
change_info:
  id: "change-69f29917"
  title: "Quarantine folder ai/deprecated/ replaces ai-local/; release candidates in release.sh"
  date: "2026-12-26"
  status: "verified"
  priority: "high"
  iteration: 1
  coupled_docs:
    issue_ref: "issue-69f29917"
    issue_iteration: 1
    prompt_ref: "prompt-69f29917"

source:
  type: "issue"
  reference: "issue-69f29917"
  description: "Operator decisions of 2026-11-27, 2026-11-30 and 2026-12-26."

scope:
  summary: >
    Propagation keeps its quarantine in ai/deprecated/, which git ignores by
    a rule of its own. An existing ai-local/ moves there with the next
    propagation, shown in the preview. The scripts write nothing outside ai/.
    release.sh accepts release candidates.
  affected_components:
    - { name: "propagation", file_path: "bin/propagate.sh", change_type: "modify" }
    - { name: "layout migration", file_path: "bin/migrate-layout.sh", change_type: "modify" }
    - { name: "term migration", file_path: "bin/migrate-terms.py", change_type: "modify" }
    - { name: "release", file_path: "bin/release.sh", change_type: "modify" }
    - { name: "governance", file_path: "ai/governance/software-engineering/{governance.md,manifest.yaml}", change_type: "modify" }
    - { name: "guides", file_path: "docs/{guide-install,guide-getting-started}.md", change_type: "modify" }
  affected_designs:
    - { design_ref: "governance", sections: ["P10.2", "P10.6"] }
  out_of_scope:
    - "A project that ignores the whole of ai/ in git: approvals are commits of files in ai/, so this needs its own discussion (dev/task.md)"
    - "Edits of a project's own .gitignore"
    - "Deleting or merging quarantined files; the operator deletes them after review"
    - "bin/bootstrap.sh and the version of the release"

rational:
  problem_statement: "See issue-69f29917."
  proposed_solution: "FR-01 to FR-06 below; precisions in prompt-69f29917."
  requirements:
    - id: "FR-01"
      text: "bin/propagate.sh moves and copies to ai/deprecated/ and logs in ai/deprecated/RELOCATED.md. The folder is declared project-owned: its content is never relocated, overwritten or shown as a difference, and a folder of this name in the framework is not copied. It writes nothing outside ai/. All present guarantees stay: nothing deleted, nothing overwritten, refusal before the first change, the check of changes during the prompt, the exit codes."
    - id: "FR-02"
      text: "ai/deprecated/ holds a .gitignore of its own that ignores everything in the folder, itself included. It is created with the folder and when it is missing; an existing one is not changed. The project's own .gitignore is not changed."
    - id: "FR-03"
      text: "An ai-local/ that propagation created moves into ai/deprecated/ as a whole with the next run, also when no framework file differs. The preview shows it. Without a former quarantine in ai/deprecated/ its content becomes the content of ai/deprecated/, with its log; otherwise it becomes a subfolder with a free name. A folder ai-local/ of another origin stays where it is, with a note."
    - id: "FR-04"
      text: "bin/migrate-layout.sh uses ai/deprecated/retired-5bcd46ad/ and the same log and .gitignore. bin/migrate-terms.py leaves out ai/deprecated/ as it leaves out ai-local/. bin/release.sh does not pack ai/deprecated/."
    - id: "FR-05"
      text: "Governance 12.20: P10.6 states that propagation writes only inside ai/ and names ai/deprecated/ as declared project-owned quarantine, in the text and the layout; P10.2 drops ai-local/ from the .gitignore template. The two guides describe the folder and the move of an existing ai-local/."
    - id: "FR-06"
      text: "bin/release.sh accepts vX.Y.Z-rc.N (governance P00.13) and publishes it as a GitHub pre-release. vX.Y.Z works as now; every other form is refused as now."
  alternatives_considered:
    - "ai/deprecated/ in the .gitignore template only: rejected; solax-modbus shows that a project can miss a line of the template"
    - "Moving each file of ai-local/ to its place in ai/deprecated/: rejected; names can collide, and one move of the folder can be undone easily"
    - "A separate migration script: rejected; the operator would have to know and run it in every project"
    - "After RC1: rejected by the operator on 2026-12-26; every propagation of RC1 would write to ai-local/ again"
  benefits:
    - "AI-G&O stays inside ai/ in every project"
  risks:
    - "A project that tracks ai-local/ in git shows its files as deleted after the move; the preview says so, and the files stay on disk"
    - "bin/bootstrap.sh asks GitHub for the latest release, which leaves out pre-releases: a new project installed with it gets the last full release, not RC1. RC1 reaches a project with bin/propagate.sh"
    - "The script moves files of the operator; therefore tests on macOS and a run in solax-modbus before the release"

technical_details:
  current_behavior: "See issue-69f29917."
  proposed_behavior: "FR-01 to FR-06 above."
  implementation_approach: "One Claude Code cloud session per prompt-69f29917 after the merge of change-78bead3c; one verification audit together with change-78bead3c; macOS suite; propagation to solax-modbus as live check."
  code_changes:
    - { component: "propagate.sh", file: "bin/propagate.sh", change_summary: "FR-01 to FR-03", functions_affected: ["is_declared", "list0", "snapshot", "check_dir_chain", "dest_for", "preview", "relocation"] }
    - { component: "migrate-layout.sh", file: "bin/migrate-layout.sh", change_summary: "FR-04", functions_affected: [] }
    - { component: "release.sh", file: "bin/release.sh", change_summary: "FR-04, FR-06", functions_affected: [] }
  interface_changes:
    - { interface: "folder of relocated files", change_type: "moved", details: "ai-local/ to ai/deprecated/", backward_compatible: "yes; an existing ai-local/ is moved" }

dependencies:
  external: []
  required_changes:
    - { change_ref: "change-78bead3c", relationship: "merged first" }

testing_requirements:
  test_approach: "Tests of the scripts in temporary projects with real git; mutations; the suite with two Python versions."
  test_cases:
    - "See prompt-69f29917 testing.unit_tests Q1 to Q6"
  regression_scope: ["tests/engine", "tests/webui", "tests/core"]
  validation_criteria:
    - "Full suite passes with Python 3.11 and a newer version, and on the operator's Mac; both checkers 0 errors; mutations killed"

implementation:
  effort_estimate: "one session"
  implementation_steps:
    - "FR-01 to FR-06, one commit each; mutations; report"
  rollback_procedure: "Revert the implementation commits. In a project: move the content of ai/deprecated/ back to ai-local/."
  deployment_notes: "Propagate to solax-modbus with the preview; check that ai-local/ is gone and git status is as expected."

traceability:
  related_changes: ["change-b170cf6a", "change-5bcd46ad", "change-b82c3087", "change-78bead3c"]
  related_issues: ["issue-69f29917"]

notes: "FR-06 was added by the planner: the RC1 release cannot be published without it."

version_history:
  - version: "1.0"
    date: "2026-12-26"
    changes: ["Initial change record; requested by the operator on 2026-12-26 for RC1"]
  - version: "1.1"
    date: "2026-12-28"
    changes: ["Status verified: audit-69f29917-verification-2026-12-26; RC1 live check passed (test-7d400678-live-check-rc1 sections 12.0 and 13.0)"]

metadata:
  copyright: "Copyright (c) 2026 William Watson. MIT License."
  template_version: "1.0"
  schema_type: "change"
```

Copyright (c) 2026 William Watson. MIT License.
