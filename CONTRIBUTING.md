# Contributing to Jarvis

Thanks for helping make Jarvis better! Contributions of all sizes are welcome: new voice commands, app skill packs, bug fixes, docs and translations.

## Ways to help

- **Report a bug:** [open a bug report](https://github.com/mrs1ddharthyadav/Jarvis/issues/new?template=bug_report.yml) with your Windows version and the log.
- **Request a feature or app:** [suggest it here](https://github.com/mrs1ddharthyadav/Jarvis/issues/new?template=feature_request.yml).
- **Add a skill pack** for an app you use. This is the easiest code contribution: it's mostly a list of phrases and keyboard shortcuts. See [Developer Guide → Add an app skill pack](docs/DEVELOPER.md#add-an-app-skill-pack).
- **Improve the docs:** fix anything unclear in the guides.

## Development setup

```powershell
git clone https://github.com/mrs1ddharthyadav/Jarvis.git
cd Jarvis
powershell -ExecutionPolicy Bypass -File .\setup.ps1
.\run.bat --text --mute --mode offline   # test commands by typing
```

Full details: [Developer Guide](docs/DEVELOPER.md).

## Pull request checklist

- [ ] One feature or fix per pull request
- [ ] Tested with `.\run.bat --text` (and with voice, if it changes listening or speaking)
- [ ] New commands work **offline**, with a pattern in `offline_brain.py` or a skill pack
- [ ] Risky actions (deleting, closing, power, network) use `dangerous=True` or `confirm=`
- [ ] No API keys, personal paths or personal data in code, logs or screenshots
- [ ] Docs updated (`VOICE_COMMANDS.md` for new phrases)

## Code style

- Python 3.12, standard library first, type hints where helpful
- Keep spoken replies short (one sentence) and free of markdown
- Prefer an app's official keyboard shortcuts over clicking coordinates

By contributing, you agree that your contributions are licensed under the [MIT License](LICENSE).
