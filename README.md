# Mattei Systems: free resources

Checklists, scripts, and sample settings from our videos. Free to use, with nothing to sign up for.

| Folder | What's in it |
| --- | --- |
| [ai-skill-approval](ai-skill-approval) | A checklist and a Python script that approve an AI skill by its exact contents, then flag any change |
| [claude-code-approval](claude-code-approval) | A fill-in approval memo, sample managed settings, and a sandbox test with a fake key |
| [rattle-heartbleed](rattle-heartbleed) | A small Heartbleed server in Rust, Rattle, and Verus: watch it leak, write one promise, and see the leak refused |

## Check an AI skill

Python 3.9 or later, nothing to install. The script never runs anything inside the skill.

```
cd ai-skill-approval
python3 skillgate.py check path/to/skill
python3 skillgate.py approve path/to/skill --hash FINGERPRINT --by "Your name" --note "Why"
python3 skillgate.py verify path/to/skills-folder
```

It can't judge plain-language instructions, and it can't see anything a skill downloads later. A person still has to read the skill.

These are starting points, not a guarantee. Test them in your own environment first.

[matteisystems.com](https://matteisystems.com)
