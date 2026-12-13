# Security policy

English | [한국어](SECURITY.ko.md)

This library handles Sejong University portal passwords, so security reports are taken seriously.

## Supported versions

Only the latest released version receives security fixes (see the Maven Central, PyPI and npm badges in the [README](README.md)).

## Reporting a vulnerability

**Do not open a public issue.** Report privately on GitHub.

1. Go to the [Security tab](https://github.com/Cassiiopeia/pro-sejongpeia/security) of this repository
2. Click **Report a vulnerability** ([direct link](https://github.com/Cassiiopeia/pro-sejongpeia/security/advisories/new))
3. Describe the issue, the affected version and the steps to reproduce

Never include real student IDs, passwords or other personal data. Use placeholders.

You can expect a first response within 7 days. Once a fix is released, the advisory is published with credit to the reporter unless you prefer to stay anonymous.

## Scope

In scope: this library's code, for example leaking passwords or personal data through logs, exceptions or results, unsafe TLS handling, or session mix-ups between calls.

Out of scope: vulnerabilities in the Sejong University portal itself. Report those to the university.
