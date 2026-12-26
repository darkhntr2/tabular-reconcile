# Contributing

Report reproducible problems using fictional or redacted fixtures only. Include Python version, command or code, expected behavior, and actual behavior. Do not publish confidential datasets, credentials, or personally identifiable information.

For a change, make a focused branch, add tests covering the behavior, and run:

```sh
python -m unittest discover -s tests -v
```

Discuss compatibility-changing proposals in an issue before a major implementation. Maintainers should review tests, output semantics, privacy implications, and documentation before merging. By submitting changes you agree to contribute them under the project's MIT license.
