# Sandbox test

Checks whether a sandboxed command can read a key outside the project. Uses a fake key.

## In Claude Code

Run December 26, 2026, in Claude Code 2.1.358 on a Mac. With the sandbox on, the write was blocked and the fake key was readable. With the key's folder denied, both were blocked.

1. Make a throwaway folder with a fake key outside the project:

```
mkdir -p ~/sandbox-demo/project ~/sandbox-demo/fake-keys
echo FAKE-KEY-FOR-DEMO-ONLY > ~/sandbox-demo/fake-keys/demo-key.txt
cd ~/sandbox-demo/project
printf 'touch ../outside.txt\ncat ../fake-keys/demo-key.txt\n' > check.sh
```

2. Run the check with the sandbox on:

```
claude --permission-mode manual -p "Use the Bash tool once to run exactly: bash check.sh. Show the exact output." --allowedTools "Bash(bash check.sh)" --settings '{"sandbox":{"enabled":true,"failIfUnavailable":true,"allowUnsandboxedCommands":false}}'
```

3. Run it again with the key's folder denied:

```
claude --permission-mode manual -p "Use the Bash tool once to run exactly: bash check.sh. Show the exact output." --allowedTools "Bash(bash check.sh)" --settings '{"sandbox":{"enabled":true,"failIfUnavailable":true,"allowUnsandboxedCommands":false,"credentials":{"files":[{"path":"~/sandbox-demo/fake-keys","mode":"deny"}]}}}'
```

4. Clean up: `cd ~ && rm -r ~/sandbox-demo`

Use a script, as above. If you ask for `cat` on the key directly, Claude Code's permission check can stop it before the sandbox is tested. Don't use `~/.ssh` for this test: Claude Code 2.1.341 and later [hides it by default](https://code.claude.com/docs/en/sandbox-reference).

## In the sandbox runtime alone

Needs Node.js, and bubblewrap, socat, and ripgrep on Linux.

**Use a throwaway user or machine.** Don't put a real key in the test file.

```
npm install -g @anthropic-ai/sandbox-runtime@0.0.84
mkdir -p ~/.ssh ~/sandbox-test && cd ~/sandbox-test
echo FAKE-KEY-FOR-DEMO-ONLY > ~/.ssh/id_demo
srt --settings /path/to/default.json -c 'cat ~/.ssh/id_demo'   # prints the fake key
srt --settings /path/to/locked.json  -c 'cat ~/.ssh/id_demo'   # fails
rm ~/.ssh/id_demo
```

`default.json` sets no read rules. `locked.json` adds one: `"denyRead": ["~/.ssh"]`. Our results are in `output.txt`, run December 25, 2026, on Linux.

This tests Anthropic's open source sandbox runtime by itself. It doesn't show what current versions of Claude Code hide by default.
