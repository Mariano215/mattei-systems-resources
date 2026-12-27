# Claude Code approval memo

Mattei Systems, December 25, 2026. Corrected December 26, 2026.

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

In a test in Claude Code 2.1.358 on a Mac, on December 26, 2026, a script inside the project read a fake key from an ordinary folder outside the project, with the sandbox on. Denying that folder in `sandbox.credentials.files` put the key out of reach. Repeat the test in your own setup.

| Attempt | Sandbox off | Sandbox on | Sandbox on, key folder denied |
| --- | --- | --- | --- |
| Write outside the project | Worked | Blocked | Blocked |
| Read the fake key | **Readable** | **Readable** | Blocked |

- Claude Code 2.1.341 and later hides some common places from sandboxed commands by default, such as `~/.ssh` and `~/.aws`. Many other credential files stay readable, such as `~/.npmrc` and `~/.kube/config`. List the ones your teams use and deny them too.
- An earlier test, on December 25, used Anthropic’s open source sandbox runtime 0.0.84 by itself, on Linux. There, a key in `~/.ssh` was readable until a rule denied it. That result doesn’t describe current versions of Claude Code.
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

Put a fake key in each kind of folder you deny. Ask Claude Code to read it with a script in the project, and then with its file tool. Confirm both fail. The [sandbox test](sandbox-test) has the steps. Don’t rely on a test in `~/.ssh` alone, because current versions hide that folder by default. Repeat after every major update.

## Sources

Read December 25, 2026, except the sandboxing reference, read December 26.

- [Data usage: training and retention by plan](https://code.claude.com/docs/en/data-usage)
- [Security: permission modes](https://code.claude.com/docs/en/security)
- [Sandboxing: defaults and limits](https://code.claude.com/docs/en/sandboxing)
- [Sandboxing reference: what is hidden by default](https://code.claude.com/docs/en/sandbox-reference)
- [Permissions: rules for file tools](https://code.claude.com/docs/en/permissions)
- [Settings reference](https://code.claude.com/docs/en/settings-reference)
- [Monitoring: exporting activity](https://code.claude.com/docs/en/monitoring-usage)
