# Contributing

Start with the [native setup](README.md#native-setup). Reproduce the issue with a bundled demo or a small fixture, then make the smallest change that addresses it.

- For workflow changes, add a deterministic test using an in-process model double. Never require provider credentials for CI.
- Preserve the boundary between shipped demos and model responses. Do not execute or import a custom project on the server.
- For interface changes, check the desktop and narrow mobile layouts, keyboard navigation and reduced motion.
- Run the [checks](README.md#checks) and the web build before opening a pull request.

Describe the behavior before and after the change, how you verified it, and any remaining limitations. Keep keys, private prompts and personal data out of examples, logs and screenshots.
