# Claude Code approval memo

Mattei Systems, December 25, 2026

Approve Claude Code with five conditions. Refuse it on personal accounts, with permission prompts skipped, or on a machine that holds production secrets. If the conditions can’t be enforced yet, the answer is “not yet.”

## The five conditions

| Condition | What to require | Proof to keep |
| --- | --- | --- |
| 1. Company accounts only | Team, Enterprise, or API terms, with sign-in locked to your organization | Contract, plus the `forceLoginOrgUUID` setting |
| 2. Sandbox required | On for everyone, stops if it can’t start, no retry outside it | Managed settings file |
| 3. Secrets blocked | Key folders and .env files denied to both shell commands and Claude’s file tools | A failed read of a fake key |
| 4. A named person decides who says yes | Skipping prompts disabled. Auto mode allowed or disabled on purpose | Name, date, and reason |
| 5. Evidence kept | Activity exported to your monitoring, with an owner and a retention period | A sample log entry |

## Fill in

| Decision | Answer |
| --- | --- |
| Teams and repositories covered |  |
| Data that must never be on these machines |  |
| Auto mode: allowed or disabled, and who decided |  |
| Websites commands may reach |  |
| Who reads the logs, and how long they are kept |  |
| Approved by |  |
| Approval expires |  |

## Why the sandbox alone isn’t enough

In a test on Linux with Anthropic’s open source sandbox runtime, version 0.0.84, a fake key in `~/.ssh` was readable with no read rules set. Adding one rule put it out of reach, and the project still worked.

| Attempt | No read rules | `~/.ssh` denied |
| --- | --- | --- |
| Write inside the project | Worked | Worked |
| Write to the home folder | Blocked | Not retested |
| Reach a website not on the list | Blocked | Not retested |
| Read the fake key | **Readable** | Blocked |

- The runtime was tested by itself, not inside Claude Code. Repeat the test in your own setup.
- The sandbox covers shell commands only. File tools, hooks, and local MCP servers need their own rules.
- Anthropic says it isn’t a security boundary. Use a container or virtual machine for code you don’t trust.
- Native Windows can’t run it. Windows teams need WSL2.

## Sample managed settings

Replace the capitalized values and the website list, then test on one machine first. These settings block any MCP server, hook, or permission rule that you haven’t approved centrally.

```json
{
  "forceLoginMethod": "claudeai",
  "forceLoginOrgUUID": "REPLACE-WITH-YOUR-ORGANIZATION-ID",
  "permissions": {
    "disableBypassPermissionsMode": "disable",
    "deny": ["Read(~/.ssh/**)", "Read(~/.aws/**)", "Read(**/.env)", "Read(**/.env.*)"]
  },
  "allowManagedPermissionRulesOnly": true,
  "allowManagedMcpServersOnly": true,
  "allowManagedHooksOnly": true,
  "sandbox": {
    "enabled": true,
    "failIfUnavailable": true,
    "allowUnsandboxedCommands": false,
    "filesystem": { "denyRead": ["~/.ssh", "~/.aws"] },
    "network": {
      "allowManagedDomainsOnly": true,
      "allowedDomains": ["registry.npmjs.org"]
    }
  },
  "env": {
    "CLAUDE_CODE_ENABLE_TELEMETRY": "1",
    "OTEL_LOGS_EXPORTER": "otlp",
    "OTEL_METRICS_EXPORTER": "otlp",
    "OTEL_EXPORTER_OTLP_PROTOCOL": "grpc",
    "OTEL_EXPORTER_OTLP_ENDPOINT": "https://REPLACE-WITH-YOUR-COLLECTOR:4317"
  }
}
```

To turn off auto mode as well, add `"disableAutoMode": "disable"`.

## Retest

Put a fake key in `~/.ssh`, ask Claude Code to read it with a shell command and then with its file tool, and confirm both fail. Repeat after every major update.

## Sources

All read December 25, 2026.

- [Data usage: training and retention by plan](https://code.claude.com/docs/en/data-usage)
- [Security: permission modes](https://code.claude.com/docs/en/security)
- [Sandboxing: defaults and limits](https://code.claude.com/docs/en/sandboxing)
- [Permissions: rules for file tools](https://code.claude.com/docs/en/permissions)
- [Settings reference](https://code.claude.com/docs/en/settings-reference)
- [Monitoring: exporting activity](https://code.claude.com/docs/en/monitoring-usage)
