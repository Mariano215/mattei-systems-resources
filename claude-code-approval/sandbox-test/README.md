# Sandbox test

Checks whether a sandboxed command can read a key outside the project. Uses a fake key. Needs Node.js, and bubblewrap, socat, and ripgrep on Linux.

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

This tests Anthropic's open source sandbox runtime by itself, not Claude Code. Repeat the check inside Claude Code before you rely on it.
